# Tasks

## 1. Apply the reviewed plan and migrate wrapper-owned files

- [x] 1.1 Run `python3 -I tools/propagate.py ../hull-cobalt hull-ref-12 hull-ref-13` (dry run, identical to the recorded plan), review the `review:` lines and apply it on `adopt-hull-ref-13` with `--apply`.
- [x] 1.2 Move the `agent_help` text verbatim to the LF/ASCII `agent/help.txt`, remove the hook from `agent/launcher.sh`, render `help/` from the reference templates and verify with `--check`.
- [x] 1.3 Remove `ARG OPENSPEC_VERSION`, the npm install, `NODE_EXTRA_CA_CERTS` and the build-time version check from `Containerfile`; update `tests/test_image_pins.py`, `tests/image-smoke.sh` and `tests/test_runtime.py` to assert that `openspec` is absent.
- [x] 1.4 Refresh the hand-written lists and expectations stale from the added shared files: the family-paths literal-scan exclusion, the pinned-image rule in `AGENTS.md` and the help heading in `tests/test_setup_wrapper.py`.
- [x] 1.5 Write the proposal, design, tasks and the delta specs of the applicable reference capabilities; validate strictly.

## 2. Verify in the working session

- [x] 2.1 Run the propagated host triad with a private `HULL_TEST_TMPDIR`, the legacy-name check and the tagged render check with `--check`.
- [x] 2.2 Run `git diff --check`, `bash -n` on the entry scripts and `agent/launcher.sh`, and strict validation of both the change and the main specs; note the pre-existing long-requirement warnings.
- [x] 2.3 Run the credential-free image-pin, wrapper and setup-wrapper suites and record their counts, distinguishing pre-existing platform failures against `main`.
- [x] 2.4 Record the five runner modes as unavailable because the wrapper images are absent and `podman` cannot pull from `localhost`; keep them as follow-up work.
- [x] 2.5 Append the `Adoption of hull-ref-13 (2026-12-09)` entry to `docs/validation.md` with the checklist map digest, one row per command, the reference evidence and the pending follow-ups.

## 3. Close the change

- [x] 3.1 Archive `adopt-hull-ref-13` so the main specs are synchronized, and record the archive directory.
- [x] 3.2 Commit on `adopt-hull-ref-13`, merge `--no-ff` into `main` and leave `main` clean without pushing.

## Follow-up after closure

- on WSL or the native Linux host, from hull-core: bash tools/adoption-run.sh /Volumes/SSD1/Workspace/sandboxes/hull-cobalt hull-ref-12 hull-ref-13
- copy the Darwin dispatch from the reference Bash entry into the wrapper Bash entry, then verify setup and launch on Apple Silicon with rootless libkrun using the docs/macos.md checklist
- on a Windows host, from hull-core: .\tools\windows-validate.ps1 -Checkout <the Windows checkout>, on Windows PowerShell 5.1
