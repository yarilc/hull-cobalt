# Tasks

Session scratch goes under `.scratch/disable-grease-ech-in-restricted-sessions/` in the workspace root, with one directory and one log per subagent or run. Independent checks run in parallel subagents on a cheaper, faster model, each with a prepared script, and every report is checked against its log. At most two containers run at once.

## 1. Branch setup

- [x] 1.1 Create the branch `disable-grease-ech-in-restricted-sessions` in `hull-cobalt` from `main` `cd4742e` and commit this change's planning artifacts on it. Verify that `openspec validate disable-grease-ech-in-restricted-sessions --strict` passes and `git status` is clean.

## 2. Disable Go GREASE ECH in restricted sessions

- [x] 2.1 Update `agent/launcher.sh` to set `AGENT_RESTRICTED_ENV=(GODEBUG=tlsechgrease=0)` with a concise comment explaining that `agy` 1.6.1 (Go 1.28) sends TLS 1.3 GREASE ECH (`0xfe0d`), which the trusted CONNECT proxy rejects with `tls-ech`, while `unrestricted` sessions keep Go's default. Verify with `git diff -- agent/launcher.sh` and `bash ../hull-core/tools/shellcheck.sh .` (or record ShellCheck as unavailable if the lint image is absent in the session) that only `AGENT_RESTRICTED_ENV` changed and no ShellCheck warning is introduced.
- [x] 2.2 Extend `tests/test_wrapper.py` to cover:
  - `unrestricted` sessions do not set `GODEBUG` by default, and `HULL_COBALT_ENV_VARS=GODEBUG` forwards the caller's `GODEBUG` by name without leaking the value into the command line;
  - `offline`, `mirror` and `provider` (`google-account` and `gemini-api`) sessions — including `--hull-shell` — pass `GODEBUG=tlsechgrease=0`;
  - in restricted modes, `GODEBUG=tlsechgrease=0` wins over a toolchain declaring `GODEBUG` and causes `HULL_COBALT_ENV_VARS=GODEBUG` to skip `GODEBUG` with a notice naming the variable.
  Verify with `python3 -B -m unittest -v tests.test_wrapper`.
- [x] 2.3 Extend `test_cli_credentials_and_optional_controls_both_state_modes` in `tests/test_network_runtime.py` to assert `test "$GODEBUG" = tlsechgrease=0` across `controlled-test`, `google-account` and `gemini-api` in both state modes while a conflicting host `GODEBUG` is present. Verify Python syntax on host Python and Python 3.9 (`compile()` in memory on host and in the cached Rocky Linux 9 image when available).
- [x] 2.4 Update `docs/antigravity.md`, `docs/network-contract.md` and `CHANGELOG.md`:
  - in `docs/antigravity.md`, add a compatibility note explaining `agy` 1.6.1's Go 1.28 GREASE ECH behavior, the `tls-ech` proxy denial, and that restricted sessions set `GODEBUG=tlsechgrease=0` without weakening proxy enforcement (leaving `unrestricted` untouched);
  - in `docs/network-contract.md`, update the "Optional traffic and client behavior" section with the `GODEBUG=tlsechgrease=0` restricted-session setting and rationale;
  - in `CHANGELOG.md`, add a `Fixed` entry under `## [Unreleased]`.
  Verify with `python3 -I ../hull-core/tools/render_docs.py --check --target . --tag hull-ref-23` and `python3 -I ../hull-core/tools/legacy-names.py .` that no rendered guide drifted and no legacy name was introduced.

## 3. Integration verification, record and merge

- [x] 3.1 Run the credential-free unit and alignment suites selected for `agent/launcher.sh` and wrapper docs: `tests.test_wrapper`, `tests.test_launcher`, `tests.test_setup`, `tests.test_setup_wrapper`, `tests.test_alignment`, `tests.test_reference_copy`, `tests.test_agent_profile`, `tests.test_image_pins`, and `tests.test_release_packaging`, plus isolated discovery of `tests/test_network_runtime.py`. Verify that every host-runnable test passes with zero regressions against `main`.
- [ ] 3.2 Evaluate the runner modes selected for `agent/launcher.sh` (`--wrapper`, default runtime, `--network`, `--qualification`, `--setup-runtime`). If the session engine lacks required images, ask the user whether to run in an unrestricted session or defer image-dependent modes. Run the selections that fit within the two-container limit (in particular `--wrapper` and, when images and guard allow, `--network -k "test_cli_credentials_and_optional_controls_both_state_modes or test_actual_agy_tool_with_synthetic_gemini_api"`), and record every unavailable mode or 3-container/`newuidmap` check with its exact reason.
- [ ] 3.3 Record a dated `disable-grease-ech-in-restricted-sessions` entry in `docs/validation.md` listing all passed checks, any unavailable checks with their reasons, the requirement to refresh the protected installation and requalify (with no runtime image rebuild needed), and the pending host/real-account follow-ups. Verify with `git diff --check`, `openspec validate disable-grease-ech-in-restricted-sessions --strict` and a final `git diff --stat main` confirming that no shared file, product spec, `openspec/reference-exceptions.json` entry, `agent/profile.json`, `Containerfile` or network policy changed.
- [ ] 3.4 Commit implementation and validation record on `disable-grease-ech-in-restricted-sessions`, run `python3 -I .github/scripts/privacy.py check --ref refs/heads/disable-grease-ech-in-restricted-sessions`, merge into `main` with `--no-ff` using `Merge disable-grease-ech-in-restricted-sessions`, and run `privacy.py check --ref refs/heads/main`. Verify `git status` is clean and remove `.scratch/disable-grease-ech-in-restricted-sessions/` once its results are recorded.

## Follow-up after closure

- Refresh the protected `hull-cobalt` installation on each operator host (`--hull-setup` or managed update) to requalify with the updated `agent/launcher.sh` and verify an authenticated `google-account` provider session (eligibility check and model request) with `agy` 1.6.1 without passing `GODEBUG` manually.
- Run the deferred runner modes (`--network`, including `test_actual_agy_tool_with_synthetic_gemini_api`, `--qualification`, `--setup-runtime`, default mode) on WSL or the macOS Podman Machine at the next host run.
- After the user pushes `hull-cobalt` `main`, confirm hosted CI passes on the published commit and update `hull-core/openspec/workspace-history/memory/status.md` if applicable.

## Workflow follow-up

- After review and an explicit archive request, synchronize `specs/agent-authentication/spec.md` into `openspec/specs/agent-authentication/spec.md`, archive `disable-grease-ech-in-restricted-sessions`, and verify the archived result with `openspec validate --specs` and `tests.test_alignment`.
