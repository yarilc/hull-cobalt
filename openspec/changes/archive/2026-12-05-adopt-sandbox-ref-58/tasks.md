# Tasks

## 1. Prepare and adopt the reference tag

- [x] 1.1 Resolve `sandbox-ref-58` in `sandbox-container`. If it is absent, prepare it once for all three adoptions using `python3 -I tools/select-tests.py --tag sandbox-ref-57 6a2f4f1`. Run the available selected checks in full, record each result and unavailability reason in the release entry in `docs/validation.md`, and cite the existing macOS measurement. Update the reference adoption row and create the annotated tag on the release merge. Verify that the tagged code and spec payload matches `6a2f4f1` and that the in-progress provider setup work was excluded.
- [x] 1.2 From `sandbox-container`, run `python3 -I tools/propagate.py ../antigravity-container sandbox-ref-57 sandbox-ref-58` and repeat with `--apply`. Temporarily move this planning directory for the clean-tree check and restore it after the commands, including on failure. Verify branch `adopt-sandbox-ref-58`, eight shared updates, the manifest pin and the unchanged Bash and PowerShell entries with `SANDBOX_TEST_TMPDIR=<private directory> python3 -B -m unittest tests.test_reference_copy tests.test_alignment tests.test_agent_profile`.
- [x] 1.3 Update the defaults and resource examples in the wrapper-owned `docs/setup.md`. Review the regenerated README and guides for sandbox versus VM budgets, dynamic engine limits, macOS manual replacement and WSL 2 guidance. Verify with `python3 -I ../sandbox-container/tools/render_docs.py --target . --tag sandbox-ref-58 --check`.

## 2. Update Antigravity setup and runtime expectations

- [x] 2.1 Update `tests/test_setup_wrapper.py` for the `6g`, `4` and `1024` defaults wherever it checks prompt text, the saved preferences, the setup plan or fallback diagnostics. Preserve the existing authentication, host CA and failed-update assertions. Run `SANDBOX_TEST_TMPDIR=<private directory> python3 -B -m unittest tests.test_setup_wrapper`.
- [x] 2.2 Update `tests/test_runtime.py` to verify the default agent cgroup budgets of 4 CPUs, 6 GiB and 1024 tasks. In `test_engine_process_rlimit_counts_per_container`, supply `ANTIGRAVITY_CONTAINER_PIDS_LIMIT=512` so the existing 520-task neighboring container still exceeds the test budgets. Verify the agent's soft and hard limits of 512, the engine's reported fallback of 460 and the nested run. Exercise both cases with the default runtime runner where its prerequisites are available.

## 3. Verify and record the adoption

- [x] 3.1 Obtain the adopted checklist with `python3 -I ../sandbox-container/tools/propagate.py --checklist . sandbox-ref-57 sandbox-ref-58`. With `localhost/antigravity-cli:latest` and `localhost/antigravity-guard-toolchain:development` as selected, run the five wrapper modes from `tests/run-runtime.sh` (`--setup-runtime`, `--qualification`, `--wrapper`, the default mode and `--network`) where supported. Run `git diff --check` and `openspec validate adopt-sandbox-ref-58 --strict`. Record the checklist map SHA-256, per-command outcomes and unavailable modes in `docs/validation.md`. Cite the release record for shared fixture-only tests and update Antigravity's parity row with the session result.

## Follow-up after closure

- On WSL or native Linux, run `bash tools/adoption-run.sh ../antigravity-container sandbox-ref-57 sandbox-ref-58` from `sandbox-container`. With a registered image toolchain and delegated controllers, measure `cpu.max`, `memory.max` and `pids.max` inside the private engine and confirm 2 CPUs, 4 GiB and 921 tasks for the default sandbox. Exercise the PID fallback on a supported host that lacks the delegated PID controller.
- On Apple Silicon with rootless `libkrun`, run both setup modes with an existing machine and confirm the inspected CPU and memory values. Request a different size and verify the nonzero exit, removal and data-loss guidance and unchanged machine settings. Verify provisioning with custom values on a disposable machine. Record the engine budgets in a session with an image toolchain.
- On Windows PowerShell 5.1, run basic and advanced setup against the active WSL 2 machine. Verify guest-visible CPU and memory are shown separately from the sandbox limits, and check the global configuration and restart guidance. Run `tools/windows-validate.ps1` from the reference checkout and record the results.

## Workflow follow-up

- Synchronize the five spec deltas, archive the completed adoption and commit and merge it when requested. Update the parity record for the three adoptions through the reference propagation procedure.
