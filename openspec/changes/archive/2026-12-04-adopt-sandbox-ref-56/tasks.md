# Tasks

## 1. Adopt the tagged shared files and update guidance

- [x] 1.1 Run the reference propagation dry run from `sandbox-ref-55` to `sandbox-ref-56`. Preserve the active planning directory while giving `--apply` a clean target, then restore it. Verify the 24 shared updates, both new machine helpers, and the manifest pin to `f364e6913959053be1238eef54938b0b708aeb15` with `tests.test_reference_copy`, `tests.test_alignment`, and `tests.test_agent_profile`.
- [x] 1.2 Verify the dry run's thin Bash and PowerShell entries and the protected installed-file inventory with `tests.test_network_runtime.NetworkRuntimeInstallation`. Update `agent/readme-notes.md`, `AGENTS.md`, `docs/setup.md`, and `docs/network-contract.md` for the `sandboxes` machine, host state and overrides, CA handoff, machine recovery, toolchain restore and managed qualification. From the reference checkout regenerate and check the guides with `python3 -I tools/render_docs.py --target ../antigravity-container --tag sandbox-ref-56` and the same command with `--check`.

## 2. Verify Antigravity setup and managed qualification

- [x] 2.1 Update the Antigravity setup PTY and runtime acceptance fixtures as needed. Run `tests.test_setup_wrapper` and the applicable cases in `--setup-runtime`. Verify basic `provider`/`account`/`google-account` defaults, saved `gemini`/`gemini-api` and advanced preferences, one-time acknowledgement, effective budgets, host CA selection without a repeat guest prompt, and retention of the previous release on candidate failure.
- [x] 2.2 Verify automatic qualification for a missing report on a managed Antigravity launch and reuse for a matching identity with a reusable report. Use both provider profiles and exercise the fixed gate, application input after qualification, and refusal before application startup on failure. Extend the existing opt-in setup acceptance case and run `--setup-runtime`, `--qualification` and `--network` as supported. When runtime prerequisites are unavailable, exercise the gate and profile identity with synthetic engine responses and record the real-engine gap.

## 3. Run and record the adoption checklist

- [x] 3.1 From the reference checkout run `python3 -I tools/propagate.py ../antigravity-container sandbox-ref-55 sandbox-ref-56 --checklist`. Run the listed host tests with private storage and attempt `bash tests/run-runtime.sh` with `--setup-runtime`, `--qualification`, `--wrapper`, no options, and `--network` with the selected Antigravity runtime and guard-toolchain images. Run independent checks in parallel with fast economical models where available and serialize modes that share engine resources. Record results, shared-engine use, unavailable prerequisites, and map SHA-256 `f124dcd8048337ee3be59f9bd09a2c22206f56bb2c7fb809929868ab1091155b` in `docs/validation.md`. Run strict OpenSpec change validation and `git diff --check`.

## Follow-up after closure

- On WSL or native Linux, run `bash tools/adoption-run.sh ../antigravity-container sandbox-ref-55 sandbox-ref-56` from `sandbox-container`.
- On Apple Silicon with rootless `libkrun`, verify setup, cold launch, overlapping sessions and last-session shutdown, plus configuration under `${HOME}/.config/sandboxes/antigravity-container/config/`.
- On Windows PowerShell 5.1 and 7, verify `--container-install`, cold launch and last-session shutdown with the WSL Podman Machine, and configuration under `%USERPROFILE%\.config\sandboxes\antigravity-container\config\`. Run `tools/windows-validate.ps1 -Checkout <the Windows checkout>` from the reference repository.
- On both platforms, exercise setup from retained host preferences after machine recreation and restore a saved toolchain when a suitable fixture is available.
- Verify Google account sign-in through the interactive `agy` session and a separate Gemini API-key session as operator checks.
