# Tasks

## 1. Adopt the shared files and adapt Antigravity's setup tests

- [x] 1.1 Apply `tools/propagate.py --apply` from `sandbox-ref-54` (`c712cd3b3eff0175f8ba767ebc940c52bdeb98f2`) to `sandbox-ref-55` (`22391588aaca1e6d65092c23850324059a534f8a`) per design D1. Keep `openspec/changes/adopt-sandbox-ref-55` outside the checkout during the clean-tree check, and use a disposable clone named `sandbox-container` if `sandbox-ref-54` is absent locally. Delete the clone afterwards. Verify that:
  - branch `adopt-sandbox-ref-55` is checked out;
  - the 9 shared files match the tag;
  - `tests/test_reference_copy.py` pins `22391588aaca1e6d65092c23850324059a534f8a` and keeps `SIBLING = ROOT.parent / 'sandbox-container'`;
  - `python3 -I ../sandbox-container/tools/render_docs.py --target . --tag sandbox-ref-55 --check` passes;
  - `SANDBOX_TEST_TMPDIR=<new workspace directory> python3 -m unittest tests.test_reference_copy tests.test_alignment tests.test_agent_profile` passes, and the directory is removed afterwards.
- [x] 1.2 Update the existing tests in `tests/test_setup_wrapper.py` per design D3:
  - Route the six full-questionnaire tests to `--container-advanced-setup`.
  - Extend the standalone, pipe, mixed-argument and help-precedence tests to `--container-advanced-setup`, and assert that help lists it.
  - Restructure `test_mirror_questionnaire_requires_acknowledgement_and_skips_authentication`: decline on a fresh installation, accept and check the `["mirror"]` record with mode `0600` and no release, rerun with no mirror notice, then select provider and check that its notice still appears.

  Verify in Docgen (`localhost/docgen:1.0.0`, `--user 501:1000`, `HOME=/tmp`, `SANDBOX_TEST_TMPDIR` on the workspace mount) that these tests pass. A failure caused only by the session, such as `Unsupported restricted platform` from the `amd64` fake engine on `aarch64`, counts only when unmodified `main` fails the same way; record it.
- [x] 1.3 Add the basic-setup coverage to `tests/test_setup_wrapper.py` per design D3:
  - the `basic-refresh-failure` and `basic-authenticate` harness operations;
  - `test_basic_pty_reuses_acknowledgement_after_failed_refresh`, for `provider`, `account`, `google-account`, `yolo: True`, `.gemini`, the four basic questions only, the provider notice only on first use, and `current` unchanged;
  - `test_basic_requires_a_verified_service_without_asking_or_mutating`;
  - `test_basic_rerun_keeps_saved_gemini_method`, for `auth: gemini` and `gemini-api`;
  - `test_basic_account_sign_in_is_named_without_a_prompt`, for a pending status, no sign-in question, and the managed command or `antigravity-container.ps1` with `sign in inside the interactive session`.

  Verify that `python3 -m unittest tests.test_setup_wrapper -v` passes in Docgen as in 1.2, and that Python 3.9.25 `py_compile` of the file succeeds in Rocky 9 `21dfb2320b56`.
- [x] 1.4 Update `tests/test_setup_runtime.py` per design D3:
  - `setup_run` and the sign-in `raw_pty_run` use `--container-advanced-setup`;
  - `answers()` queues the provider or mirror acknowledgement only while `network-acknowledgements.json` lacks that mode;
  - the fresh-provider test asserts the `["provider"]` record and that the rerun shows no notice;
  - the sign-in test still sees the `Run Antigravity account sign-in now?` offer.

  Confirm that `tests/test_runtime.py` keeps its native-volume `TMPDIR` (`fix-runtime-ca-staging-path`). Verify Python 3.9.25 `py_compile` in Rocky 9 `21dfb2320b56` and the module import in Docgen.

## 2. Update Antigravity's setup documentation

- [x] 2.1 Update `docs/setup.md` per design D2: introduction and rerun advice; basic prompt table and Antigravity basic defaults (`provider`/`account` or saved `gemini`, `ANTIGRAVITY_YOLO=1` and `--dangerously-skip-permissions`, shared `~/.gemini`, verified service); the advanced workflow; persistent independent acknowledgements in `<installation>/network-acknowledgements.json`; the Windows install, sign-in action and machine CA path; where the sign-in offer appears; the requirement coverage table. Verify that the guide no longer states that the acknowledgement is required on every run or kept in memory, and that each statement matches the `container-setup`, `agent-authentication`, `windows-launcher`, `windows-installation` and `macos-launcher` delta specs. Verify that the render check from 1.1 still passes.
- [x] 2.2 Update the new-user line in `AGENTS.md` per design D2: basic setup names the command for sign-in inside `agy`, advanced setup offers it, and basic setup enables `ANTIGRAVITY_YOLO`. Verify that `AGENTS.md` names `sandbox-ref-55` wherever it names the current reference and that `git diff --check` passes.

## 3. Session validation and record

- [x] 3.1 Run the checks of design D4 and the propagation checklist (`tools/test-areas.json` sha256 `f124dcd8048337ee3be59f9bd09a2c22206f56bb2c7fb809929868ab1091155b`):
  - Static checks: `git diff --check`, `bash -n antigravity-container.sh agent/launcher.sh launcher/core.sh tests/run-runtime.sh container-entrypoint.sh`, `openspec validate adopt-sandbox-ref-55 --strict`, Python 3.9.25 `py_compile` of the changed tests, and `shellcheck.sh` and `powershell.sh` when their images can be prepared.
  - Unit suites: the host checklist run, and the Docgen runs of `tests.test_setup_wrapper`, `tests.test_setup` and `tests.test_macos_launcher`.
  - Runner modes: `--setup-runtime`, `--qualification`, `--wrapper`, the default `tests/run-runtime.sh` and `--network`, wherever the two checklist images can be prepared. Run independent checks in parallel on fast subagents, check each report against its log, and rerun any interference failure alone.

  Verify that every supported check passes with no regression caused by the change. Note each unavailable check with its exact reason and, where useful, the result on `main`.
- [x] 3.2 Add `## Adoption of \`sandbox-ref-55\` (<date>)` at the top of `docs/validation.md`. Include the propagation summary, the checklist map sha256, the per-check results with the checks that shared the engine, the unavailable session checks with reasons, and the pending follow-ups. Add the `sandbox-ref-55` result to Antigravity's validation cell in `docs/network-contract.md`. Verify that `git diff --check` and `openspec validate adopt-sandbox-ref-55 --strict` pass.

## Follow-up after closure

- On WSL or the native Linux host, from `sandbox-container`: `bash tools/adoption-run.sh ../antigravity-container sandbox-ref-54 sandbox-ref-55`, including production qualification, the session engine cases and the setup runtime acceptance with persistent acknowledgements.
- On Apple Silicon with rootless `libkrun` Podman Machine, using the `docs/macos.md` checklist: `--container-setup`, `--container-advanced-setup` and session launch. `antigravity-container.sh` already has the Darwin dispatch.
- On a Windows host, from `sandbox-container`: `.\tools\windows-validate.ps1 -Checkout <the Windows checkout>` on Windows PowerShell 5.1. Also `--container-install` with basic setup, and the first Google sign-in through `antigravity-container.ps1`.
- Operator acceptance with the adopted release: Google account sign-in after basic setup, the advanced sign-in offer, and the Gemini API key.
- Report to `sandbox-container`: the shared fake engines in `tests/test_setup.py` and `tests/fake_podman.py` always report architecture `amd64`, which blocks restricted setup and wrapper paths on `aarch64` runners.
- After the five wrapper adoptions: copy Antigravity's parity row into `sandbox-container` and the other wrappers.

## Workflow follow-up

- Sync the delta specs into the main specs, archive `adopt-sandbox-ref-55`, commit on `adopt-sandbox-ref-55`, and merge into `main` when the operator asks.
