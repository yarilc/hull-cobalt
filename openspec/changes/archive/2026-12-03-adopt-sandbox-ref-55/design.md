# Design

## Context

See `proposal.md` for motivation and scope.

**Reference range and dry run:**
- `tests/test_reference_copy.py` pins `sandbox-ref-54` at commit `c712cd3b3eff0175f8ba767ebc940c52bdeb98f2`, with `SIBLING = ROOT.parent / 'sandbox-container'`.
- In `../sandbox-container`, tag `sandbox-ref-55` resolves to commit `22391588aaca1e6d65092c23850324059a534f8a`. Commit `c712cd3` is there, but the local tag `sandbox-ref-54` is not.
- A read-only dry run succeeded on 2026-12-03. It ran `tools/propagate.py <antigravity-container> sandbox-ref-54 sandbox-ref-55` from a disposable `git clone --shared` of `../sandbox-container` named `sandbox-container`, with `sandbox-ref-54` recreated at `c712cd3`:
  - 9 modified shared files: `launcher/core.sh`, `launcher/macos/entry.py`, `launcher/macos/guest.py`, `launcher/windows/core.ps1`, `setup/launch.py`, `setup/setup.py`, `tests/test_macos_launcher.py`, `tests/test_setup.py`, `tests/windows/shim_tests.ps1`. None added, removed or not adopted.
  - Current-state references: `AGENTS.md` (2), `docs/setup.md` (2), `docs/network-contract.md` (4 moved, 1 kept). Rendered docs: `README.md`, `docs/macos.md`, `docs/windows.md`.
  - Reference changes in the range: `fix-runtime-ca-staging-path` (`specs: none`) and `simplify-container-setup` (`specs: container-setup, macos-launcher, windows-installation, windows-launcher`).
  - Checklist from `tools/test-areas.json` sha256 `f124dcd8048337ee3be59f9bd09a2c22206f56bb2c7fb809929868ab1091155b`:
    - the host unit run `tests.test_reference_copy tests.test_alignment tests.test_agent_profile`;
    - `--setup-runtime`, `--qualification`, `--wrapper`, the default `tests/run-runtime.sh` and `--network`;
    - images `localhost/antigravity-cli:latest` and `localhost/antigravity-guard-toolchain:development`.
  - The plan's follow-up asks to copy the Darwin dispatch into the Bash entry. That step is already done: `antigravity-container.sh` and `antigravity-container.ps1` match `sandbox-container.sh` and `sandbox-container.ps1` at `sandbox-ref-55` after the name substitution.
- `fix-runtime-ca-staging-path` is already satisfied. `RuntimeTests.setUp` in `tests/test_runtime.py` sets `TMPDIR` to its native home under `ANTIGRAVITY_TEST_STATE_ROOT`, as adopted in `2026-12-03-adopt-sandbox-ref-54` task 2.3.

**Behavior of the shared setup at `sandbox-ref-55` with Antigravity's profile** (from `setup/setup.py`):
- Basic setup selects `provider`, because the profile declares methods. It keeps a saved method that the profile declares (`gemini`) and otherwise uses `account`.
- It sets `yolo` from `approval_bypass_env` (`ANTIGRAVITY_YOLO`). It keeps an existing isolated state and otherwise uses the shared `~/.gemini`.
- It asks the first three budget questions and the CA question, then sets refresh and apply.
- `authenticate(..., offer_login=False)` never asks. For `account`, which has empty `login_args`, it prints `Existing shared account credentials may already be usable...` and `Next authentication action: <command> (sign in inside the interactive session, or reuse your selected existing account state).` The command is the managed command, the Mac command or `antigravity-container.ps1`.
- After an explicit yes, `acknowledge_network` writes `<installation>/network-acknowledgements.json` under the installation lock. Doing so creates the installation root.

**Current Antigravity-owned files:**
- `AGENTS.md` says that setup offers sign-in inside the interactive `agy`.
- `docs/setup.md` describes the single questionnaire. It states that the provider acknowledgement "is required on every setup run" and "kept in memory". It places the sign-in offer in routine and Windows install setup, and its coverage table has no basic-setup row.
- `agent/readme-notes.md` makes no statement about the setup workflow, so the change does not edit it.
- `tests/test_setup_wrapper.py` drives the full questionnaire with `--container-setup` in six tests:
  - `test_pty_questionnaire_before_invalid_provider_runtime_and_missing_image`;
  - `test_setup_plan_names_unenforced_budgets_without_a_question`;
  - `test_setup_without_a_launch_service_offers_only_unrestricted_networking`;
  - `test_questionnaire_cancellation_has_no_mutation`;
  - `test_mirror_questionnaire_requires_acknowledgement_and_skips_authentication`;
  - `test_managed_rerun_reviews_saved_defaults_without_inheriting_launch_values`.

  Its help and argument tests know only `--container-setup`. The mirror test exists only in Antigravity. It accepts the mirror notice, asserts that the installation root does not exist, and then expects the notice again in the same installation.
- `tests/test_setup_runtime.py` uses `--container-setup`, and `answers()` always queues the acknowledgement. `test_fresh_provider_new_terminal_rerun_offline_and_failed_update` runs provider setup three times on one installation. `test_provider_account_sign_in_declined_and_accepted` runs it twice: the second time through `raw_pty_run`, with steps built from `answers()`.
- Specs: Antigravity keeps the mirror acknowledgement in its own requirement. Its `agent-authentication` and `container-launcher` specs name `--container-setup` for the sign-in offer and the option list, outside the reference's four capabilities.

**Planning spikes (2026-12-03, this session):** each ran on a disposable clone of `antigravity-container` on the workspace mount, with the 9 `sandbox-ref-55` shared files copied in. The clones were not kept.
- *Question:* which current Antigravity setup wrapper tests fail with the `sandbox-ref-55` shared files? *Command:* `SANDBOX_TEST_TMPDIR=<workspace scratch> python3 -m unittest tests.test_setup_wrapper`.
  - *Host Python 3.11.2, unchanged tests:* the 6 full-questionnaire tests (11 subtest failures) stop at `No verified same-host Podman launch service is available for basic setup`. The mirror test errors at its Unix socket.
  - *After the six tests were routed to `--container-advanced-setup`:* only the mirror test still fails.
  - *Docgen (`localhost/docgen:1.0.0`, Python 3.12.3) as uid 501:* the mirror test fails with `Unsupported restricted platform [status=ineligible]`. The unmodified `main` checkout fails the same way there.
- *Question:* do the reference's basic PTY tests work with Antigravity's profile? *Command:* the reference's `basic-refresh-failure` harness and its two basic tests, added to the clone and run in Docgen as uid 501. *Result:* both passed.
  - The plan showed `network: provider`, `auth: account`, `config_dir: <home>/.gemini`, `yolo: True`, `protected profile: google-account` and `refresh inspected` images, with no apply question.
  - The second run showed no acknowledgement.

**Observed working session:**
- Linux `aarch64` (`7.2.11-300.fc45.aarch64`). Podman client 4.3.1 uses a rootless Podman 6.2.0 engine (`cgroupfs`) at `CONTAINER_HOST=tcp://127.0.0.1:2375`. Host Python is 3.11.2.
- Images: `localhost/docgen:1.0.0` (Python 3.12.3), `localhost/al2023-systemd:1.0.0` and Rocky Linux 9 `21dfb2320b56` (Python 3.9.25). The Antigravity runtime and guard toolchain images and the pinned ShellCheck and PowerShell images are not loaded.
- Host processes cannot create `AF_UNIX` sockets (`PermissionError: [Errno 1]`), so tests that bind a Unix socket run in Docgen. Docgen runs as root by default, and setup refuses root, so these runs use `--user 501:1000` and `HOME=/tmp`.
- The shared `tests/test_setup.py` fake Podman reports engine architecture `amd64` but image platform `arm64` on this host. Any PTY run that reaches restricted-platform eligibility therefore fails here, while basic tests that stub engine verification do not.
- `$HOME`, `/tmp` and `/var/tmp` are `noexec`. `SANDBOX_TEST_TMPDIR` goes on the workspace mount.

## Goals / Non-Goals

**Goals:**
- Keep the shared files and manifest byte-identical to `sandbox-ref-55`.
- Make Antigravity's own contract, guide and tests describe and exercise both setup commands with the real profile: `account`/`google-account`, `gemini`/`gemini-api`, `ANTIGRAVITY_YOLO`, shared `~/.gemini` and the empty-`login_args` sign-in. No credentials are used.
- Validate in the working session with the propagation checklist, and record every result and session limitation in `docs/validation.md` and `docs/network-contract.md`.

**Non-Goals:**
- Editing shared files. This includes the fake engine's fixed `amd64` architecture: it is a reference fixture and goes to `sandbox-container` as a follow-up.
- Modifying the entries, `Containerfile`, `container-entrypoint.sh`, `agent/profile.json`, `agent/policies/default.json`, `agent/launcher.sh`, `agent/readme-notes.md` or `tests/test_runtime.py`.
- A real-engine basic setup acceptance in `tests/test_setup_runtime.py`. Basic setup always refreshes, which rebuilds the runtime image with network downloads, and the reference added no such test. The PTY tests with the real profile cover the basic flow.
- Real Google sign-in or a real Gemini key, host follow-ups, and copying the parity row to the sibling repositories.

## Decisions

### D1. Propagation through a disposable reference clone

- Use `tools/propagate.py --apply`, so the copy, the manifest, the byte-identity checks, the reference updates and the template rendering go through the sanctioned path.
- If `sandbox-ref-54` is still absent locally, clone `../sandbox-container` with `git clone --shared` into a scratch directory whose basename is `sandbox-container`. Add the local tag `sandbox-ref-54` at `c712cd3b3eff0175f8ba767ebc940c52bdeb98f2`, run the tool from that clone, and delete the clone afterwards. `propagate.py` derives `SIBLING` in `tests/test_reference_copy.py` from its repository basename, so another name would rewrite `SIBLING`.
- `propagate.py` refuses a target with untracked files. Move `openspec/changes/adopt-sandbox-ref-55` out of the checkout before `--apply`. Restore it right after the tool creates and checks out branch `adopt-sandbox-ref-55`, including after a failure.
- *Alternative rejected:* creating the tag in `../sandbox-container`. Adopting into Antigravity must not change another repository's refs.

### D2. Antigravity-owned documentation

- `propagate.py --apply` re-renders `README.md`, `docs/macos.md` and `docs/windows.md` and moves the tag references. Verify them with `python3 -I ../sandbox-container/tools/render_docs.py --target . --tag sandbox-ref-55 --check`. `agent/readme-notes.md` stays unchanged, so the README needs no second render.
- `docs/setup.md`:
  - *Introduction:* new users start with `--container-setup`. A rerun refreshes images automatically; `--container-advanced-setup` reviews every choice and reuses valid artifacts.
  - *Choices and preparation:* split it into a basic part and an advanced part. The basic part has the prompt table (`4g`, `2`, `512`, CA `no`, `/etc/ssl/certs/ca-certificates.crt` read inside the Linux Podman Machine on Windows and macOS) and Antigravity's basic defaults:
    - `provider` with `account`, or a saved `gemini`;
    - `ANTIGRAVITY_YOLO=1`, which adds `agy --dangerously-skip-permissions`, with advanced setup as the way to keep it off;
    - shared `~/.gemini` on a fresh install, and the saved state, worktree and lifetime kept on rerun;
    - a required verified service.

    The advanced part keeps the current text: state, YOLO question, `systemctl --user` activation, unrestricted fallback, separate refresh and apply questions.
  - *Acknowledgements:* replace the "every setup run / kept in memory" sentence. Provider and mirror acceptances are recorded independently in `<installation>/network-acknowledgements.json`, shared by both commands, and kept after a failed refresh or rollback.
  - *Windows:* `--container-install` and `.\antigravity-container.ps1 --container-setup` run basic setup and print the `antigravity-container.ps1` sign-in action. Only `--container-advanced-setup` offers the interactive sign-in and machine path prompts. Set `ANTIGRAVITY_CONTAINER_WSL_INSTALLATION` when advanced setup installed elsewhere.
  - *Readiness and authentication:* the sign-in offer belongs to advanced setup. Basic setup reports `Authentication: pending` with the next action.
  - *Coverage table:* add `Basic setup questions and defaults` and `Mirror upstream visibility acknowledgement`, and update the invocation, questionnaire, service, review, authentication and acknowledgement rows.
- `AGENTS.md`: change the new-user line. Basic `--container-setup` names the command for sign-in inside `agy`, and `--container-advanced-setup` offers the sign-in. Mention that basic setup enables `ANTIGRAVITY_YOLO`. Keep the file concise.

### D3. Antigravity-owned setup tests

- **`tests/test_setup_wrapper.py`:**
  - Route the six full-questionnaire tests listed in Context to `--container-advanced-setup`.
  - Extend `test_setup_entry_rejects_pipes_and_mixed_arguments_but_help_is_independent`, `test_missing_mode_keeps_help_setup_and_fixed_qualification_dispatch` and `test_managed_help_bypasses_corrupt_json_python_and_podman`. Cover `--container-advanced-setup` without a terminal, with `--version`, together with `--container-setup`, and under help precedence. Assert that help lists it.
  - Restructure the mirror test for persistence, using one installation:
    - Decline first, and assert that no installation root, acknowledgement record, state or image operation exists.
    - Accept next, and assert that `network-acknowledgements.json` is `["mirror"]` with mode `0600`, that no `current` or release exists, and that the plan reaches `network: mirror` without an authentication question.
    - Select mirror again and assert that no notice appears.
    - Select provider and assert that the provider notice still appears; decline it and end with Ctrl+D.
  - Add the reference's `basic-refresh-failure` harness operation and Antigravity versions of its tests:
    - `test_basic_pty_reuses_acknowledgement_after_failed_refresh` asserts `network: provider`, `auth: account`, `protected profile: google-account`, `yolo: True` and a `.gemini` `config_dir`. It also asserts the four basic questions and the first-run-only provider notice, and checks that the state, method, permission-bypass, lifetime, path, refresh, apply and sign-in questions are absent and that `current` is unchanged.
    - `test_basic_requires_a_verified_service_without_asking_or_mutating`.
    - `test_basic_rerun_keeps_saved_gemini_method` saves `gemini` and asserts `auth: gemini` and `protected profile: gemini-api`.
  - Add a `basic-authenticate` harness operation that calls `authenticate(value, release, offer_login=False)` with `yes` and `run` replaced by failures. Add `test_basic_account_sign_in_is_named_without_a_prompt`. It asserts status `pending`, no `sign-in now?` question, and a `Next authentication action:` naming the managed command, or `antigravity-container.ps1` with `WRAPPER_WINDOWS_SETUP=1`, with `sign in inside the interactive session`.
- **`tests/test_setup_runtime.py`:**
  - `setup_run` and the `raw_pty_run` call in the sign-in test use `--container-advanced-setup`.
  - `answers()` queues the provider or mirror acknowledgement only while `self.root / 'network-acknowledgements.json'` lacks that mode. Repeated provider runs, the failing old-proxy candidate included, then do not stall.
  - The fresh-provider test asserts the record `["provider"]` after its first run and the absent notice on the rerun. The sign-in test still asserts the `Run Antigravity account sign-in now?` offer.

### D4. Session verification and record

- **Static checks:**
  - `git diff --check`;
  - `bash -n antigravity-container.sh agent/launcher.sh launcher/core.sh tests/run-runtime.sh container-entrypoint.sh`;
  - the render check from D2;
  - Python 3.9.25 `py_compile` of the changed tests in Rocky 9 `21dfb2320b56`;
  - `openspec validate adopt-sandbox-ref-55 --strict`;
  - `bash ../sandbox-container/tools/shellcheck.sh .` and `bash ../sandbox-container/tools/powershell.sh .` when their pinned images can be prepared.
- **Unit suites:**
  - The checklist's host run, with `SANDBOX_TEST_TMPDIR` on a new workspace directory removed afterwards.
  - `tests.test_setup_wrapper`, the adopted `tests.test_setup` and `tests.test_macos_launcher` in Docgen as uid 501:1000.
  - A `tests.test_setup_runtime` import check in Docgen.
  - A test that fails here only for a session reason is recorded as unavailable, with the same-command result on unmodified `main`. The expected case is the mirror acceptance path with the `amd64` fake engine on `aarch64`, or a host `AF_UNIX` refusal.
- **Runner modes:** check once whether the two checklist images exist or can be built from this session's engine. If they can, run the independent modes in parallel on fast subagents, check each report against its log, name the shared engine, and rerun any interference failure alone. If they cannot, record each mode as unavailable with the exact stop reason.
- **Record:** add `## Adoption of \`sandbox-ref-55\` (<date>)` at the top of `docs/validation.md`, following the file's newest-first layout. Base it on the dry-run template, adding the checklist map hash, per-check results, unavailable checks and pending follow-ups. Add the `sandbox-ref-55` result to Antigravity's validation cell in `docs/network-contract.md`, next to the adoption cell that `propagate.py` moves.

## Risks / Trade-offs

- **[A basic rerun turns on `ANTIGRAVITY_YOLO` for existing installations]**, which adds `agy --dangerously-skip-permissions` to every managed launch. → `docs/setup.md` states this before the command, the plan prints `yolo: True`, and the guide points to `--container-advanced-setup` to keep it off. The behavior is the reference contract, so the shared code is not changed.
- **[A basic rerun replaces a saved offline, mirror or unrestricted mode with `provider`]** → Documented in the guide. Advanced setup still proposes the saved mode.
- **[Windows installs no longer offer sign-in during `--container-install`]** → The pending action names `antigravity-container.ps1`, and the first interactive `agy` shows the URL and code flow (`agent-authentication`).
- **[Basic setup rebuilds images even when a release is valid]** → The plan announces it. A failed refresh keeps `current` and the recorded acknowledgement (D3 basic test).
- **[Clone basename or untracked change directory breaks `propagate.py`]** → D1.
- **[Runtime tests stall on a skipped acknowledgement]** → Acknowledgement-aware `answers()` (D3).
- **[Session limits hide regressions]** → The `amd64` fake engine on `aarch64`, the host `AF_UNIX` refusal and the missing images are recorded with baseline comparisons. Host runner modes stay follow-up per `AGENTS.md`.
- **[Transient Docgen read errors on the shared workspace mount]** → One spike run hit `EACCES` while copying the checkout into the fixture root and passed on rerun. Record a rerun when it happens.

## Migration Plan

`propagate.py` moves the pin to `sandbox-ref-55` on branch `adopt-sandbox-ref-55`. Validate in the session, archive with the delta specs synced, and merge into `main` when the operator asks. Existing installations remain readable. An installation without `network-acknowledgements.json` asks once per mode. Rollback reverts the adoption merge; a `sandbox-ref-54` setup ignores the extra record file. Host verification follows closure.
