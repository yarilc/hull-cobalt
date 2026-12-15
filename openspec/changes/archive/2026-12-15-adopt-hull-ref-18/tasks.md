# Tasks

## 1. Adopt `hull-ref-18`

- [x] 1.1 Dry run and apply `python3 -I tools/propagate.py ../hull-cobalt hull-ref-17 hull-ref-18`; verify the manifest pins `hull-ref-18` and the rendered files pass `render_docs.py --check --target ../hull-cobalt --tag hull-ref-18`.
- [x] 1.2 Declare `AGENT_CACHE_DIRS=()` and `AGENT_SCRATCH_DIRS=()` in `agent/launcher.sh`, update the SELinux paragraph of `docs/setup.md` and the ephemeral home of `docs/antigravity.md`, update the `tmpfs` and `/hull-home` checks of `tests/test_runtime.py`, and keep the guest storage of `tests/test_wrapper.py` off host shares and the probe's below its fixture home; verify `migration_notes()` returns `[]` and `bash -n agent/launcher.sh` exits 0.
- [x] 1.3 Validate `adopt-hull-ref-18` with `--strict` and archive it with spec sync; verify `openspec validate --specs --strict` reports no new warnings.

## 2. Verify adoption in the working session

- [x] 2.1 Run the printed checklist (unit triad, `legacy-names.py`, runner-mode probes) plus `tests.test_wrapper` (on the host and in Docgen, against the `hull-ref-17` baseline) and `tests.test_setup_wrapper`, the tagged `render_docs.py --check`, and `git diff --check`.
- [x] 2.2 Record the results, checklist map digest, reference citation and pending follow-up in `docs/validation.md` under `Adoption of hull-ref-18`, then run and record the CI-equivalent packaging dry-run on the adoption commit.

## Follow-up after closure

- On WSL or the native Linux host, from `hull-core`: `bash tools/adoption-run.sh ../hull-cobalt hull-ref-17 hull-ref-18`.
- On a real host: open a shared-state and an isolated-state Antigravity session and confirm `agy` runs from the executable guest-scratch `/hull-home`, plus `/hull-cache`, `/hull-scratch` and `--hull-cache list`.
