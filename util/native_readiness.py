#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Exercise the installed native editors with the pinned Stanlee client."""

import argparse
import base64
from contextlib import contextmanager
from io import BytesIO
import json
import os
from pathlib import Path
import plistlib
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import time

from PIL import Image
import stanlee
from stanlee.errors import StanleeError
from stanlee.service import Service
from stanlee.transport import Bridge
from stanlee.workspace import private_directory

ROOT = Path(__file__).resolve().parents[1]
CLIENT_REVISION = "5f64babe884e0a06001e88b4631c340965877007"
SIZE = (96, 64)


def match_client(checkout):
    revision = subprocess.check_output(["git", "-C", checkout, "rev-parse", "HEAD"], text=True).strip()
    assert revision == CLIENT_REVISION, f"Expected Stanlee {CLIENT_REVISION}, got {revision}"
    assert Path(stanlee.__file__).resolve() == checkout / "src/stanlee/__init__.py", "Load the pinned checkout via PYTHONPATH"
    packaged = (checkout / "src/stanlee/operations.json").read_bytes()
    assert (checkout / "contracts/operations.json").read_bytes() == packaged, "Pinned Stanlee registries disagree"

    def wire_contract(operation):
        contract = {key: value for key, value in operation.items() if key != "coverage_entries"}
        contract["input"] = {key: value for key, value in contract["input"].items() if key != "description"}
        return contract

    client_registry = json.loads(packaged)
    native_registry = json.loads((ROOT / "app/data/automation-operations.json").read_text())
    for key in ("schema_version", "protocol_version"):
        assert client_registry[key] == native_registry[key], f"Pinned client requires the same {key}"
    native_operations = {row["id"]: wire_contract(row) for row in native_registry["operations"]}
    for operation in client_registry["operations"]:
        assert native_operations.get(operation["id"]) == wire_contract(operation), (
            f"Pinned client's native contract changed for {operation['id']}"
        )


def run(app, environment, *arguments, check=True):
    return subprocess.run(
        [app, *arguments], env=environment, timeout=30, check=check, capture_output=True,
        encoding="utf-8", errors="replace",
    )


@contextmanager
def launch(app, environment, log):
    with log.open("w", encoding="utf-8") as output:
        process = subprocess.Popen([app], env=environment, stdin=subprocess.DEVNULL, stdout=output, stderr=output)
        try:
            yield process
        finally:
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait(timeout=5)


def wait_for(predicate, process, log):
    for _ in range(150):
        matched = predicate()
        if matched:
            return matched
        if process.poll() is not None:
            break
        time.sleep(0.1)
    raise AssertionError(f"Application stopped or condition timed out ({process.poll()})\n{log.read_text(errors='replace')}")


def mutate(service, session, operation, **arguments):
    state = service.inspect(session)
    return service.command(session, operation, arguments, state["revision"], state["document_id"])


def preview(service, session, frame):
    result = service.command(session, "frame.preview", {"frame": frame})
    with Image.open(BytesIO(base64.b64decode(result["data"]))) as image:
        assert image.size == SIZE
        return image.convert("RGBA").tobytes()


def check_color(image, color):
    rgba = image.convert("RGBA")
    assert color in {pixel for _, pixel in rgba.getcolors(SIZE[0] * SIZE[1])}, f"No opaque {color} in {image.filename}"
    assert rgba.getpixel((0, 0))[3] == 0, f"Expected transparent corner in {image.filename}"


def export(app, environment, source, outdir, end=3):
    outdir.mkdir()
    result = run(app, environment, source, "--export", outdir / "frame.png",
                 "--width", str(SIZE[0]), "--height", str(SIZE[1]),
                 "--start", "1", "--end", str(end), "--transparency", check=False)
    assert result.returncode == 0, result.stderr
    frames = sorted(outdir.glob("*.png"))
    assert [frame.name for frame in frames] == [f"frame{n:04d}.png" for n in range(1, end + 1)]
    for frame in frames:
        with Image.open(frame) as image:
            assert image.size == SIZE, f"Incorrect size for {frame}"
    return frames


def verify_identity(app, environment, variant):
    result = run(app, environment, "--version")
    name, version = result.stdout.strip().split(maxsplit=1)
    assert name == ("Pencil2D-Stanlee" if variant else "Pencil2D")
    result = run(app, environment, "--export-capabilities", check=False)
    if variant:
        assert result.returncode == 0 and json.loads(result.stdout)["application_version"] == version
    else:
        assert result.returncode != 0
    if sys.platform == "darwin":
        with (app.parent.parent / "Info.plist").open("rb") as handle:
            info = plistlib.load(handle)
        assert info["CFBundleExecutable"] == app.name
        assert info["CFBundleIdentifier"] == ("net.splitin.Pencil2D-Stanlee" if variant else "org.pencil2d.Pencil2D")
        assert info["CFBundleShortVersionString"] == info["CFBundleVersion"] == version
        if "LSMinimumSystemVersion" in info:
            assert info["LSMinimumSystemVersion"]
        assert {entry["LSHandlerRank"] for entry in info["CFBundleDocumentTypes"]} == {"Alternate" if variant else "Owner"}


def verify_grants(service, session, excluded):
    state = service.inspect(session)
    native = Bridge(service.directory / (session + ".json"))
    denied = excluded / "denied.pclx"
    try:
        native.call("document.save", {"path": str(denied)},
                    expected_revision=state["revision"], document_id=state["document_id"])
    except StanleeError as error:
        assert error.code == "workspace_denied", error
    else:
        raise AssertionError("The native bridge accepted a path outside its workspace")
    assert not denied.exists()
    assert service.inspect(session) == state


def layer_content(state):
    return [
        {
            **{key: value for key, value in layer.items() if key not in ("layer_id", "frames")},
            "frames": sorted(
                ({key: value for key, value in frame.items() if key != "selected"} for frame in layer["frames"]),
                key=lambda frame: frame["frame"],
            ),
        }
        for layer in state["layers"]
    ]


def draw_first_pose(service, session):
    mutate(service, session, "camera.configure", index=0, width=SIZE[0], height=SIZE[1])
    mutate(service, session, "camera.key", index=0, frame=3, x=5, y=0, rotation=0, scale=1)
    vector = mutate(service, session, "layer.create", type="vector", name="Vector guide")["layer_index"]
    mutate(service, session, "vector.path", index=vector, frame=1, origin={"x": -25, "y": 16},
           segments=[{"c1x": -10, "c1y": 18, "c2x": 10, "c2y": 18, "x": 25, "y": 16}],
           color_index=0, width=4)
    mutate(service, session, "layer.select", index=1)
    mutate(service, session, "timeline.scrub", frame=1)
    mutate(service, session, "tool.select", type=7)
    tool = service.command(session, "tool.inspect", {})
    width = next(item for item in tool["properties"] if "width" in item["name"].lower() and item["enabled"])
    mutate(service, session, "tool.configure", values={width["name"]: 8})
    mutate(service, session, "color.set", color="#e24329")
    before = preview(service, session, 1)
    mutate(service, session, "canvas.stroke", points=[{"x": -25, "y": -10}, {"x": 0, "y": -10}, {"x": 25, "y": -10}])
    painted = preview(service, session, 1)
    assert painted != before
    mutate(service, session, "history.undo")
    assert preview(service, session, 1) == before
    mutate(service, session, "history.redo")
    assert preview(service, session, 1) == painted
    return painted


def bridge_roundtrip(automation, environment, discovery, workspace, excluded, log):
    drawing = workspace / "短片.pclx"
    checkpoint = workspace / "检查点.pclx"
    with launch(automation, environment, log) as process:
        with Service([str(workspace)], discovery) as first:
            sessions = wait_for(first.sessions, process, log)
            assert len(sessions) == 1 and "token" not in sessions[0]
            session = sessions[0]["session_id"]
            verify_grants(first, session, excluded)
            first_pose = draw_first_pose(first, session)
            edited = first.inspect(session)
            assert edited["dirty"]

        # A client can leave and reconnect without replacing the live document.
        with Service([str(workspace)], discovery) as second:
            assert second.inspect(session)["document_id"] == edited["document_id"]
            assert preview(second, session, 1) == first_pose
            mutate(second, session, "timeline.add_key", frame=3)
            mutate(second, session, "timeline.scrub", frame=3)
            mutate(second, session, "color.set", color="#176ba0")
            mutate(second, session, "canvas.stroke",
                   points=[{"x": 15, "y": -25}, {"x": 15, "y": -12}, {"x": 15, "y": 0}])
            assert preview(second, session, 3) != first_pose
            mutate(second, session, "document.save", path=str(drawing))
            saved = second.inspect(session)
            assert not saved["dirty"]
            assert sorted(key["frame"] for key in saved["layers"][0]["frames"]) == [1, 3]
            assert sorted(key["frame"] for key in saved["layers"][1]["frames"]) == [1, 3]
            assert saved["layers"][2]["name"] == "Vector guide"
            mutate(second, session, "document.new")
            mutate(second, session, "document.open", path=str(drawing))
            reopened = second.inspect(session)
            assert reopened["document_id"] != saved["document_id"]
            assert layer_content(reopened) == layer_content(saved)
            assert preview(second, session, 1) == first_pose

            mutate(second, session, "project.fps", fps=18)
            mutate(second, session, "document.checkpoint", path=str(checkpoint))
            source_bytes = drawing.read_bytes()
            assert mutate(second, session, "session.disconnect")["state"] == "disconnected"
            for _ in range(100):
                if not second.sessions():
                    break
                time.sleep(0.02)
            assert not second.sessions() and process.poll() is None
            assert drawing.read_bytes() == source_bytes

        process.kill()
        process.wait(timeout=5)

    with launch(automation, environment, log) as process, Service([str(workspace)], discovery) as fresh:
        session = wait_for(fresh.sessions, process, log)[0]["session_id"]
        recovered = mutate(fresh, session, "document.recover", path=str(checkpoint), source_path=str(drawing))
        assert recovered["fps"] == 18 and recovered["dirty"]
        assert layer_content(recovered) == layer_content(saved)
        assert drawing.read_bytes() == source_bytes
        restored = workspace / "恢复.pclx"
        mutate(fresh, session, "document.save", path=str(restored))
        assert mutate(fresh, session, "session.close")["state"] == "closing"
        assert process.wait(timeout=10) == 0
    return drawing, restored


def qualify(ordinary, automation):
    with TemporaryDirectory(prefix="p2q-", dir="/private/tmp" if sys.platform == "darwin" else None) as directory:
        root = Path(directory).resolve()
        workspace = root / "工作"
        excluded = root / "工作-extra"
        workspace.mkdir()
        excluded.mkdir()
        discovery = private_directory(root / "sessions")
        ordinary_profile = root / "ordinary-profile"
        automation_profile = root / "stanlee-profile"
        environment = {**os.environ, "QT_QPA_PLATFORM": "offscreen", "QT_STYLE_OVERRIDE": "Fusion",
                       "PENCIL2D_SETTINGS_DIR": str(ordinary_profile), "STANLEE_SETTINGS_DIR": str(automation_profile),
                       "STANLEE_DISCOVERY_DIR": str(discovery), "STANLEE_WORKSPACES": str(workspace),
                       "STANLEE_AUTOMATION": "1"}
        verify_identity(ordinary, environment, variant=False)
        verify_identity(automation, environment, variant=True)
        log = root / "editor.log"
        ordinary_probe = root / "ordinary-startup-probe"
        automation_probe = root / "stanlee-startup-probe"
        for app, profile, env in (
            (ordinary, ordinary_probe, {**environment, "PENCIL2D_SETTINGS_DIR": str(ordinary_probe)}),
            (automation, automation_probe, {**environment, "STANLEE_SETTINGS_DIR": str(automation_probe), "STANLEE_AUTOMATION": "0"}),
        ):
            with launch(app, env, log) as process:
                wait_for(lambda: list(profile.rglob("*.ini")), process, log)
                assert not list(discovery.glob("*.json")), "A default launch enabled local automation"

        legacy_dir = root / "旧文件"
        shutil.copytree(ROOT / "tests/data/fill-drag-test", legacy_dir)
        export(ordinary, environment, legacy_dir / "fill-drag-test.pcl", root / "legacy-frames", end=1)
        ordinary_contents = {file: file.read_bytes() for file in ordinary_profile.rglob("*.ini")}
        assert ordinary_contents
        drawing, recovered = bridge_roundtrip(automation, environment, discovery, workspace, excluded, log)
        assert {file: file.read_bytes() for file in ordinary_contents} == ordinary_contents
        assert any(automation_profile.rglob("*.ini"))

        expected = export(ordinary, environment, drawing, root / "ordinary-frames")
        actual = export(automation, environment, drawing, root / "stanlee-frames")
        rollback = export(ordinary, environment, recovered, root / "recovery-frames")
        for ordinary_frame, automation_frame, recovered_frame in zip(expected, actual, rollback):
            with Image.open(ordinary_frame) as original, Image.open(automation_frame) as changed, Image.open(recovered_frame) as restored:
                pixels = original.convert("RGBA").tobytes()
                assert pixels == changed.convert("RGBA").tobytes() == restored.convert("RGBA").tobytes()
        for frame, color in zip(expected, ((226, 67, 41, 255), (226, 67, 41, 255), (23, 107, 160, 255))):
            with Image.open(frame) as image:
                check_color(image, color)
                check_color(image, (0, 0, 0, 255))  # The vector guide is held across all three frames.

    print("Verified editor identities, profiles, native workspace denied, reconnect and checkpoint recovery")
    print("Verified bitmap/vector drawing and undo/redo, Unicode save/reopen, legacy PCL and ordered 96 × 64 PNG frames")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ordinary", type=Path, required=True)
    parser.add_argument("--automation", type=Path, required=True)
    parser.add_argument("--stanlee", type=Path, required=True, help="Pinned Stanlee checkout loaded via PYTHONPATH")
    args = parser.parse_args()
    match_client(args.stanlee.resolve())
    qualify(args.ordinary.resolve(strict=True), args.automation.resolve(strict=True))
