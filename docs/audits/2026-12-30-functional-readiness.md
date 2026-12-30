# pencil functional readiness audit

30 December 2026 · Reviewed `master` at [860a2e423a](https://github.com/splitintech/pencil/commit/860a2e423adcdcdba389c61e67ebca9c6adb205d).

**Native editor source is present. Package utilities passed. The native animation and automation path was not rebuilt in this audit.**

This is a Pencil2D fork with a C++/Qt desktop editor. Its optional local automation bridge must be compiled in and explicitly enabled. The separate Stanlee project provides the MCP client/server layer.

## User workflows and backend coverage

| Workflow | Evidence at this revision | Remaining boundary |
| --- | --- | --- |
| Draw and save | The fork contains bitmap, vector, timeline and document tests. The local checks in this audit covered download verification utilities. | Build the editor on each supported platform and record draw, undo, save, reopen and export. |
| Use the automation bridge | The bridge documentation specifies the build option, isolated workspace, discovery directory and runtime activation. Ordinary builds disable the bridge. | Run a matching native build and Stanlee controller, perform one edit and inspect the reopened file. |
| Distribute a build | The audited commit reported a skipped GitHub Pages check. The eight passing utility tests cover download verification. | Native build, installers, signing and clean-install results require their own evidence. |

## Verification record

| Check | Entry point | Observed result |
| --- | --- | --- |
| utility-tests | `python3 -m unittest discover -s util/tests -v` | Passed · 8 tests |

GitHub reported **success** on the reviewed commit.

- [GitHub Pages](https://github.com/splitintech/pencil/actions/runs/51585230106/job/159436891999) — skipped.

## Distribution and hosted evidence

GitHub listed no published release for this repository at the time of review. The source revision is identified above.

The [public engineering page](https://www.splitin.net/engineering/open-internal-tools/pencil) returned HTTP 200 with Vercel’s `react-request-ssr` response header and a heading in the original HTML. This checks the product page. The workflow results above describe the executable itself.

## Acceptance still open

Qualify both an ordinary native build and an automation-enabled build on the release targets, including save, reopen and export.

## Reviewed source

- [docs/automation-bridge.md](https://github.com/splitintech/pencil/blob/860a2e423adcdcdba389c61e67ebca9c6adb205d/docs/automation-bridge.md)
- [CMakeLists.txt](https://github.com/splitintech/pencil/blob/860a2e423adcdcdba389c61e67ebca9c6adb205d/CMakeLists.txt)
- [tests/src/test_documentedits.cpp](https://github.com/splitintech/pencil/blob/860a2e423adcdcdba389c61e67ebca9c6adb205d/tests/src/test_documentedits.cpp)
- [util/tests/test_download_verification.py](https://github.com/splitintech/pencil/blob/860a2e423adcdcdba389c61e67ebca9c6adb205d/util/tests/test_download_verification.py)
- [docs/download-verification.md](https://github.com/splitintech/pencil/blob/860a2e423adcdcdba389c61e67ebca9c6adb205d/docs/download-verification.md)
