# pencil implementation and acceptance plan

30 December 2026 · Implementation updated 1 January 2027 · [Functional readiness audit](https://github.com/splitintech/pencil/blob/0c67fe2e93fe39e13d4173ad88708bf3d5055ae2/docs/audits/2026-12-30-functional-readiness.md) · [Planning baseline](https://github.com/splitintech/pencil/commit/0c67fe2e93fe39e13d4173ad88708bf3d5055ae2).

**Starting point.** Native editor source is present. Package utilities passed. The native animation and automation path was not rebuilt in this audit.

**Accountable roles.** Native desktop maintainers own Qt builds, editor persistence and packaging. The automation maintainer coordinates the matching Stanlee controller.

**Prepare before starting.** Prepare the documented Qt toolchains on the claimed desktop platforms, ordinary and automation-enabled builds, isolated settings and original drawings suitable for redistributable fixtures.

## Remaining audit items

| Audited workflow | Open work recorded in the audit | Steps |
| --- | --- | --- |
| Draw and save | Build the editor on each supported platform and record draw, undo, save, reopen and export. | 1, 2, 4 |
| Use the automation bridge | Run a matching native build and Stanlee controller, perform one edit and inspect the reopened file. | 1, 3, 4 |
| Distribute a build | Native build, installers, signing and clean-install results require their own evidence. | 1, 4 |

## Implementation sequence

### 1. Build both supported configurations

Build the ordinary Pencil2D fork and the opt-in automation variant from the same pinned revision using the documented qmake/CMake options. Run native unit tests and the download verification utility. Verify separate application identity and isolated settings for automation.

**Acceptance.** A clean platform build launches, and default users see ordinary behavior. Enabling the bridge requires the documented build and runtime configuration.

### 2. Qualify document editing and exports

Create a small bitmap/vector animation with layers, camera keys and a changed frame. Exercise undo/redo, save, close, reopen and export. Include one representative existing-format file and a received drawing with non-ASCII paths.

**Acceptance.** Reopened layer/timeline state matches the expected reference and exported frames match their expected dimensions and order on each claimed platform.

### 3. Validate the bridge against Stanlee

Pin the companion controller version, enable the bridge against an isolated workspace and connect a real client. Perform an edit, disconnect mid-session, reconnect, save and reopen in the ordinary editor. Add a native regression if human and automated action histories diverge.

**Acceptance.** The same saved document is readable in both builds. Unauthorised workspaces are refused and losing the bridge leaves the editor in a recoverable state.

### 4. Qualify distribution and downgrade

Build platform installers for the fork wherever it claims a binary. Distinguish upstream downloads from fork and automation packages. Run clean install, existing document open, upgrade, rollback and uninstall; check the intended signing and available source/notices.

**Acceptance.** A user following each claimed download path gets the correct variant, can reopen their saved drawing and can remove or revert it without losing artwork.

## Implementation and verification

| Step | Implemented checks | Qualification boundary |
| --- | --- | --- |
| 1. Build and launch | The paired Qt 6 workflow builds both CMake configurations from the same checkout. It runs the native suite and opens each staged binary. The ordinary build retains its application identity. Explicit settings profiles keep editor preferences, presets and instance locks in the supplied directory. | Native development qualification. The existing qmake workflow builds the ordinary distributables. |
| 2. Edit and export | The native suite drives a mouse stroke, undo and redo with both history implementations, then opens the saved document through the editor from a Unicode directory and filename. The installed-app acceptance draws a bitmap and vector animation with camera keys, compares three ordered 96 × 64 frames, and opens the repository’s legacy PCL test drawing with its companion data in a Unicode directory. | The check covers native pointer handling and the command-line image exporter. Interactive preferences and full historical-format coverage require separate acceptance. |
| 3. Connect and recover | The pinned Stanlee client checks the same document across reconnect, native workspace rejection, save and reopen, explicit revocation and checkpoint recovery. The official SDK test exercises MCP inspection, mutation and preview against the installed bridge. | Client pin `5f64babe884e0a06001e88b4631c340965877007` and byte-identical protocol registries. External assistant applications require their own acceptance. |
| 4. Distribute and roll back | The matrix stages both binaries, archives and verifies the development packages, and exercises installed copies from a fresh location. Both variants open the saved artwork and the ordinary variant exports the recovered copy after disabling the bridge. macOS advertises the bridge as an alternate file handler and the Linux bridge install preserves the ordinary launcher and file associations. | The fork has no published release. Release-specific installers, publisher signing, OS-trusted clean install, upgrade from a previous released version and uninstall remain release acceptance steps. |

The [Native editor readiness workflow](../../.github/workflows/native-readiness.yml)
targets Ubuntu x86-64, Windows x86-64 and macOS arm64/x86-64. Its archives are
development evidence. The Linux staged archive uses the runner’s Qt installation.
FreeBSD remains source-supported upstream and is outside this release matrix.

### Local verification on 1 January 2027

- macOS 27.2.1 arm64, Qt 6.12.0 and CMake 4.4.5. Both Release builds passed
  83 native cases with 1,240 assertions each. qmake generated the ordinary
  and automation build configurations on the same machine.
- The paired native check passed against the two build outputs, including the
  workspace boundary, reconnect and recovery, Unicode document paths, legacy PCL
  and the bitmap/vector camera reference across three ordered frames.
- Three selected tests from the pinned Stanlee checkout passed against the real
  native bridge. They cover the official MCP SDK, authorization and revision
  boundaries, and native save/reopen and undo. The download utility passed eight
  tests.

### Run against local builds

Install Qt 6 with Widgets, XML, Multimedia, SVG, Network and Linguist Tools.
For a single macOS architecture, pass `-DCMAKE_OSX_ARCHITECTURES=arm64` or
`-DCMAKE_OSX_ARCHITECTURES=x86_64` if the Qt libraries are single-architecture.

```sh
cmake -S . -B build-ordinary -DCMAKE_BUILD_TYPE=Release -DAPP_VERSION=0.7.0.0
cmake -S . -B build-stanlee -DCMAKE_BUILD_TYPE=Release -DAPP_VERSION=0.7.0.0 -DSTANLEE_AUTOMATION=ON
cmake --build build-ordinary
cmake --build build-stanlee
QT_QPA_PLATFORM=offscreen QT_STYLE_OVERRIDE=Fusion ctest --test-dir build-ordinary --output-on-failure
QT_QPA_PLATFORM=offscreen QT_STYLE_OVERRIDE=Fusion ctest --test-dir build-stanlee --output-on-failure
python3 -m unittest discover -s util/tests -v
```

CMake on macOS uses an explicit `CMAKE_OSX_DEPLOYMENT_TARGET` when supplied by
the packager. Set it to the supported minimum for the selected Qt distribution.
See the [build guides](../build-options.md) for qmake options.

Check out [the pinned Stanlee source](https://github.com/splitintech/stanlee/tree/5f64babe884e0a06001e88b4631c340965877007)
into a separate directory. In a Python 3.12 virtual environment, install its
`requirements.lock` and `Pillow==12.3.0`. Point the acceptance command at the
actual executables. On macOS, those are inside each bundle’s `Contents/MacOS`.

```sh
PYTHONPATH=/path/to/stanlee/src python util/native_readiness.py \
  --stanlee /path/to/stanlee --ordinary /path/to/pencil2d --automation /path/to/pencil2d-stanlee
```

Run the same command against the installed or extracted packages. It uses original
test artwork and temporary profiles. Each variant must pass independently. For
downstream editor qualification, record the Pencil commit, Stanlee pin, Qt
version, processor architecture and the package checksum.

## Recovery and release handoff

Retain the last accepted ordinary package, the automation package and its
matching Stanlee version. Before an upgrade, save and back up the editable PCLX
and any companion data. For a legacy PCL, keep its sibling `.pcl.data` directory
with the project. The bridge can create a separate checkpoint of an unsaved
document. If the controller leaves, rediscover the live editor and refresh
its revision. Explicit revocation requires restarting the automation-enabled
application to reconnect. After a crash, recover the checkpoint to a new PCLX
and confirm it opens in the ordinary editor before replacing the original.

For each published package, install the exact candidate under a clean user profile
and open a copy of the reference animation. Install over the preceding qualified
fork version, open and export the same drawing, reinstall the preceding version
and repeat the open/export check. Uninstall the application, confirm the artwork
and companion data remain, then reinstall and open them again. Use the ordinary
qmake packaging workflow for Windows MSI/bootstrapper and upstream-style Linux
AppImage builds. Repeat the same sequence from the installer actually offered to
users. Record the signer, notarization/OS trust outcome and the checksum of the
final bytes. Confirm the archive or linked source includes the relevant licence
and dependency notices. Follow [download verification](../download-verification.md)
for the distinction between upstream and fork build provenance.

## Source and test references

- [docs/automation-bridge.md](https://github.com/splitintech/pencil/blob/0c67fe2e93fe39e13d4173ad88708bf3d5055ae2/docs/automation-bridge.md)
- [CMakeLists.txt](https://github.com/splitintech/pencil/blob/0c67fe2e93fe39e13d4173ad88708bf3d5055ae2/CMakeLists.txt)
- [tests/src/test_documentedits.cpp](https://github.com/splitintech/pencil/blob/0c67fe2e93fe39e13d4173ad88708bf3d5055ae2/tests/src/test_documentedits.cpp)
- [util/tests/test_download_verification.py](https://github.com/splitintech/pencil/blob/0c67fe2e93fe39e13d4173ad88708bf3d5055ae2/util/tests/test_download_verification.py)
- [docs/download-verification.md](https://github.com/splitintech/pencil/blob/0c67fe2e93fe39e13d4173ad88708bf3d5055ae2/docs/download-verification.md)
