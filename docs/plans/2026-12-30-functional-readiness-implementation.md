# pencil implementation and acceptance plan

30 December 2026 · Proposed work · [Functional readiness audit](https://github.com/splitintech/pencil/blob/0c67fe2e93fe39e13d4173ad88708bf3d5055ae2/docs/audits/2026-12-30-functional-readiness.md) · [Planning baseline](https://github.com/splitintech/pencil/commit/0c67fe2e93fe39e13d4173ad88708bf3d5055ae2).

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

## Verification

- Run the existing download-verification utilities. `python3 -m unittest discover -s util/tests -v`.
- Configure the opt-in variant after installing the documented Qt toolchain. `cmake -S . -B build-automation -DSTANLEE_AUTOMATION=ON`.
- Build that configured candidate. `cmake --build build-automation`.

## Recovery and handoff

Retain both the last ordinary build and matching automation pair. Disable the optional bridge and reopen a backup document in the ordinary editor if native/controller versions disagree.

## Source and test references

- [docs/automation-bridge.md](https://github.com/splitintech/pencil/blob/0c67fe2e93fe39e13d4173ad88708bf3d5055ae2/docs/automation-bridge.md)
- [CMakeLists.txt](https://github.com/splitintech/pencil/blob/0c67fe2e93fe39e13d4173ad88708bf3d5055ae2/CMakeLists.txt)
- [tests/src/test_documentedits.cpp](https://github.com/splitintech/pencil/blob/0c67fe2e93fe39e13d4173ad88708bf3d5055ae2/tests/src/test_documentedits.cpp)
- [util/tests/test_download_verification.py](https://github.com/splitintech/pencil/blob/0c67fe2e93fe39e13d4173ad88708bf3d5055ae2/util/tests/test_download_verification.py)
- [docs/download-verification.md](https://github.com/splitintech/pencil/blob/0c67fe2e93fe39e13d4173ad88708bf3d5055ae2/docs/download-verification.md)
