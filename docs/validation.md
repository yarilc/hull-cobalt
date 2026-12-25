# Validation record

## Change: `disable-grease-ech-in-restricted-sessions` (2026-12-25)

**Change.** `agent/launcher.sh` sets
`AGENT_RESTRICTED_ENV=(GODEBUG=tlsechgrease=0)` so `agy` 1.6.1 (Go 1.28)
does not send TLS 1.3 GREASE ECH (`0xfe0d`), which the trusted CONNECT proxy
rejects with `tls-ech`; `unrestricted` sessions keep Go's default and the
proxy's ECH and server-name checks are unchanged. Wrapper tests cover the
setting in `offline`, `mirror`, `provider`, `--hull-shell`, toolchain/forwarding
precedence and unrestricted forwarding; `docs/antigravity.md`,
`docs/network-contract.md` and `CHANGELOG.md` document the behavior. No shared
file (`network/`, `setup/`, `launcher/`, `.github/`), product spec,
`openspec/reference-exceptions.json` entry, `agent/profile.json`,
`Containerfile` or network policy changed. Existing installations need no
runtime image rebuild: refresh the protected installation (`--hull-setup` or
managed update) and requalify.

**Session.** Linux `aarch64`, kernel `7.2.11-300.fc45.aarch64`, host Python
3.11.2, workspace on `virtiofs`, rootless Podman server 6.2.1 with client 4.3.1
(`cgroupfs`) over TCP (`CONTAINER_HOST=tcp://127.0.0.1:2375`), unrestricted
with registry access. Test containers ran serially, at most two at once. The
session UID 501 cannot write the engine-owned test volume, so runner modes used
a scratch copy of `tests/run-runtime.sh` with `root` set to this checkout and
`--userns=keep-id --user 1000:1000`; no repository file changed for that. The
static/alignment suites used a private `0700` temporary directory on `/tmp`
because copying fixture files to native xfs or virtiofs raises `EACCES` on the
`security.selinux` extended attributes. Checks that need `AF_UNIX` or isolated
fixture homes ran in `localhost/docgen:1.1.0` (Python 3.12.3) with a private
tmpfs `/work`.

**Images built for validation.** Pulled the exact pinned bases and built
`localhost/hull-cobalt:latest` (`build-inputs-hash`
`abe5b79b924588839a3ce5941ed98d144470c40a5f70eb3ac51c0bc671e680c7`, image
`3707e75944857af82ddd7b384ddc2def43650868913d8cebbddf9323995f9b1e`),
`localhost/hull-cobalt-engine:latest` (`fd723cce3a28...`), and
`localhost/hull-cobalt-guard-toolchain:development` (`b92fed65ef45...`).

| Check | Result |
| --- | --- |
| `python3 -B -m unittest -v tests.test_wrapper` and `tests/run-runtime.sh --wrapper` | Passed: 16 tests, OK, in the built runtime image and in `localhost/docgen:1.1.0`. The three new tests (`test_restricted_sessions_pass_godebug_without_grease_ech`, `test_restricted_godebug_wins_over_toolchain_and_forwarding`, `test_unrestricted_godebug_is_only_forwarded_by_name`) passed. Host Python cannot run the restricted cases in this session: `AF_UNIX` binds are denied and the qualification guest cache lies on `virtiofs`. |
| `tests.test_launcher` (`localhost/docgen:1.1.0` tmpfs) | 176 tests: 1 skipped; 2 subtest failures in `test_selinux_launch_labels_only_the_directories_it_creates` (`layout='isolated'`, `layout='shared'`) reporting `fixture-shell: toolchain library has no container label on this SELinux host: /work/tmp/...`. The same two subtests fail on a `main` baseline. |
| `tests.test_setup` and `tests.test_setup_wrapper` (`localhost/docgen:1.1.0` tmpfs) | Together with `tests.test_wrapper`: 166 tests (16 wrapper + 135 setup + 15 setup wrapper). One failure: `test_selinux_smoke_labels_only_its_disposable_workspace (selinux=True)` expected `label_for_containers` once, called 0 times because the tmpfs fixture already has the container file label; the `main` baseline has 135 setup tests and the same single failure. `tests.test_setup_wrapper` passed: 15 tests, OK. |
| Static, alignment and packaging suites | Passed: `tests.test_alignment`, `tests.test_reference_copy`, `tests.test_agent_profile`, `tests.test_image_pins`, `tests.test_release_packaging` — 127 tests, OK. |
| Isolated `tests/test_network_runtime.py` discovery | Passed: `python3 -I -B -m unittest discover -s tests -p test_network_runtime.py -v` — 8 tests, OK (7 skipped, runtime opt-in disabled). |
| Compilation | Passed: `compile()` in memory for `tests/test_wrapper.py` and `tests/test_network_runtime.py` on host Python 3.11.2 and in cached Rocky Linux 9 image `459155a169a0` (Python 3.9.25). |
| Lint, render, privacy and OpenSpec checks | Passed: `bash -n agent/launcher.sh`; `bash ../hull-core/tools/shellcheck.sh .` (pulled pinned ShellCheck 0.12.0 image, no warnings); `python3 -I ../hull-core/tools/render_docs.py --check --target . --tag hull-ref-23` (also after indexing the new `docs/antigravity.md` section in `agent/readme-notes.md` and re-rendering `README.md`); `python3 -I ../hull-core/tools/legacy-names.py .`; `openspec validate disable-grease-ech-in-restricted-sessions --strict`; `git diff --check`; `python3 -I .github/scripts/privacy.py check --ref refs/heads/disable-grease-ech-in-restricted-sessions` and `--ref refs/heads/main`. |
| `tests/run-runtime.sh --qualification -k QualificationContracts` | Passed: 54 tests, OK (unit contract cases fit the two-container limit). |
| Default runtime mode selection `tests/run-runtime.sh -k test_image_smoke` | Passed: 1 test, OK. |
| Selected network mode `tests/run-runtime.sh --network -k test_cli_credentials_and_optional_controls_both_state_modes -k test_actual_agy_tool_with_synthetic_gemini_api` | Failed in qualification before either test body ran: `status=qualification-required: the qualification container engine did not answer as a rootless engine`. A direct engine probe gives the session reason: `/usr/bin/newuidmap ... write to uid_map failed: Operation not permitted` and `cannot set up namespace using "/usr/bin/newuidmap": exit status 1`. The two provider sessions would also require three containers at once (runner, proxy and agent), above the two-container limit. |
| Unavailable runner modes and checks | `--network` runtime cases, `SessionEngineTests` and engine qualification cases need the unavailable nested session engine (`newuidmap` `Operation not permitted`); `QualificationRuntime` (6 cases), provider setup cases and concurrent/multi-session runtime cases need three containers at once (runner, peer/session and proxy/agent) or the session engine; `--setup-runtime` smoke starts the session engine and fails for the same `newuidmap` reason. |

Follow-up after closure:

- Refresh the protected `hull-cobalt` installation on each operator host (`--hull-setup` or managed update) to requalify with the updated `agent/launcher.sh`, then verify an authenticated `google-account` provider session (eligibility check and model request) with `agy` 1.6.1 without passing `GODEBUG` manually.
- Run the deferred runner modes (`--network`, including `test_cli_credentials_and_optional_controls_both_state_modes` and `test_actual_agy_tool_with_synthetic_gemini_api`; `--qualification` runtime cases; `--setup-runtime`; full default and engine runtime cases) on WSL or the macOS Podman Machine at the next host run.

### Archive, live account verification and hosted CI (2026-12-25)

After `openspec-verify-change` reported no critical issues or warnings, the
change synchronized `Restricted sessions disable Go GREASE ECH` (4 scenarios)
into `openspec/specs/agent-authentication/spec.md`, archived to
`openspec/changes/archive/2026-12-25-disable-grease-ech-in-restricted-sessions/`,
indexed the new `docs/antigravity.md` section in `agent/readme-notes.md` (with
`README.md` re-rendered via `render_docs.py --tag hull-ref-23`), passed
`openspec validate --specs` (24/24), `tests.test_alignment` +
`tests.test_reference_copy` (60/60), `tests.test_release_packaging` (30/30) and
`privacy.py check`, and merged into `main` at `1f01fba`
(`1f01fbaa3fa0c6a02a9f463527d133ad97523d70`, from `a5dd712`).

The operator refreshed their installation and confirmed a live `google-account`
provider session with `agy` 1.6.1 running with `GODEBUG=tlsechgrease=0` set by
the launcher (no manual `GODEBUG` override needed). Remaining operator hosts
still need the same protected-installation refresh and requalification, and the
deferred host runner modes remain pending.

The user pushed `main` at `1f01fba` (`1f01fbaa3fa0c6a02a9f463527d133ad97523d70`).
On 2026-12-25, `git ls-remote --heads` over HTTPS confirmed `main` as the only
published branch on the remote and equal to the local `main`. Through the public
GitHub API, `actions/workflows/ci.yml/runs?head_sha=<commit>` and
`actions/runs/<id>/jobs` show the `CI` run
[`51718326717`](https://github.com/yarilc/hull-cobalt/actions/runs/51718326717)
(`push` event). It passed on attempt 1: its `verify` job completed with success
at 2026-12-25T03:43:36Z, with all 12 steps passed and none skipped, including
the privacy check, static checks, ShellCheck, PSScriptAnalyzer and PowerShell
shim tests, `Host unit tests` and `Release packaging dry-run`. At the user's
request, the merged local branch `disable-grease-ech-in-restricted-sessions`
was deleted after the run passed.

## Adoption of `hull-ref-23`: 2026-12-24

**Adopted.** `hull-core` tag `hull-ref-23`, commit `b9ec8a27b70bf455a633b19f6da928484fff8e1b`, from `hull-ref-22`. The [reference validation](https://github.com/yarilc/hull-core/blob/b9ec8a27b70bf455a633b19f6da928484fff8e1b/docs/validation.md#tag-hull-ref-23-2026-12-24) holds the reference's checks. The adoption checklist used map SHA-256 `cb047a9eefdcef2cdc775d60e9a3c0f0b225b730ad78e720bc8b85a438baa66b`.

`tools/propagate.py --apply` modified seven shared files — `launcher/engine/containers.conf`, `tests/fake_podman.py`, `tests/test_alignment.py`, `tests/test_engine.py`, `tests/test_guard.py`, `tests/test_launcher.py`, `tests/windows/shim_tests.ps1` — and added `tests/common_runtime_cases.py`, `tests/engine_runtime_cases.py`, `tests/spec_alignment.py` and `tests/systemd-sample.{aarch64,x86_64}.Containerfile`. It re-rendered `README.md`, `docs/security.md` and `docs/toolchains.md`, moved the `tests/test_reference_copy.py` manifest and the tag and commit references in `AGENTS.md`, `README.md`, `docs/setup.md` and `docs/network-contract.md`, and wrote `openspec/reference-requirements.json` for `hull-ref-23`.

**Review audit.** All 9 `review:` lines of the plan were checked and are references in prose or fixture code, not hand-written lists of `tests/` files: `AGENTS.md:110`; `agent/launcher.sh:3`; `docs/network-contract.md:36,39,226`; `tests/test_network_runtime.py:274`; `tests/test_setup_wrapper.py:7`; `tests/test_wrapper.py:4,21`. No review line needed an edit.

**Wrapper edits.**

- `tests/test_runtime.py`: removed the wrapper's own `SessionEngineTests`, the helpers and Alpine sample pins used only by it, and every `RuntimeTests` case marked `dropped` for `hull-cobalt` in `docs/launcher-test-map.md#runtime-cases` (15 cases). Kept the five `kept` cases `test_build_context_allows_only_required_inputs`, `test_image_smoke`, `test_account_session_has_no_bus_and_uses_file_tokens`, `test_native_help_and_api_missing_key_without_tty` and `test_tools_without_capabilities`, and the agent part of the `split` case `test_antigravity_settings_win_over_toolchain_variables`: with a toolchain declaring `NOISY_HOME`, the session keeps `NOISY_HOME=/toolchains/noisy` and `AGY_CLI_DISABLE_AUTO_UPDATE=true`. Added the two shared imports on their own lines:
  `from engine_runtime_cases import SessionEngineTests` and
  `from common_runtime_cases import CommonRuntimeTests`.
- `tests/run-runtime.sh`: forwards both `HULL_TEST_ENGINE_SAMPLE` and `HULL_TEST_SYSTEMD_SAMPLE` to the runner container when set.
- `CHANGELOG.md`: added the `hull-ref-23` adoption bullet under `### Changed`, keeping the existing `hull-ref-21` note, and the two `hull-ref-23` Fixed entries: **Nested task limits** and **Image tools in the security guide**.

**Specs.** By rule D4 of `define-two-cycle-process`, `align-nested-task-limit` was transcribed into `openspec/specs/session-container-engine/spec.md` with no wrapper OpenSpec change: added the two verbatim requirements `Nested engine defaults and PID-namespace-safe reconciliation` (2 scenarios) and `Nested containers have no default task limit` (3 scenarios). `tests.test_alignment` reports no spec departures and no stale exceptions against `openspec/reference-requirements.json`.

**Session.** Linux `aarch64`, kernel `7.2.11-300.fc45.aarch64`, host Python 3.11.2, workspace on `virtiofs`, rootless Podman server 6.2.1 with client 4.3.1 over TCP (`CONTAINER_HOST=tcp://127.0.0.1:2375`), without registry access. Subagents on a cheaper, faster model ran prepared scripts with private `TMPDIR` and `HULL_TEST_TMPDIR` directories under the scratch directory; reports were checked against the logs. The first extra-unit run used a longer private path and failed in `test_mirror_questionnaire_requires_acknowledgement_and_skips_authentication` with `AF_UNIX path too long`; the rerun with a shorter private `HULL_TEST_TMPDIR` passed.

| Check | Result |
| --- | --- |
| Post-edit migration and requirement check | `migration_notes()` returned 0 lines; `tests.test_alignment` passed with the spec alignment check green (included in the checklist run below). |
| `HULL_TEST_TMPDIR=<private directory> python3 -B -m unittest -v tests.test_reference_copy tests.test_alignment tests.test_agent_profile tests.test_image_pins` | Passed: 97 tests, OK. |
| Beyond the checklist: `python3 -B -m unittest -v tests.test_setup_wrapper tests.test_release_packaging` | Passed on the shorter-path rerun: 45 tests, OK. |
| Isolated runtime discovery: `python3 -I -m unittest discover -s tests -p test_runtime.py` | Passed: 41 tests skipped (25 `CommonRuntimeTests`, 10 `SessionEngineTests`, 6 `RuntimeTests`). |
| `openspec validate --specs` | Passed: 24 specs, 0 failed. |
| Reference renderer: `python3 -I ../hull-core/tools/render_docs.py --check --target . --tag hull-ref-23` | Passed. |
| `python3 -I ../hull-core/tools/legacy-names.py .` | Passed. |
| `bash -n tests/run-runtime.sh` | Passed. |
| Compilation, host and Python 3.9 | `COMPILE_OK` on host `python3 -I` and in cached Rocky Linux 9 image `459155a169a0` with `--interactive --network=none --read-only` for `tests/test_runtime.py`. |
| Runtime and engine modes | Unavailable: `localhost/hull-cobalt:latest`, `localhost/hull-cobalt-engine:latest`, `localhost/hull-cobalt-guard-toolchain:development` and `quay.io/podman/stable` are absent from the session engine, which has no registry access, and the session cannot start a nested engine (`newuidmap`). `--qualification`, `--wrapper`, the default mode and `--network` are pending host runs. |
| CI-equivalent packaging dry-run at Commit 1 `69fcbea4161e608247059a3b5b4cb5c635079e43` | Passed with `--source-repository yarilc/hull-cobalt`, `--source-revision 69fcbea4161e608247059a3b5b4cb5c635079e43`, `SOURCE_DATE_EPOCH=1798144817`. `sha256sum -c SHA256SUMS`: both archives OK. `--verify-archives`: `Verified hull-cobalt-v1.2.0.tar.gz and hull-cobalt-v1.2.0.zip (91 files): identical trees, manifest complete, --hull-version and --hull-help passed`. Temporary archives were removed. |
| `git diff --check main HEAD` | Passed. |
| `python3 -I .github/scripts/privacy.py check --ref refs/heads/adopt-hull-ref-23` | Passed. |

Follow-up after closure:

- On WSL or the macOS Podman Machine, from `hull-core`, at the next product release: `bash tools/adoption-run.sh ../hull-cobalt hull-ref-15 <new reference>` (pending). It runs the runner modes in full, including the modes unavailable here.
- On a Windows host, from `hull-core`: `.\tools\windows-validate.ps1 -Checkout <the Windows checkout>`, on Windows PowerShell 5.1 (pending).
- Check hosted CI after the operator pushes the merge.

## Change: `polish-align-wrapper-specs-followups` (2026-12-24)

**Edit.** `openspec/specs/container-session/spec.md` line 9 renames the
requirement title "Case-insensitive YOLO environment values" to "Antigravity
YOLO flag"; text and scenarios are unchanged. Fix commit: `43b469f` on
`polish-align-wrapper-specs-followups`.

**Session.** Linux `aarch64`, kernel `7.2.11-300.fc45.aarch64`, host Python
3.11.2, workspace on `virtiofs`, rootless Podman server 6.2.1 with client 4.3.1
(`cgroupfs`) over TCP (`CONTAINER_HOST=tcp://127.0.0.1:2375`). The alignment
module ran through a prepared script; its log was read directly.

| Check | Result |
| --- | --- |
| `git diff d7e80ab HEAD` | One line changed in `openspec/specs/container-session/spec.md`. |
| `openspec validate --specs` | Passed: 24 specs, 0 failed. |
| `openspec validate container-session --type spec --strict` | Passed: specification is valid. |
| `tests.test_alignment` | Passed: 30 tests, OK. |
| `git grep -n "Case-insensitive YOLO environment values" -- openspec/specs` | No matches in current specs (historical archives unchanged). |
| `python3 -I ../hull-core/tools/legacy-names.py .` | Passed. |
| `git diff --check d7e80ab HEAD` | Passed. |
| `python3 -I .github/scripts/privacy.py check --ref refs/heads/polish-align-wrapper-specs-followups` | Passed. |

**Follow-up.** At the wrapper's `hull-ref-23` adoption, its checklist renders
the new `docs/security.md` text; the wrapper's rendered guide stays untouched
in this change.

## Change: `fix-wrapper-netlog-runtime-cleanup` (2026-12-24)

**Cause.** Since `hull-ref-13`, a provider session keeps its traffic log under
`<runtime>/netlog/<project key>/` after shutdown. The stale cleanup assertions
in this wrapper listed `self.runtime.iterdir()` directly, so they failed even
when session cleanup was correct (design D1, D2). This change adds `hull-core`'s
unchanged `NetworkRuntime.sessions()` helper right after `assert_success()` and
uses `list(self.sessions())` at the affected sites.

**Edited sites.** `NetworkRuntime.sessions()` was added. `list(self.runtime.iterdir())`
became `list(self.sessions())` in
`NetworkRuntime.test_provider_uses_real_proxy_and_cleans_resources` (lines 352 and
366 at base) and
`NetworkRuntime.test_cli_credentials_and_optional_controls_both_state_modes`
(line 456 at base). Assertion methods and messages are unchanged. Fix commit:
`96e1256` on `fix-wrapper-netlog-runtime-cleanup`.

**Session.** Linux `aarch64`, kernel `7.2.11-300.fc45.aarch64`, host Python
3.11.2, workspace on `virtiofs`, rootless Podman server 6.2.1 with client 4.3.1
(`cgroupfs`) over TCP (`CONTAINER_HOST=tcp://127.0.0.1:2375`).

| Check | Result |
| --- | --- |
| Source check, base control (`f96a17f`) | Passed: 3 `self.runtime.iterdir()` calls outside `sessions()` (2 in `test_provider_uses_real_proxy_and_cleans_resources`, 1 in `test_cli_credentials_and_optional_controls_both_state_modes`); 0 inside, 0 `self.sessions()` calls. |
| Source check, branch | Passed: 0 calls outside `sessions()`, 1 inside; 3 `self.sessions()` calls in the same two methods; `ast.dump()` parity with `hull-core` `9c7fb93` is `True`; `git grep -nF "runtime.iterdir()"` prints one line, inside `sessions()`. |
| Synthetic `sessions()` check (D4) | Passed: 6 cases (empty runtime; only `netlog/<64 hex>/`; `netlog` plus `session.abcdef123456`; only `netlog-old`; two fresh calls equal; control sees `netlog`). Before the edit it failed naming the missing `sessions` attribute. |
| Compilation, host | Passed: five edited files compiled in memory with `compile(source, path, 'exec')`; `COMPILE_OK 5`. |
| Compilation, Python 3.9 | Passed: `COMPILE_OK 5` in cached Rocky Linux 9 image `459155a169a0` (Python 3.9.25), `--network=none --read-only`, files mounted read-only. |
| Host unit modules | Passed: `tests.test_reference_copy`, `tests.test_alignment`, `tests.test_agent_profile` ran 62 tests, OK. |
| `tests.test_network_runtime` on host | Passed: 8 tests, OK (skipped=7); `test_checkout_installation_holds_every_qualified_file` passed and every `NetworkRuntime` case was skipped with `requires real rootless engine`. |
| Hygiene | Passed: `python3 -I ../hull-core/tools/legacy-names.py .`, `git diff --check f96a17f HEAD`, and `python3 -I .github/scripts/privacy.py check --ref refs/heads/fix-wrapper-netlog-runtime-cleanup`. |

**Unavailable in the session.** `test_provider_uses_real_proxy_and_cleans_resources`
and `test_cli_credentials_and_optional_controls_both_state_modes` were not run:
each needs three containers at once (runner, proxy and agent) and the wrapper's
runtime, proxy and guard toolchain images, which the session engine lacks
(design D6). Their full `bash tests/run-runtime.sh --network` run stays pending
through `tools/adoption-run.sh` on WSL or the macOS Podman Machine at the next
product release.

## Spec alignment with the reference (2026-12-23)

**Change:** `align-wrapper-specs` in `hull-core`.

**Plan counts.** Before: 224 `before` items (91 different, 74 missing, 53 extra, 6 missing capabilities) and 2 `range` items. After: no `before` items and only the two `range` items of `align-nested-task-limit` (`session-container-engine` "Nested containers have no default task limit" and "Nested engine defaults and PID-namespace-safe reconciliation").

**Capabilities created:** egress-traffic-log, persistent-state, project-egress-acl, provider-mode-guidance, toolchain-state and wrapper-help.

**Exceptions (`openspec/reference-exceptions.json`):**
- `container-launcher` "Offline is the default runtime mode" - `omitted`: Antigravity declares authentication methods, so the shared rule defaults to provider mode and `Runtime modes with an offline default` states it.
- `network-egress` "Destination-binding acceptance evidence" - `omitted`: The requirement states the reference repository's acceptance evidence; wrapper adoptions carry their own validation records.
- `persistent-state` "Explicit isolated application home" - `variant`: The wrapper's native configuration directory is `.gemini`; its requirement text names that directory.
- `persistent-state` "Private credential directories" - `variant`: The wrapper's native configuration directory is `.gemini`; its requirement text names that directory.
- `persistent-state` "Resolved state paths and isolation scope" - `variant`: The wrapper's native configuration directory is `.gemini`; its requirement text names that directory.
- `persistent-state` "Shared state by default" - `variant`: The wrapper's native configuration directory is `.gemini`; its requirement text names that directory.
- `runtime-image` "The runtime image starts Bash" - `omitted`: The Antigravity runtime image starts the agent CLI; the wrapper states its image requirements in `container-session`.

**Extras moved:** `network-egress` "Antigravity tools under the outer boundary" to `agent-authentication`; `network-egress` "Measured Google account hosts" to `agent-authentication`; `network-egress` "Other upstreams need named profiles" to `agent-authentication`; `network-egress` "Profile-scoped telemetry exception" to `agent-authentication`; `network-egress` "Separate Google account and Gemini API profiles" to `agent-authentication`; `runtime-image` "Complete documented toolset" to `container-session`; `runtime-image` "Image managed upgrades" to `container-session`; `runtime-image` "Official CLI and compatible Linux runtime" to `container-session`; `runtime-image` "Release artifact download honors the opt-in host CA" to `container-session`; `shared-launcher` "Antigravity session settings from the agent part" to `agent-authentication`; `toolchain-library` "Antigravity session settings win over toolchain variables" to `agent-authentication`.

**Extras deleted or replaced by the reference text:** `container-isolation` "Hardening controls are documented"; `container-isolation` "Sessions drop all capabilities and privilege gains"; `container-isolation` "Sessions have explicit resource budgets"; `container-isolation` "Sessions receive no Podman socket"; `container-isolation` "Terminal-compatible device mounts"; `container-launcher` "Bounded owned session shutdown"; `container-launcher` "Build and invocation preconditions"; `container-launcher` "Cleanup diagnostics preserve primary status"; `container-launcher` "Complete launch engine validation"; `container-launcher` "Interrupted creation is recovered by ownership label"; `container-launcher` "Name collisions are confirmed by ownership"; `container-launcher` "Ownership through interrupted creation"; `container-launcher` "Private state preflight before image operations"; `container-launcher` "Restricted forwarding and secret controls"; `container-launcher` "Rootless lifecycle and identity"; `container-launcher` "Shutdown prerequisite and user guidance"; `container-launcher` "Temporary launch diagnostic cleanup"; `container-launcher` "Terminal independent operation"; `container-launcher` "Transparent wrapper interface"; `container-launcher` "Valid Unix launch endpoint"; `network-egress` "Guard runtime test uses the wrapper's native home"; `network-egress` "Launcher files are protected restricted inputs"; `network-egress` "Mandatory TLS server-name binding"; `network-egress` "Operator-selected runtime modes"; `runtime-image` "Explicit image build inputs"; `runtime-image` "Image working directory exists in the image"; `runtime-image` "Pinned CLI matches the tested policy version"; `runtime-image` "Proxy image acquisition requires maintenance and a digest"; `runtime-image` "Restricted sessions use an immutable runtime image identity"; `runtime-image` "Separate runtime and session engine images"; `runtime-image` "Version updates follow explicit maintenance"; `shared-launcher` "Antigravity agent launcher part"; `shared-launcher` "Antigravity launcher tests cover only Antigravity's part"; `shared-launcher` "Guest storage in the shared core"; `shared-launcher` "Launcher runs on the shared core"; `workspace-mounts` "Dedicated executable scratch and noexec cache"; `workspace-mounts` "Default workspace boundary"; `workspace-mounts` "Explicit parent directory for worktrees"; `workspace-mounts` "Read only system and temporary storage"; `workspace-mounts` "Read-only state"; `workspace-mounts` "Scoped state creation permissions"; `workspace-mounts` "Shared persistent state by default".

**Copies removed from own capabilities:** `container-session` "Restricted launches require current local qualification"; `container-session` "Consistent restricted prerequisite decisions"; `container-session` "Qualification binds agent hardening settings"; `container-session` "Unenforced budgets are announced"; `container-session` "Extra variables forwarded by name"; `container-session` "Leftover delegation opt-in is refused".

**Defects found:** None.

**Checks:**
- `python3 -I tools/propagate.py ../hull-cobalt hull-ref-22 HEAD` from `hull-core`: 2 requirement work items, both `range`; exit 0.
- `openspec validate --specs` in `hull-cobalt`: 24 passed, 0 failed.
- `git diff --check`, `python3 -I ../hull-core/tools/legacy-names.py .` and a title search for the renamed titles outside `openspec/changes/archive/`: passed. The shared `tests/windows/shim_tests.ps1` keeps the pre-`hull-ref-23` test labels until the adoption.
- `python3 -I .github/scripts/privacy.py check --ref refs/heads/align-wrapper-specs`: passed.

No runner mode covers these specification and document changes.

### Fixes after verification (2026-12-24)

**Housekeeping.** Branch `align-wrapper-specs-fixes` from `main`. Product specs take the reference texts of group 10: "Transparent invocation and terminal handling", the renamed "Runtime modes with a profile default", and the seven requirements added to `container-launcher`, `network-egress` and `shared-launcher` ("Approval bypass preference validation", "Launch verification boundaries are documented", "Workspace-index container names", "Owned container identity evidence", "Interrupted creation reconciliation", "Agent session settings win over toolchain variables" and "Other provider upstreams need named profiles").

**Own-capability decisions.**
- **Removed restatements:** `agent-authentication` "Other upstreams need named profiles" (`network-egress/Other provider upstreams need named profiles`) and "Antigravity session settings win over toolchain variables" (`shared-launcher/Agent session settings win over toolchain variables`); `container-session` "Explicit network mode admission" (`network-egress/Runtime modes with a profile default`, `container-launcher/Missing offline installation directs to setup`), "Session environment is fixed by the launcher" and "Shell mode passes its arguments" (`container-launcher/Transparent invocation and terminal handling`, `container-launcher/Extra variables forwarded by name`), "Session name and init process" (`container-launcher/Owned container lifecycle`), "Read-only engine queries are bounded" (`container-launcher/Verified launch engine`), "First-user setup guidance" (`container-launcher/First-user setup and migration guidance`), "Preserve Podman verification response boundaries" (`container-launcher/Single-record launch verification response`) and "Document verification input boundaries" (`container-launcher/Launch verification boundaries are documented`).
- **Split:** `agent-authentication` "Antigravity session settings from the agent part" keeps the entrypoint, `AGY_CLI_DISABLE_AUTO_UPDATE`, removed `DBUS_SESSION_BUS_ADDRESS`, `HULL_COBALT_YOLO` flag and executable temporary storage; ordering and forwarded-variable protection are in `shared-launcher/Agent session settings win over toolchain variables` and `container-launcher/Extra variables forwarded by name`. `container-session` "Case-insensitive YOLO environment values" keeps `HULL_COBALT_YOLO` adding `--dangerously-skip-permissions` and native-argument behavior; boolean validation, shell/probe exclusion, documentation and the boundary are in `container-launcher/Approval bypass preference validation`, `container-isolation/Shell options do not weaken the network boundary` and `container-launcher/Leftover delegation opt-in is refused`.
- **Agent rules kept:** `agent-authentication` "Desktop independent account login", "Persistent credentials and logout", "Explicit API key forwarding", "Antigravity tools under the outer boundary", "Separate Google account and Gemini API profiles", "Measured Google account hosts" and "Profile-scoped telemetry exception"; `container-session` "Official CLI and compatible Linux runtime", "Complete documented toolset", "Image managed upgrades" and "Release artifact download honors the opt-in host CA".
- **Entrypoint requirement added:** `container-session` "Runtime image entrypoint and home" states `/usr/local/bin/hull-cobalt-entrypoint`, `/hull-home` and `HULL_COBALT_CONFIG_DIR=/hull-home/.gemini` from `Containerfile` and the profile.

**Exception reasons edited.** `container-launcher` "Offline is the default runtime mode" names "Runtime modes with a profile default". `runtime-image` "The runtime image starts Bash" names `container-session` "Runtime image entrypoint and home".

**Checks.**
- `python3 -I tools/propagate.py ../hull-cobalt hull-ref-22 HEAD` from `hull-core`: `requirement work: 2`, both `range` (`session-container-engine` "Nested containers have no default task limit" and "Nested engine defaults and PID-namespace-safe reconciliation", both missing).
- `openspec validate --specs`: 24 passed, 0 failed.
- `git diff --check`, `python3 -I ../hull-core/tools/legacy-names.py .` and the title search outside archive and validation record: passed.
- `python3 -I .github/scripts/privacy.py check --ref refs/heads/align-wrapper-specs-fixes`: passed.
- Own-capability check: no restatement remains; each split states only the agent's part; an own requirement states the `/usr/local/bin/hull-cobalt-entrypoint` entrypoint of `Containerfile`.

No runner mode covers these specification and document changes.

### Warning fixes after verification (2026-12-24)

**Housekeeping.** Branch `align-wrapper-specs-warnings` from `main`. Product specs take the reference texts of group 13: `runtime-image` "The runtime image home and working directory" and "The runtime image provides the common toolset" added, "The runtime image sets the default editor" removed, and `container-launcher` "Session containers carry one ownership label" added with `io.hull-cobalt` names.

**Revised own-capability decisions.**
- `container-session` "Complete documented toolset" supersedes the 10.2 decision `agent rule` with `split`: common toolset packages, Python 3, Bubblewrap and `nano` are `runtime-image` requirements; no OpenSpec CLI and the pinned base are `runtime-image` "Runtime image inputs are pinned"; the requirement keeps the Google CLI's extra dependencies (`gzip`, `libc6`, `libgcc-s1`, `libstdc++6`, `openssl`) and the absence of D-Bus and GNOME keyring.
- `container-session` "Runtime image entrypoint and home" becomes "Runtime image entrypoint" (supersedes the entrypoint requirement added after the 10.2 list): it states only `/usr/local/bin/hull-cobalt-entrypoint`; `Containerfile` sets no configuration variable (the shared launcher sets `HULL_COBALT_CONFIG_DIR`), and `runtime-image` "The runtime image home and working directory" states the home and working directory.

**Exceptions edited.** `runtime-image` "The runtime image starts Bash" carries the new digest `f35bfa64762ef87e6b6ba51e443bcbd08c8c2741ce2171fbb33c13501cc1c855` and names `container-session` "Runtime image entrypoint".

**Checks.**
- `python3 -I tools/propagate.py ../hull-cobalt hull-ref-22 HEAD` from `hull-core`: `requirement work: 2`, both `range` (`session-container-engine` "Nested containers have no default task limit" and "Nested engine defaults and PID-namespace-safe reconciliation", both missing); no stale, unknown or unneeded exception.
- `openspec validate --specs`: 24 passed, 0 failed.
- `git diff --check`, `python3 -I ../hull-core/tools/legacy-names.py .` and the title and sentence search outside archive and validation record: passed.
- Image check: each `runtime-image` product requirement that names an image fact and the own entrypoint requirement match `Containerfile`; "The runtime image starts Bash" is declared `omitted`.
- `python3 -I .github/scripts/privacy.py check --ref refs/heads/align-wrapper-specs-warnings`: passed.

No runner mode covers these specification and document changes.

## Real-account checks (2026-12-23)

The operator reported that they tested every version of `hull-cobalt` pushed
to GitHub with a real account, in provider mode, on the Mac and on Windows.
That covers `v1.2.0` and `main` as pushed on 2026-12-23, both with
Antigravity 1.6.1, under the `google-account` profile.

The `gemini-api` profile stays untested with a real key, because no key is
available. Its support remains theoretical, as the provider profile table of
`docs/network-contract.md` states ("real key unverified"). On 2026-12-23 the
user chose to track no follow-up for it: anyone who has a key can confirm
the profile in a new record or open a defect.

This resolves the real-account follow-up of
[Antigravity CLI update (2026-12-20)](#antigravity-cli-update-2026-12-20)
and closes the `gemini-api` follow-up of the `hull-ref-1` adoption.
Authenticated checks that older records list as not yet covered stay as
they are.

## Stale engine wording (2026-12-23)

The [`hull-ref-21` adoption](#adoption-of-hull-ref-21-2026-12-22) of the reference found text that still tied the session engine to the images of the toolchain library. A search of the family's current documents and specs by this update found the rest. Since `always-start-session-engine`, every session starts the engine unless `HULL_COBALT_ENGINE=0`. This maintenance update corrects:

- `AGENTS.md`: the toolchain library bullet said that the engine starts only for an enabled library with images.
- `docs/setup.md`: the engine paragraph of the toolchain section said that new sessions receive the engine when their enabled library contains images.
- `docs/setup.md`: the sentence on sessions before the one-time image store rebuild. They start their engine without the library's image store and warn, as the scenario "Store written for fuse-overlayfs" of `session-container-engine` states, instead of starting without an engine.

`CHANGELOG.md` gains a `Fixed` entry under `[Unreleased]` for the setup guide.

The adoption applied the `always-start-session-engine` deltas to `session-container-engine`, but scenarios of this wrapper's own specs still tied the engine, or the absence of `CONTAINER_HOST`, to library images. They now follow the adopted requirement "Engine in every session". The edits are made in place in the main specs, as rule D4 of `define-two-cycle-process` applies adoption deltas. Changed lines:

- `openspec/specs/network-egress/spec.md` line 44, scenario "Unrestricted keeps current behavior": the session gets a private engine unless `HULL_COBALT_ENGINE=0`, instead of "if the mounted library holds images".
- `openspec/specs/runtime-image/spec.md` lines 186 and 187, scenario "Required engine image is missing": the scenario applies to a session started without `HULL_COBALT_ENGINE=0`, and the guidance names that setting instead of disabling the library, as the launcher's message does.
- `openspec/specs/container-isolation/spec.md` lines 195 and 197: the scenario "Session without library images" becomes "Session without an engine", for a session started with `HULL_COBALT_ENGINE=0`. Its outcome is unchanged.

No code or test changes. The behavior is the one `hull-ref-21` brought.

A subagent on a cheaper, faster model ran the unit command from a prepared script, with its own scratch directory and one log per wrapper. Its report was checked against the logs. The other checks ran in the working session. None used the container engine.

| Check | Result |
| --- | --- |
| Reference `tools/legacy-names.py` on the wrapper, and `git diff --check main HEAD` | Passed. |
| `render_docs.py --check --target ../hull-cobalt --tag hull-ref-22`, with the renderer of `hull-ref-22` | Passed. The renderer of `hull-core` `main` reports `docs/toolchains.md` as out of date, because `align-nested-task-limit` changed its template after the tag; the next adoption brings it. |
| `openspec validate --specs` | Passed: 18 items. With `--strict`, 15 items fail on 37 warnings, "Requirement text is very long (>500 characters)", the same as on `main`; the changed scenarios add or remove none. |
| `HULL_TEST_TMPDIR=<scratch directory> python3 -B -m unittest -v tests.test_reference_copy tests.test_alignment tests.test_agent_profile tests.test_release_packaging`: the host unit modules of the adoption checklist, and the changelog tests | Passed: 92 tests, none skipped. |
| `privacy.py staged` before each commit, and `privacy.py check --ref refs/heads/fix-stale-engine-wording` | Passed. |

No runner mode or other check covers these files, so none is unavailable.

### Follow-up after closure

- Check hosted CI after the operator pushes `main`.

## Adoption of `hull-ref-22`: 2026-12-23

**Adopted.** `hull-core` tag `hull-ref-22`, commit `439f7409ac242912037f36332bb44010534fdf12`, from `hull-ref-21`. `tools/propagate.py` copied three changed shared files, with none added or removed: `tests/guard_runtime_fixture.py`, `tests/test_session.py` and `tests/test_setup.py`. The `tests/test_reference_copy.py` manifest moved to the tag, and the tag and commit moved in `AGENTS.md`, `README.md`, `docs/setup.md` and `docs/network-contract.md`. The plan printed no `review:` or `migration:` line.

**Evidence.** The [reference validation](https://github.com/yarilc/hull-core/blob/a0bd1ece3745ae9e3ceeb2b08eb60c03f32c9821/docs/validation.md#tag-hull-ref-22-2026-12-22) holds the reference's checks of the shared files. Its one reference change, `host-runs-on-wsl-and-macos`, has no spec in this wrapper, and its changelog entry concerns only the reference's setup guide. The adoption checklist used map SHA-256 `d520288993127d23a4577539550c30a9d13c40e711ac65e60a59bc68d6653e56`.

**Session.** Linux `aarch64`, kernel `7.2.11-300.fc45.aarch64`, Python 3.11.2, with the workspace on `virtiofs` and `/tmp` `noexec`, and a rootless Podman 6.2.1 engine over TCP without registry access. A subagent on a cheaper, faster model ran a prepared script with private workspace `HULL_TEST_TMPDIR` and `TMPDIR` directories and one log per command. Its report was checked against the logs. None of these checks used the container engine.

| Check | Result |
| --- | --- |
| `HULL_TEST_TMPDIR=<private directory> python3 -m unittest tests.test_reference_copy tests.test_alignment tests.test_agent_profile` | Passed: 62 tests. |
| Beyond the checklist: `python3 -m unittest tests.test_setup_wrapper`, which imports the copied `tests/test_setup.py` | 15 tests, 1 error: `test_mirror_questionnaire_requires_acknowledgement_and_skips_authentication` stops at its first `AF_UNIX` socket (`EPERM`), before setup runs, so the architecture path it covers is not reached in this session. The other cases passed. |
| `python3 -I ../hull-core/tools/legacy-names.py .` | Passed. |
| Reference renderer, `--check --target ../hull-cobalt --tag hull-ref-22` | Passed. |
| `git diff --check` | Passed, on the working tree before the commit. |
| `bash tests/run-runtime.sh --setup-runtime` | Unavailable: `localhost/hull-cobalt:latest` is absent, and the session engine cannot resolve the image registry to build it. |
| CI-equivalent packaging dry-run at adoption commit `b6dbe55f0ba9874eeb85af77e7ebee6d6f3d6898` | Passed (`--source-repository yarilc/hull-cobalt`, `--source-revision b6dbe55f0ba9874eeb85af77e7ebee6d6f3d6898`, `SOURCE_DATE_EPOCH=1797984823`, `sha256sum -c SHA256SUMS` OK). `Verified hull-cobalt-v1.2.0.tar.gz and hull-cobalt-v1.2.0.zip (91 files): identical trees, manifest complete, --hull-version and --hull-help passed`. The temporary archives were removed. |
| `python3 -I .github/scripts/privacy.py staged` and `check --ref refs/heads/adopt-hull-ref-22` | Passed. |

**Unix socket case (2026-12-23).** The session host denies `AF_UNIX` sockets, so the pending case ran in the container `localhost/docgen:1.1.0` (`arm64`, image `4ce4647d9189`, Python 3.12.3), where they work. The engine was the session's rootless Podman 6.2.1 on the same Linux `aarch64` host, kernel `7.2.11-300.fc45.aarch64`. The container ran as user 1000 with `--network none`, the checkout mounted read-only and `PYTHONDONTWRITEBYTECODE=1`. `HOME` and `HULL_TEST_TMPDIR` pointed to a private `0700` tmpfs owned by that user, because setup refuses an installation path under the world-writable `/tmp` ("Unsafe protected path"). Each run wrote its own log, read in the working session.

| Check | Result |
| --- | --- |
| `python3 -m unittest -v tests.test_setup_wrapper.SetupWrapperTests.test_mirror_questionnaire_requires_acknowledgement_and_skips_authentication` at `main` `941a2bbeaf99d40253d19ccf5d364a02e1ff6814` | Passed: 1 test. Setup accepted the fake engine's `arm64` platform, and the later mirror run reached the installation plan. |
| The same case on a `git archive` export of `e4d448d0fe308100ca3f63ab0384a7b2e72e3a3e`, the `main` before the adoption | Failed, as before the adoption: setup stopped with "Unsupported restricted platform [status=ineligible]: the engine must match the native Linux x86_64 or aarch64 architecture". The export was removed. |

The shared fake engine of `hull-ref-22` therefore fixes the defect that the [`hull-ref-21` adoption](#adoption-of-hull-ref-21-2026-12-22) found. No file changed.

Follow-up after closure:

- On WSL or the macOS Podman Machine, from `hull-core`, at the next product release: `bash tools/adoption-run.sh ../hull-cobalt hull-ref-15 <new reference>` (pending). It runs `--setup-runtime` and the other runner modes in full.
- Where Unix sockets are available: `test_mirror_questionnaire_requires_acknowledgement_and_skips_authentication`: passed, see "Unix socket case (2026-12-23)" above. It confirms the shared fake engine's architecture on `aarch64`.
- Check hosted CI after the operator pushes the merge.

## Change: host-runs-on-wsl-and-macos (2026-12-22)

On SELinux engines, the runtime runner disables labels for the container
that mounts the engine socket. The containers it starts retain their labels.
It forwards `HULL_TEST_ENGINE_SAMPLE` when set. Setup acceptance compares the stable
fields and permissions of reports that require requalification. Reusable reports still
require identical bytes.

`tests/test_runtime.py` selects the admitted Alpine 3.25.1 children `sha256:4982316723c1242097cdb63f1362899011d8f95168da8a619a774453b7d9e1c1` (`amd64`) and `sha256:b5ac4df5e99669dffdfe70f57cf3002dc86c84de66424814811c8c035428ed4a` (`arm64`). [Alpine pin admission](https://github.com/yarilc/hull-core/blob/ac7cbfe45377ed8ba2e18351204abb052e6a5100/docs/validation.md#change-migrate-guard-compiler-alpine-2026-12-19)

The working session used Linux `aarch64`, Python 3.11 and a rootless session
Podman engine. The unit runs used separate private workspace directories.

| Check | Result |
| --- | --- |
| Adoption unit command (`test_reference_copy`, `test_alignment`, `test_agent_profile`, `test_image_pins`, `test_setup_wrapper`) | 86 passed, 1 error on both this branch and `main`. `test_mirror_questionnaire_requires_acknowledgement_and_skips_authentication` could not create an `AF_UNIX` socket in this session (`EPERM`). |
| `bash -n tests/run-runtime.sh`, Python compile, legacy-name and diff checks | Passed. The old Alpine pin is absent from `tests/`. |
| Stubbed Podman and synthetic qualification reports | Passed. The six combinations verified SELinux on and off with populated, unset and empty sample overrides. The report checks accepted refreshed measurement fields and rejected changes to the identity, permissions and reusable bytes. |
| CI-equivalent packaging of `a299e5afa511fccfdf88120cb30e8a7f2723c417` | Passed with `--source-repository yarilc/hull-cobalt`, `--source-revision a299e5afa511fccfdf88120cb30e8a7f2723c417` and `SOURCE_DATE_EPOCH=1797981469`. `sha256sum -c SHA256SUMS` passed. `Verified hull-cobalt-v1.2.0.tar.gz and hull-cobalt-v1.2.0.zip (91 files): identical trees, manifest complete, --hull-version and --hull-help passed`. |
| `privacy.py staged` and `privacy.py check --ref refs/heads/host-runs-on-wsl-and-macos` | Passed. |
| ShellCheck, `--setup-runtime` and the default runtime mode | Unavailable. The pinned ShellCheck and wrapper runtime images were absent. The session engine could not resolve the image registry. |

### Follow-up after closure

- Run this wrapper's adoption checklist on WSL or the macOS Podman Machine
  at the next product release. Include the runtime checks listed as unavailable.
- Check hosted CI after the operator pushes the merge.
- The next reference adoption also supplies the native fake engine architecture for the separately recorded `aarch64` setup case under [Adoption of `hull-ref-21`](#adoption-of-hull-ref-21-2026-12-22).

## Adoption of `hull-ref-21`: 2026-12-22

**Adopted.** `hull-core` tag `hull-ref-21`, commit `ac7cbfe45377ed8ba2e18351204abb052e6a5100`, from `hull-ref-20`. `tools/propagate.py` copied 46 changed shared files, with none added or removed: `.github/scripts/package_release.py`, `.github/scripts/privacy.py`, `launcher/core.sh`, `launcher/engine/containers.conf`, `network/README.md`, `network/agent_profile.py`, `network/control.py`, `network/hull-fetch`, `network/mirror_policy.py`, `network/proxy.py`, `network/qualification_probe.py`, `network/qualification_proxy.py`, `network/qualification_records.py`, `network/qualify.py`, `network/relay.py`, `network/session.py`, `setup/acl.py`, `setup/common.py`, `setup/engine.py`, `setup/netlog.py`, `setup/setup.py`, `setup/toolchains.py`, `tests/fake_podman.py`, the eight fixture help files `tests/fixtures/{agent,shell-agent}/help/{acl,main,netlog,toolchain}.txt`, `tests/test_acl.py`, `tests/test_alignment.py`, `tests/test_engine.py`, `tests/test_guard.py`, `tests/test_launcher.py`, `tests/test_macos_launcher.py`, `tests/test_netlog.py`, `tests/test_network_policy.py`, `tests/test_qualification.py`, `tests/test_release_packaging.py`, `tests/test_session.py`, `tests/test_setup.py`, `tests/test_tls_proxy.py`, `tests/test_toolchains.py` and `tests/windows/shim_tests.ps1`. The `tests/test_reference_copy.py` manifest moved to the tag. `README.md`, `docs/{mirrors,security,toolchains,windows}.md` and `help/{acl,main,netlog,toolchain}.txt` were re-rendered from `hull-core`'s templates, and the tag references in `AGENTS.md`, `docs/setup.md` and `docs/network-contract.md` moved to `hull-ref-21`. The 13 commit-pinned record links of `docs/network-contract.md` were kept unchanged. The plan listed no `review:` or `migration:` line.

**Evidence.** The [reference validation](https://github.com/yarilc/hull-core/blob/ac7cbfe45377ed8ba2e18351204abb052e6a5100/docs/validation.md#release-hull-ref-21-2026-12-22) lists the 13 reference changes the tag carries and holds the reference's checks of the shared files, with its runner modes. The adoption checklist used map SHA-256 `8219f96c605262d19e594a56823e48a248eb02e950c80f8467145236d72efea9`.

**Wrapper edits:**

- The `[Unreleased]` section of `CHANGELOG.md` carries the reference's entries since `hull-ref-20`, worded for this wrapper: tunnel grants, `--hull-netlog --denied`, `HULL_COBALT_ENGINE`, the engine's CPU budget and exec cleanup, the engine in every session, `HULL_COBALT_TOOLCHAINS=0` keeping the engine (breaking) and the mirror sessions' CONNECT frontend, and the advanced setup fix for a profile without shared directories.
- `tests/test_wrapper.py`, `RuntimeTests` in `tests/test_runtime.py` and `tests/test_network_runtime.py` set `HULL_COBALT_ENGINE=0` by default, as the reference's harnesses do (design D8 of `always-start-session-engine`). `SessionEngineTests` keeps the engine.
- In `SessionEngineTests`, `test_no_engine_without_library_images` became `test_engine_without_library_images`, as in the reference: without library images a session now has an engine on `tcp://127.0.0.1:2375` with an empty image store.
- Mirror sessions now run the CONNECT frontend (`add-acl-tunnel-grants`): in `tests/test_wrapper.py`, `restricted_modes()` expects the relay switch `--mirror-with-provider` for mirror sessions. The host run of the unchanged test failed on the old switch.

**Specs.** By rule D4 of `define-two-cycle-process`, the reference deltas were applied directly to this wrapper's main specs, with no wrapper OpenSpec change. Each requirement is a three-way merge of this wrapper's text, the reference's `hull-ref-20` text and its `hull-ref-21` text, with this wrapper's names:

- `network-egress`, from `add-acl-tunnel-grants`: "Restricted sessions have no direct external path" merged word by word without conflict; "Client compatibility does not establish enforcement" merged by hand: the reference's edit applied to this wrapper's wording; "Credential-free local enforcement qualification" merged word by word without conflict.
- `session-container-engine`, from `always-start-session-engine` and `tune-session-engine-capacity`: "Engine for sessions with library images" was renamed "Engine in every session". "Engine in every session" merged word by word without conflict; "Engine mounts only the workspace and the image store" merged by hand: the reference's edit applied to this wrapper's wording; "Engine documentation" replaced, because this wrapper held the old reference text. "Engine storage on kernel overlay" and "Engine budgets" were replaced, because this wrapper held the old reference text. "Empty image store at launch", "Engine errors name the opt-out", "Engine setting in wrapper help" and "Prompt cleanup of finished exec sessions" were added.
- `toolchain-library`, from `always-start-session-engine`: "Self-describing library for the agent" merged word by word without conflict; "Image removal waits for idle engines" merged word by word without conflict.
- `container-setup`, from `fix-hull-ref-20-adoption-defects`: "State mode explanation names the shared directories" was added.

The other reference changes carry no delta for a capability of this wrapper.

**Session.** Linux `aarch64`, kernel `7.2.11-300.fc45.aarch64`, Python 3.11.2, with the workspace on `virtiofs` and `/tmp` `noexec`. The session reached a shared rootless Podman 6.2.1 engine over TCP (client 4.3.1, `crun`, `cgroupfs`), and could not start a session container engine there (`newuidmap`), as the reference's record states.

- Claude Haiku subagents ran a prepared script with its own log: the checklist's unit command with a private workspace `HULL_TEST_TMPDIR`, then `tests/test_wrapper.py` with a native `TMPDIR`. A first run used a longer fixture path. Each report was checked against its log, and none of these checks used the container engine.
- `--hull-build` refuses a TCP engine, so `localhost/hull-cobalt:latest` was built with `podman build --format docker`, the `build-ca` secret and the launcher's `build-inputs-hash` label `abe5b79b924588839a3ce5941ed98d144470c40a5f70eb3ac51c0bc671e680c7`: image `44b531e912afd1be4cce8d21fe4f35fda5839e74790cc6df14da95012aa8f44d`, `arm64`. `localhost/hull-cobalt-engine:latest` (`podman build --pull=never launcher/engine`) is image `7721eb39db932ce7a4326272579d8abdae8225607414264e20beb960d53cf177`, and `localhost/hull-cobalt-guard-toolchain:development` is image `0af81efbad8d0c3dd46ca63c960248424aa313e32712e5d94db861ae7fbaa05d`, both the reference's images.
- The runner modes ran serially in the main session, on the working tree that became the adoption commit. A scratch copy of `tests/run-runtime.sh` ran from the checkout's absolute path and as the engine user (`--user 1000:1000`), because the session UID 501 cannot write the engine-owned test volume. No other line changed.
- A sampler counted the running containers every second. No run had more than two.

| Check | Result |
| --- | --- |
| `HULL_TEST_TMPDIR=<private directory> python3 -m unittest tests.test_reference_copy tests.test_alignment tests.test_agent_profile tests.test_image_pins tests.test_setup_wrapper` | 87 tests: 86 passed and 1 failed. `test_mirror_questionnaire_requires_acknowledgement_and_skips_authentication` fails for the session's architecture: this wrapper's fake engine in `tests/test_setup_wrapper.py` reports `amd64`, so on this `aarch64` host setup stops with "Unsupported restricted platform". It fails the same way on a worktree of `main`. The first run also hit `AF_UNIX path too long` in that case, from the longer fixture path. |
| `python3 -I ../hull-core/tools/legacy-names.py .` | Passed. |
| Beyond the checklist: `python3 -m unittest tests.test_wrapper` on the host | 13 tests, 1 failure: `test_qualification_probe_receives_no_agent_arguments`, because its isolated qualification home lies under the workspace fixture, and the launcher refuses a guest cache on `virtiofs`. It passed in `--wrapper` mode on native storage. |
| `bash tests/run-runtime.sh --setup-runtime`, `test_unrestricted_fresh_setup_and_shell` and `test_shared_state_choice_launches_with_host_gemini` | Failed for the session's reason: setup's smoke session now starts the container engine (`always-start-session-engine`), and the engine did not start in this session: it did not answer as a rootless engine, or it was gone before its budget inspection (`no such container`). The reference's `--setup-runtime` failed the same way. |
| `bash tests/run-runtime.sh --qualification`, 56 of 62 cases | Passed, none skipped: the 54 `QualificationContracts` cases, `test_ordinary_report_check_interruption_preserves_shutdown_budget` and `test_record_publication_is_atomic_and_refuses_unsafe_paths`. |
| `bash tests/run-runtime.sh --wrapper` | Passed: 13 tests, none skipped. |
| `bash tests/run-runtime.sh`, 17 of 21 `RuntimeTests` cases | 16 passed and none skipped. `test_tools_without_capabilities` failed for the session's reason, as at `hull-ref-20`: `bwrap: Can't mount proc on /proc: Operation not permitted`, because this session refuses a new `proc` mount. Not run, because each needs a third container at once: `test_exit_code_and_concurrent_sessions`, `test_process_rlimit_counts_per_container`, `test_toolchain_library_sources_environment_and_read_only_mount` and `test_antigravity_settings_win_over_toolchain_variables`. |
| `bash tests/run-runtime.sh --network` | `NetworkRuntimeInstallation`: `test_checkout_installation_holds_every_qualified_file` passed. |
| Unavailable in the session | `bash tests/run-runtime.sh -k SessionEngineTests` (4 cases), the other `--setup-runtime` cases (`test_fresh_provider_new_terminal_rerun_offline_and_failed_update`, `test_provider_gemini_transcript` and `test_provider_account_sign_in_declined_and_accepted`), the other six `QualificationRuntime` cases of `--qualification` and the 7 `NetworkRuntime` cases of `--network`. They need at least three containers at once, and the session runs at most two; the session engine also cannot start here. |
| Reference renderer, `--check --target ../hull-cobalt --tag hull-ref-21` | Passed. |
| `git diff --check` | Passed, on the working tree before the commit. |
| `openspec validate --specs --strict` (OpenSpec 2.4.1) | No errors. 37 warnings in 15 of 18 specs, the same requirements and messages as on `main`: all for requirement text that already exceeded 500 characters. |
| CI-equivalent packaging dry-run at adoption commit `e7b88a9646a64bfc975b8f43d4f7ebb001d99d0b` | Passed (`--source-repository yarilc/hull-cobalt`, `--source-revision e7b88a9646a64bfc975b8f43d4f7ebb001d99d0b`, `SOURCE_DATE_EPOCH=1797973549`, `sha256sum -c SHA256SUMS` OK). `Verified hull-cobalt-v1.2.0.tar.gz and hull-cobalt-v1.2.0.zip (91 files): identical trees, manifest complete, --hull-version and --hull-help passed`. The temporary archives were removed. |
| `python3 -I .github/scripts/privacy.py check --ref refs/heads/adopt-hull-ref-21` | Passed. |

Follow-up after closure:

- On WSL or the native Linux host, from `hull-core`, at the next product release: `bash tools/adoption-run.sh ../hull-cobalt hull-ref-20 hull-ref-21` (pending). It runs the runner modes in full, including those unavailable here.
- On a Windows host, from `hull-core`: `.\tools\windows-validate.ps1 -Checkout <the Windows checkout>`, on Windows PowerShell 5.1 (pending).
- On each host where this wrapper is installed (pending): rerun `--hull-setup`, because the engine image and the shared setup change, then open a session and confirm that its container engine starts.

## Node.js 24 runtime base (2026-12-20)

This wrapper's part of the `hull-core` planned change
`migrate-hull-runtime-node24`, shipped in product release `v1.2.0`. The
admission, the Node.js 22 to 24 notes and the CLI engine constraints are in
`hull-core` `docs/validation.md`, "Change `migrate-hull-runtime-node24`".
The `hull-core` recheck at 2026-12-20T23:19Z admitted the Node.js 24 index
below: Docker Hub still served it, with no push after 2026-12-19T08:40:29Z,
and nodejs.org listed no Node.js 24.x newer than v24.24.0. The wrapper keeps
`hull-ref-20`.

- **Change:** the root `Containerfile` `FROM` line moves from
  `node:22-bookworm-slim@sha256:bb1bfa8eeb0ecbb463fc52f1b689d147b73f53cc57ab6cf0d22eb27504e27070`
  to
  `node:24-bookworm-slim@sha256:57701ab7c5e907b8a28c043c4ae5dad66156fc2016bc05602f07d688cf2c0202`,
  the digest `hull-core` pins. Also edited: `Containerfile`, the base image in step 2 of "Updating pinned image inputs" in `docs/antigravity.md`, `agent/policies/default.json` `tested.node` (`24 (image base; agy is a native Go binary)`), and the requirement "Runtime image inputs are pinned" of `openspec/specs/runtime-image/spec.md`, whose text names `node:24-bookworm-slim`. `CHANGELOG.md`
  names the previous and new lines. No other pin changes.
- **Image:** `podman build --pull=never` on the session's aarch64 engine
  passed, with the Debian packages fetched over verified HTTPS. In the
  image (`53e25a772df1`): Node.js v24.24.0, npm 11.21.3, Debian 12.15,
  `libc6` 2.36-9+deb12u15, no `openspec`; `agy --version` printed `1.6.1`.
- **Unit tests on the session host** (`HULL_TEST_TMPDIR` on the workspace
  mount): `test_image_pins`, `test_agent_profile`, `test_network_policy`,
  `test_alignment` and `test_reference_copy` ran 90 tests, OK.
  `legacy-names.py` of `hull-core` and `git diff --check` passed.
- **`test_wrapper`** in `localhost/docgen:1.0.0`, because the session host
  denies Unix sockets: 13 tests, OK.
- **Unavailable in the session:** the runner modes of the adoption checklist
  (`--setup-runtime`, `--qualification`, `--wrapper`,
  `-k SessionEngineTests` and `--network`), the session engine and guard
  toolchain images they use, and a maintenance rebuild through the wrapper,
  because the session's Podman service is reached over TCP and the launcher
  accepts only a same-host Unix launch service; the amd64 image. They move to
  the host runs of product release `v1.2.0`.

## Reference changelog entries for v1.2.0 (2026-12-20)

A maintenance update before step 3 of the product release (`hull-core`
`docs/release-cycles.md`). This wrapper shipped `hull-ref-15` in `v1.1.0` and
adopted `hull-ref-16` to `hull-ref-20` without changelog entries. The
`## [Unreleased]` section now carries the reference's unreleased entries, as
completed in `hull-core` ("Changelog completion for v1.2.0"), with the
reference's variable prefix replaced by this wrapper's. An adoption line names
the reference range, and this wrapper's own entries stay in place.
`git diff --check` passed.

## Antigravity CLI update (2026-12-20)

An update check at 2026-12-20T11:05Z, under the admission policy in `hull-core`
`docs/propagation.md` ("Updating pinned upstream inputs"), admits Antigravity CLI
1.6.1. The agent CLI check of 2026-12-20T01:29Z had held this input until 1.6.1
reached 36 hours.

| Input | Current pin | Releases after the pin (publication time, source) | Excluded (condition, source read) | Decision | Pending (candidate at) |
| --- | --- | --- | --- | --- | --- |
| Antigravity CLI | `1.5.25` | 1.5.26 (12-08T03:52Z), 1.5.27 (12-09T00:07Z), 1.5.28 (12-10T07:34Z), 1.5.29 (12-11T06:57Z), 1.5.30 (12-12T08:02Z), 1.5.31 (12-15T01:51Z), 1.5.32 (12-16T06:48Z), 1.6.0 (12-17T16:26Z), 1.6.1 (12-18T21:59Z); GitHub `published_at` of `google-antigravity/antigravity-cli`, later than the 1.6.1 artifact `Last-Modified` (12-18T18:10Z). Both update manifests name 1.6.1 | 1.5.26 to 1.6.0: superseded by 1.6.1, which fixes headless modes (`-p`, `agy models`, `agy agents`, `agy usage`) that opened `/dev/tty` and started `tmux` for terminal probes. `CHANGELOG.md` read from 1.5.26 to 1.6.1 | admit `1.6.1` | none |

- **Review:** 1.6.1 is the newest release and is 37 hours old at the check.
  Its other changes concern plugins, MCP OAuth, the `--hub` Web UI, `agy acp`
  and `agy server`, terminal progress reports and `read_file` defaults. The
  wrapper uses none of the Web UI or server modes, and publishes no port.
- **Artifacts:** both Linux archives come from the official update manifests
  (`1.6.1-5833254750781440`). Their SHA-512 values match the manifests, and
  each archive is byte-identical to the matching GitHub release asset. The
  `1.5.25` `arm64` archive from its pinned URL still matches the previous pin.
- **Static inventory:** the host scan of the `arm64` binaries finds the seven
  `google-account` hosts and `generativelanguage.googleapis.com` in both
  versions. 1.6.1 adds `admob.googleapis.com/mcp`,
  `notebook.googleapis.com/mcp` and `mcp.figma.com/mcp`, which are built-in MCP
  server URLs, and a placeholder issue link; it drops
  `paydeveloper.googleapis.com`. The new hosts stay denied in every profile,
  and the policy revision stays `antigravity-2026-12-07-v1`.
- **Spec lines edited in place** (`openspec/specs/network-egress/spec.md`,
  "Measured Google account hosts" and "Profile-scoped telemetry exception"):
  the version in "For `agy` 1.6.1, `google-account` SHALL allow", the
  measurement sentence ("static inventory on 1.6.1 and 1.5.25, and by
  operator-run authenticated sessions"), the eligibility scenario, the
  exception sentence and the telemetry scenario. The hosts are unchanged.
- **Other edits:** `Containerfile` (version, both URLs and SHA-512 values),
  `tested.cli` in `agent/policies/default.json`, the `Containerfile` and profile
  rows of `docs/network-contract.md` (which also corrects the stale policy
  revision), a pointer from "Updating pinned image inputs" in
  `docs/antigravity.md` to the admission policy, and the `CHANGELOG.md` entry.

Session checks (Linux `aarch64`, Python 3.11.2, session engine Podman 6.2.0):

- **Image build:** `podman build --pull=never` from the pinned
  `node:22-bookworm-slim` base built image `777a6ca884c5` from the pin
  commit's `Containerfile`. In a container with no network, a read-only root,
  all capabilities dropped and user 1000, `agy --version` printed `1.6.1`;
  `openspec` is absent and Node.js is v22.24.0.
- **Host unit tests:** `test_image_pins`, `test_agent_profile`,
  `test_network_policy`, `test_alignment`, `test_reference_copy`,
  `test_release_packaging` and `test_setup_wrapper` ran 133 tests: 132 passed.
  `test_mirror_questionnaire_requires_acknowledgement_and_skips_authentication`
  failed with `AF_UNIX path too long`, from the session's long scratch path.
- **`tests.test_wrapper`** in `localhost/docgen:1.0.0`, because the session host
  denies Unix sockets: the first run failed all 13 tests because its scratch
  directory was world-writable, a defect of the run script. With a private
  directory on the workspace mount, 12 passed and
  `test_qualification_probe_receives_no_agent_arguments` failed, because the
  guest cache refuses the `virtiofs` workspace. With the directory on the
  container's native storage, all 13 passed.
- **Unavailable in the session:**
  `test_mirror_questionnaire_requires_acknowledgement_and_skips_authentication`.
  In `localhost/docgen:1.0.0` as user 1000, setup stops at the platform gate
  ("the engine must match the native Linux x86_64 or aarch64 architecture"),
  and `main` at `b4dbad0` fails the same way there. The runner modes need a
  protected installation, the guard and more than two containers.
- **Other checks:** packaging dry-run with `--verify-archives` at the pin
  commit `400c3ce` (91 files, identical trees); `git diff --check`; the
  `hull-core` legacy-name check; `privacy.py check --ref antigravity-1.6.1`.
  All passed.

Follow-up after closure:

- On each host, rebuild with `HULL_COBALT_MAINTENANCE=1 --hull-build` and
  rerun `--hull-setup`, because the runtime image identity changes.
- `test_mirror_questionnaire_requires_acknowledgement_and_skips_authentication`
  and the runner modes `--wrapper`, `--setup-runtime`, `--qualification`,
  `--network` and the default mode, through `tools/adoption-run.sh` after the
  next product release.
- A `google-account` session with a real account, and the Gemini API key
  profile, separately authorized by the operator: the account session
  passed; the Gemini API key profile stays untested, with no follow-up. See
  "Real-account checks (2026-12-23)" above.

## Adoption of `hull-ref-20`: 2026-12-19

**Adopted.** `hull-core` tag `hull-ref-20`, commit `1c2859840711160633d319274258df359e025ba0`, from `hull-ref-19`. `tools/propagate.py` copied 15 shared files: `.github/scripts/package_release.py`, `.github/workflows/ci.yml`, `.github/workflows/release.yml`, `launcher/engine/Containerfile`, `network/Containerfile`, `network/README.md`, `network/control.py`, `network/guard-build.Containerfile`, `tests/test_alignment.py`, `tests/test_guard.py`, `tests/test_launcher.py`, `tests/test_platform.py`, `tests/test_release_packaging.py`, `tests/test_setup.py` and `.github/scripts/privacy.py`. The privacy gate `.github/scripts/privacy.py` is new in this wrapper. The `tests/test_reference_copy.py` manifest moved to the tag, `README.md` was re-rendered from `hull-core`'s templates, and the tag references in `AGENTS.md`, `docs/setup.md` and `docs/network-contract.md` moved to `hull-ref-20`. The 39 commit-pinned record links of `docs/network-contract.md` were kept unchanged.

**Evidence.** The [reference validation](https://github.com/yarilc/hull-core/blob/1c2859840711160633d319274258df359e025ba0/docs/validation.md#release-hull-ref-20-2026-12-19) lists the changes the tag carries and holds the reference's checks of the shared files, with its runner modes. The adoption checklist used map SHA-256 `8e60056d2c74cb7972deb8b04dd2b4ca11e539e7bdb2d389dc411dea8ac7c608`.

**Wrapper edits.** None. The two `AGENTS.md` lines that name `.github/scripts/privacy.py` belong to the family block, and they are correct now that the file exists. `migration_notes()` returns `[]`.

**Specs.** The archived change `2026-12-19-adopt-hull-ref-20` synced `network-egress` with `fix-non-dumpable-guard-tests`. In "Restricted sessions run the application under a confined init", the waiting guard is non-dumpable, and the "Confined supervisor" scenario adds that the application cannot list the waiting guard's descriptors or open its memory. The block starts from this wrapper's text, which already carried the reference's wording, and keeps every scenario.

**Session.** Linux `aarch64`, Python 3.11.2, private `0700` workspace-mounted `HULL_TEST_TMPDIR` (`/tmp` is `noexec`). One Claude Haiku subagent ran a prepared script with its own log: the unit triad, `legacy-names.py`, `git diff --check`, the tagged render check, `openspec validate --specs --strict` against `main`'s warnings, the packaging dry-run at the adoption commit and the privacy check of the branch. Its report was checked against its log, and none of these checks used the container engine.

The runner modes ran serially in the main session, on the session's TCP-connected Podman 6.2.0 engine, by the method of the reference's "Release `hull-ref-20`" record:

- `--hull-build` refuses a TCP engine, so `localhost/hull-cobalt:latest` was built with `podman build --format docker` and the launcher's `build-inputs-hash` label `b543e3cfcf04b1857a2649f4ad5c42a43a5ed245989dc2e511ec6dd65d500ee3`: image `ba7fe437da832c380674090d70d520dd5e930f9136540ddf1ef4741e6d98559f`, `arm64`. The guard toolchain `localhost/hull-cobalt-guard-toolchain:development` was built from `network/guard-build.Containerfile` on Alpine 3.25.1: image `4dcdcb7b36995d7e7bf69f8de738ec627599fac002081496fe102d461f7c0964`.
- A scratch copy of `tests/run-runtime.sh` ran from the checkout's absolute path and as the engine user (`--user 1000:1000`), because the session UID 501 cannot write the engine-owned test volume. No other line changed.
- A sampler counted the running containers every second. No run had more than two: the runner and one test container.

| Check | Result |
| --- | --- |
| `HULL_TEST_TMPDIR=<private directory> python3 -m unittest tests.test_reference_copy tests.test_alignment tests.test_agent_profile` | Passed: 63 tests, none skipped. |
| `python3 -I ../hull-core/tools/legacy-names.py .` | Passed. |
| `bash tests/run-runtime.sh --setup-runtime`, the unrestricted cases | `test_unrestricted_fresh_setup_and_shell` and `test_shared_state_choice_launches_with_host_gemini` passed. |
| `bash tests/run-runtime.sh --qualification`, 50 of 56 cases | Passed, none skipped: the 48 `QualificationContracts` cases, and `test_ordinary_report_check_interruption_preserves_shutdown_budget` and `test_record_publication_is_atomic_and_refuses_unsafe_paths`, the two `QualificationRuntime` cases the reference ran. |
| `bash tests/run-runtime.sh --wrapper` | Passed: 13 tests, none skipped. |
| `bash tests/run-runtime.sh --network`, `NetworkRuntimeInstallation` | `test_checkout_installation_holds_every_qualified_file` passed. |
| Unavailable in the session | `bash tests/run-runtime.sh -k SessionEngineTests` (4 cases), the other `--setup-runtime` cases (`test_fresh_provider_new_terminal_rerun_offline_and_failed_update`, `test_provider_gemini_transcript` and `test_provider_account_sign_in_declined_and_accepted`), the other six `QualificationRuntime` cases of `--qualification` and the 7 `NetworkRuntime` cases of `--network`. They need at least three containers at once, and the session runs at most two: the runner beside a session and its engine, the restricted setup's qualification, the qualification peer and probe, and the guarded proxy and agent. The session engine also never reached readiness in this session (`newuidmap`), as the reference's record states. |
| Beyond the checklist: `bash tests/run-runtime.sh`, 17 of 21 `RuntimeTests` cases | 16 passed and none skipped. `test_tools_without_capabilities` failed for the session's reason: `bwrap: Can't mount proc on /newroot/proc: Operation not permitted` inside the nested session engine, the session failure that earlier records of this wrapper name. Not run, because each needs a third container at once: `test_exit_code_and_concurrent_sessions`, `test_process_rlimit_counts_per_container`, `test_toolchain_library_sources_environment_and_read_only_mount` and `test_antigravity_settings_win_over_toolchain_variables`. |
| Reference renderer, `--check --target ../hull-cobalt --tag hull-ref-20` | Passed. |
| `git diff --check` | Passed, between `main` and the adoption commit, and on the working tree. |
| Strict validation of `adopt-hull-ref-20` | Valid, with no warnings. The archive's proposal check warned that the Why section exceeded 1000 characters, and it was shortened to 745 characters before the commit. |
| `openspec validate --specs --strict` after the archive | No errors. 36 warnings in 15 of 18 specs, the same requirements and messages as on `main`: all for requirement text that already exceeded 500 characters. |
| CI-equivalent packaging dry-run at adoption commit `2d897e73a34e7db0b24a516e1850404578565c21` | Passed (`--source-repository yarilc/hull-cobalt`, `--source-revision 2d897e73a34e7db0b24a516e1850404578565c21`, `SOURCE_DATE_EPOCH=1797715837`, `sha256sum -c SHA256SUMS` OK). `Verified hull-cobalt-v1.1.0.tar.gz and hull-cobalt-v1.1.0.zip (91 files): identical trees, manifest complete, --hull-version and --hull-help passed`. The temporary archives were removed. |
| `python3 -I .github/scripts/privacy.py check --ref refs/heads/adopt-hull-ref-20` | Passed. |

Follow-up after closure:

- Pushed on 2026-12-19 at `f842c8e`. [Hosted CI failed at Host unit tests](https://github.com/yarilc/hull-cobalt/actions/runs/50550934731). The fix-wrapper-image-pin-tests change corrects the guard recipe's unpinned package test.
- On WSL or the native Linux host, from `hull-core`: `bash tools/adoption-run.sh ../hull-cobalt hull-ref-19 hull-ref-20` (pending). It runs the runner modes in full, including those unavailable here.
- On each host where this wrapper is installed (pending): rerun `--hull-setup`, because the proxy, engine and guard images change, then confirm restricted qualification.

## Adoption of `hull-ref-19`: 2026-12-17

**Adopted.** `hull-core` tag `hull-ref-19`, commit `7d06d4ec04ba8ab26c66ad04331ae48375f28502`, from `hull-ref-18`. `tools/propagate.py` copied 10 shared files: `launcher/engine/Containerfile`, `launcher/engine/storage.conf`, `network/qualify.py`, `setup/engine.py`, `setup/setup.py`, `setup/toolchains.py`, `tests/test_engine.py`, `tests/test_qualification.py`, `tests/test_setup.py` and `tests/test_toolchains.py`. The `tests/test_reference_copy.py` manifest moved to the tag, `README.md` and `docs/toolchains.md` were re-rendered from `hull-core`'s templates, and the tag references in `AGENTS.md`, `docs/setup.md` and `docs/network-contract.md` moved to `hull-ref-19`. The 13 commit-pinned record links of `docs/network-contract.md` were kept unchanged.

**Evidence.** The [reference validation](https://github.com/yarilc/hull-core/blob/7d06d4ec04ba8ab26c66ad04331ae48375f28502/docs/validation.md#release-hull-ref-19-2026-12-17) holds the shared fixture unit results, Python 3.9 compilation and the packaging dry-run, and cites the macOS runtime evidence for the kernel-overlay engine. The adoption checklist used map SHA-256 `0b396a568f311178a932e50a7136dc31ba3e71730b98e8c822292a438e3e7bb4`.

**Wrapper edits:**

- `docs/setup.md` carries the reference's one-time image store rebuild, after its shared-store paragraph and before "The previous release is retained.": setup checks `.images/storage/overlay/.has-mount-program`, deletes an old-format store without image toolchains after consent, and otherwise stops with the steps for macOS and Windows (recreate the machine, restore, and rebuild the local images with their kits) and for native Linux (remove, rerun setup, add again).

The plan's `migration:` lines are gone (`migration_notes()` returns `[]`).

**Specs.** The archived change `2026-12-17-adopt-hull-ref-19` synced `session-container-engine`, `toolchain-library` and `container-setup` with `use-native-overlay-in-session-engine` and `rebuild-local-images-after-machine-recreation`. It added `Engine storage on kernel overlay`, `Old-format image store is refused`, `Restore reports local images lost with the machine`, `Setup deletes an empty old-format image store` and `Setup stops on an old-format store with image toolchains`; it added `Local images on machine hosts are documented` in the reference's final text: this wrapper never synced it from `document-machine-lease-contract`. The modified requirements start from this wrapper's own text and carry only the reference's edits.

**Session.** Linux `aarch64`, Python 3.11.2, private `0700` workspace-mounted `HULL_TEST_TMPDIR` (on `fuseblk`; `/tmp` is `noexec`). One Claude Haiku sub-agent per wrapper ran the unit triad, `legacy-names.py`, `git diff --check`, the tagged render check and strict OpenSpec validation on the uncommitted adoption, each report checked against its log; none of them used the container engine. The serial runner probes and the packaging dry-run ran in the main session, on the session's TCP-connected Podman 6.2.0 engine.

| Check | Result |
| --- | --- |
| `HULL_TEST_TMPDIR=<private directory> python3 -m unittest tests.test_reference_copy tests.test_alignment tests.test_agent_profile` | Passed: 63 tests, none skipped. |
| `python3 -I ../hull-core/tools/legacy-names.py .` | Passed. |
| `bash tests/run-runtime.sh` modes `--setup-runtime`, `--qualification`, `--wrapper`, `-k SessionEngineTests`, `--network` | Unavailable (exit `1`) because `localhost/hull-cobalt:latest` is not built in this session (`Build the image first`). |
| Reference renderer, `--check --target ../hull-cobalt --tag hull-ref-19` | Passed. |
| `git diff --check` | Passed, against `main`, on the uncommitted adoption (untracked files included) and again on the adoption commit. |
| Strict validation of `adopt-hull-ref-19` | Valid, with no warnings. |
| `openspec validate --specs --strict` after the archive | No errors. 36 warnings in 15 of 18 specs, the same requirements and messages as on `main`: all for requirement text that already exceeded 500 characters. No added or modified requirement crosses the limit. |
| CI-equivalent packaging dry-run at adoption commit `d1dd1753dcd461f7cbb0b1287564e843010bffaf` | Passed (`--source-repository yarilc/hull-cobalt`, `--source-revision d1dd1753dcd461f7cbb0b1287564e843010bffaf`, `sha256sum -c SHA256SUMS` OK). `Verified hull-cobalt-v1.1.0.tar.gz and hull-cobalt-v1.1.0.zip (91 files): identical trees, manifest complete, --hull-version and --hull-help passed`. The temporary archives were removed. |

Follow-up after closure:

- On WSL or the native Linux host, from `hull-core`: `bash tools/adoption-run.sh ../hull-cobalt hull-ref-18 hull-ref-19` (pending). It covers the runner modes that need the wrapper's image.
- On each host where this wrapper is installed (pending): rerun `--hull-setup`, rebuild an old-format image store once as `docs/setup.md` describes, then open a Antigravity session with a library image and confirm that its engine runs on kernel overlay.

## Adoption of `hull-ref-18`: 2026-12-15

**Adopted.** `hull-core` tag `hull-ref-18`, commit `93259e4095c57536d51be6c6b385d43907f9dd48`, from `hull-ref-17`. `tools/propagate.py` copied 34 shared files and added `setup/cache.py`, `tests/test_cache.py`, `tests/fixtures/agent/help/cache.txt` and `tests/fixtures/shell-agent/help/cache.txt`. The `tests/test_reference_copy.py` manifest moved to the tag, and `README.md`, `docs/{linux,macos,windows,mirrors,security,toolchains}.md` and `help/{main,cache}.txt` were re-rendered from `hull-core`'s templates.

**Evidence.** The [reference validation](https://github.com/yarilc/hull-core/blob/93259e4095c57536d51be6c6b385d43907f9dd48/docs/validation.md#release-hull-ref-18-2026-12-15) holds the shared fixture unit results, Python 3.9 compilation, PowerShell checks and the packaging dry-run. The adoption checklist used map SHA-256 `df93ba54c90bc8562e50f4a050d9ea60c9992c1de0c859f469f8743b954051a3`.

**Wrapper edits:**

- `agent/launcher.sh` declares `AGENT_CACHE_DIRS=()` and `AGENT_SCRATCH_DIRS=()`: the profile declares no `native.cache_dirs` or `native.scratch_dirs`. It keeps `native.exec_tmp`, so `/tmp` and the guest-scratch home stay executable.
- `docs/setup.md` carries the reference's SELinux labeling paragraph and keeps its pointer to the macOS guide; `docs/antigravity.md` describes the executable guest-scratch ephemeral home instead of the 512 MiB `tmpfs`.
- `tests/test_runtime.py` checks the 128, 64 and 32 MiB `tmpfs` sizes and an executable, private `0700` guest-scratch `/hull-home` that is not a `tmpfs`.
- `tests/test_wrapper.py` points `XDG_CACHE_HOME` and `XDG_STATE_HOME` at a native temporary directory when its base lies on a host share, and its qualification probe case clears both, as the reference's tests do. Without it, every launch in the test refused the `virtiofs` guest cache under the session's workspace-mounted `HULL_TEST_TMPDIR`.

The plan's `migration:` lines are gone (`migration_notes()` returns `[]`), and `bash -n agent/launcher.sh` passes.

**Specs.** The archived change `2026-12-15-adopt-hull-ref-18` synced `container-isolation`, `container-setup`, `dependency-mirror`, `macos-launcher`, `network-egress`, `shared-launcher`, `windows-launcher` and `workspace-mounts` with the reference's storage changes, and added the `storage-classes` and `guest-cache-management` specs.

**Session.** Linux `aarch64`, Python 3.11.2, private `0700` workspace-mounted `HULL_TEST_TMPDIR` (on `virtiofs`; `/tmp` is `noexec`). Parallel Claude Haiku sub-agents ran the unit modules, each report checked against its log. `tests.test_wrapper` also ran in `localhost/docgen:1.0.0` (Python 3.12.3, as root, `--network=none`, `HULL_TEST_TMPDIR` on the container's native root filesystem). The three wrappers' candidate and `hull-ref-17` baseline runs shared the session's TCP-connected Podman 6.2.0 engine at the same time; no failure came from that sharing. The baseline is the wrapper's `main` at `hull-ref-17`, extracted with `git archive`. Static checks, the tagged render check, the serial runner probes and the packaging dry-run ran in the main session.

| Check | Result |
| --- | --- |
| `HULL_TEST_TMPDIR=<private directory> python3 -m unittest tests.test_reference_copy tests.test_alignment tests.test_agent_profile` | Passed: 63 tests, 1 skipped (`test_protected_path_and_writable_overlap`, needs `HULL_TEST_STATE_ROOT`). The sibling checks passed. |
| `python3 -m unittest tests.test_wrapper`, session host | 13 tests; 6 failing methods: the restricted cases, whose synthetic installation's `network/control.py` cannot bind its `AF_UNIX` socket here, and the qualification probe, whose fixture home lies on the `virtiofs` `HULL_TEST_TMPDIR`. On the `hull-ref-17` baseline 7 methods fail, a superset, with `ineligible restricted platform`, because its `tests/fake_podman.py` reports `amd64` on this `aarch64` session. No method fails only on the candidate. |
| `python3 -m unittest tests.test_wrapper`, Docgen | Passed: 13 tests. The baseline has 7 failing methods there, for the same `amd64` fixture reason. |
| `python3 -m unittest tests.test_setup_wrapper` | 15 tests; 1 error, `test_mirror_questionnaire_requires_acknowledgement_and_skips_authentication`, because this session denies `socket(AF_UNIX)`. The same error occurs on the wrapper's `main` at `hull-ref-17`. |
| `python3 -I ../hull-core/tools/legacy-names.py .` | Passed. |
| `bash tests/run-runtime.sh` modes `--setup-runtime`, `--qualification`, `--wrapper`, `default`, `--network` | Unavailable (exit `1`) because `localhost/hull-cobalt:latest` is not built in this session (`Build the image first`). |
| Reference renderer, `--check --target ../hull-cobalt --tag hull-ref-18` | Passed. |
| `git diff --check`, `bash -n` on the entry, the core and the agent part | Passed. |
| Strict validation of `adopt-hull-ref-18` | No errors. 5 warnings, all for requirements whose text already exceeded 500 characters on `main`; no added or modified requirement crosses the limit. |
| `openspec validate --specs --strict` after the archive | No errors. 36 warnings in 15 of 18 specs, all for requirement text that already exceeded 500 characters on `main`, where 15 of 16 specs had 37. `macos-launcher` "Protected managed installation in the guest" now falls under the limit, and the new `storage-classes` and `guest-cache-management` specs pass. |
| CI-equivalent packaging dry-run at adoption commit `55dde1a59798b408d5eb6fd0b536b05784d28653` | Passed (`--source-repository yarilc/hull-cobalt`, `--source-revision 55dde1a59798b408d5eb6fd0b536b05784d28653`, `sha256sum -c SHA256SUMS` OK). `Verified hull-cobalt-v1.1.0.tar.gz and hull-cobalt-v1.1.0.zip (91 files): identical trees, manifest complete, --hull-version and --hull-help passed`. The temporary archives were removed. |

**Tag correction.** `hull-ref-18` moved before push from `6f3611f` to `93259e4`, whose shared `tests/test_alignment.py` replaces each whole guest directory declaration in `LauncherConsistency.test_agent_part_mismatch_is_detected`; the old case failed in wrappers that declare `native.cache_dirs` (see the reference record). This wrapper took the corrected file, and its manifest and the citations above moved to the new commit. The unit triad then passed again (63 tests, 1 skipped), and `legacy-names.py` and `git diff --check` passed. Haiku sub-agents ran the triad of the four adopted wrappers at the same time, each checked against its log.

Follow-up after closure:

- On WSL or the native Linux host, from `hull-core`: `bash tools/adoption-run.sh ../hull-cobalt hull-ref-17 hull-ref-18` (pending). It covers the runner modes that need the wrapper's image.
- On a real host (pending): open a shared-state and an isolated-state Antigravity session, confirming that `agy` runs from the executable guest-scratch `/hull-home`, and confirm `/hull-cache`, `/hull-scratch`, the guest-scratch `/hull-home` and `--hull-cache list`.

## Adoption of `hull-ref-17`: 2026-12-14

**Adopted.** `hull-core` tag `hull-ref-17`, commit `6d60f4a00e3019c4aaf42402f7404573306268f3`, from `hull-ref-16`. The copied files are `setup/setup.py` and `tests/test_setup.py`. The `tests/test_reference_copy.py` manifest moved to the tag, and `README.md`, `docs/mirrors.md`, and `docs/toolchains.md` were re-rendered from `hull-core`'s templates.

**Evidence.** The [reference validation](https://github.com/yarilc/hull-core/blob/6d60f4a00e3019c4aaf42402f7404573306268f3/docs/validation.md#release-hull-ref-17-2026-12-14) holds the shared fixture unit results, Python 3.9 compilation, and real-Podman 6.2.0 verification. The adoption checklist used map SHA-256 `0ef556f5255e45fa60e794d8efad6eff0e90dae73c8b413eccfaff527ed5096e`.

**Guide edits** in `docs/setup.md`:

- Replaced the `"Wrappers share images."` section through the untag warning with the reference's `"Each wrapper owns its setup image IDs."` section (`isolate-wrapper-setup-images`).
- Added the consolidated shared-store upgrade reset checklist under `## Managed installation and launch` with `hull-cobalt` commands (`document-upgrade-shared-store-reset`).

The plan's `migration:` line for `docs/setup.md` is gone (`migration_notes()` returns `[]`).

**Specs.** The archived change `2026-12-14-adopt-hull-ref-17` synced `openspec/specs/container-setup/spec.md` with the updated `Manual tag removal keeps in-use images` requirement and the added `Per-wrapper setup image identity` and `Upgrade documentation covers shared-store reset` requirements.

**Session.** Linux `aarch64`, Python 3.11.2, private `0700` workspace-mounted `HULL_TEST_TMPDIR`. Parallel Gemini Hydrogen (`flash`) sub-agents ran the unit triad; static checks, tagged render check, serial runner probes, and the CI-equivalent packaging dry-run ran in the main session.

| Check | Result |
| --- | --- |
| `HULL_TEST_TMPDIR=<private directory> python3 -m unittest tests.test_reference_copy tests.test_alignment tests.test_agent_profile` | Passed: 61 tests, 1 skipped (`test_protected_path_and_writable_overlap`, needs `HULL_TEST_STATE_ROOT`). The sibling check at `hull-ref-17` passed. |
| `python3 -I ../hull-core/tools/legacy-names.py .` | Passed. |
| `bash tests/run-runtime.sh --setup-runtime` | Unavailable (exit `1`) because `localhost/hull-cobalt:latest` is not built in this session (`Build the image first`). |
| `bash tests/run-runtime.sh --wrapper` | Unavailable (exit `1`) because `localhost/hull-cobalt:latest` is not built in this session (`Build the image first`). |
| Reference renderer, `--check --target ../hull-cobalt --tag hull-ref-17` | Passed. |
| `git diff --check` | Passed. |
| Strict spec validation of `container-setup` | Valid with no errors; keeps only the 5 pre-existing long-requirement warnings already on `main`. |
| `openspec validate --specs` | Passed, 16 items. |
| CI-equivalent packaging dry-run at adoption commit `00638c1bb5f71f8c8318106ef6bc0a732143424e` | Passed (`--source-repository yarilc/hull-cobalt`, `--source-revision 00638c1bb5f71f8c8318106ef6bc0a732143424e`, `sha256sum -c SHA256SUMS` OK). `Verified hull-cobalt-v1.1.0.tar.gz and hull-cobalt-v1.1.0.zip (89 files): identical trees, manifest complete, --hull-version and --hull-help passed`. |

Follow-up after closure:

- On WSL or the native Linux host, from `hull-core`: `bash tools/adoption-run.sh ../hull-cobalt hull-ref-16 hull-ref-17` (pending).
- After rerunning `--hull-advanced-setup` on a real host alongside another adopted wrapper (pending): confirm distinct `io.hull.product=hull-cobalt` image IDs and matching wrapper tags in `podman ps`.

## Adoption of `hull-ref-16`: 2026-12-14

**Adopted.** `hull-core` tag `hull-ref-16`, commit `86ad198e8a977bd05f23b7e760fb37a5a2cbcad1`, from `hull-ref-15`. The copied files are `.github/scripts/package_release.py`, `.github/workflows/ci.yml`, `.github/workflows/release.yml`, `setup/setup.py`, `tests/test_release_packaging.py`, `tests/test_setup.py`. The `tests/test_reference_copy.py` manifest moved to the tag.

**Evidence.** The [reference validation](https://github.com/yarilc/hull-core/blob/86ad198e8a977bd05f23b7e760fb37a5a2cbcad1/docs/validation.md#release-hull-ref-16-2026-12-14) holds the results of the shared tests that use the fixture profiles. The adoption checklist used map SHA-256 `0ef556f5255e45fa60e794d8efad6eff0e90dae73c8b413eccfaff527ed5096e`.

**Guide edits** in `docs/setup.md`:

- The "Tags of earlier runs" paragraph and its code block are replaced with the reference text, from "Wrappers share images." through the untag warning.
- The abandoned-candidate sentence now lists the runtime, engine, proxy and toolchain tags, including those added to reused images.
- "proxy references are immutable IDs" now reads "proxy, engine and toolchain references are immutable IDs", as in the reference, so that it agrees with the copied text.

The plan's `migration:` line for `docs/setup.md` is gone.

**Specs.** The archived change `2026-12-14-adopt-hull-ref-16` synced into the main specs the two `container-setup` requirements of `protect-shared-setup-images` and the `shared-launcher` analyzer-pin requirement of `align-toolchain-docs-and-pssa-pin`.

**Session.** Linux `aarch64`, Python 3.11.2, workspace-mounted test storage. Two Haiku sub-agents ran prepared scripts, and each report was checked against its log:

- one ran the unit triad, `legacy-names.py`, the render check and `git diff --check`;
- the other ran the runner modes and the PowerShell check serially, on the shared session engine.

| Check | Result |
| --- | --- |
| `HULL_TEST_TMPDIR=<private directory> python3 -m unittest tests.test_reference_copy tests.test_alignment tests.test_agent_profile` | Passed: 61 tests, one skipped. The skipped test is `test_protected_path_and_writable_overlap`, which needs `HULL_TEST_STATE_ROOT`. The sibling check at `hull-ref-16` passed. |
| `python3 -I ../hull-core/tools/legacy-names.py .` | Passed. |
| `bash tests/run-runtime.sh --setup-runtime` | Unavailable (exit `1`) because the preflight requires the missing `localhost/hull-cobalt:latest` image. |
| `bash tests/run-runtime.sh --wrapper` | Unavailable (exit `1`) because the preflight requires the missing `localhost/hull-cobalt:latest` image. |
| Reference renderer, `--check --target ../hull-cobalt --tag hull-ref-16` | Passed. |
| `git diff --check` | Passed. |
| `bash ../hull-core/tools/powershell.sh .` | Passed. PSScriptAnalyzer 1.25.0, from the registered `powershell` toolchain image, reported nothing, and the 78 shim cases passed. |
| Strict spec validation of `container-setup` and `shared-launcher` | Valid, with no errors. `container-setup` keeps the 5 long-requirement warnings that were already on `main`; `shared-launcher` has the 1 long-requirement warning that was already on `main`. |
| `openspec validate --specs` | Passed, 16 items. |
| CI-equivalent packaging dry-run at the adoption commit `970d8836cd089daeaa583d13bc755d8c22247b9b` | Passed. Both archives were built with `--source-repository yarilc/hull-cobalt` and `--source-revision` set to the adoption commit, and `sha256sum -c SHA256SUMS` passed. `--verify-archives` found 89 files in identical trees with a complete manifest, and `--hull-version` and `--hull-help` passed. |

Follow-up after closure:

- On WSL or the native Linux host, from hull-core: `bash tools/adoption-run.sh ../hull-cobalt hull-ref-15 hull-ref-16` (pending).
- After setup runs again from this checkout (pending):
  - check that the recorded proxy and toolchain images carry the new release's `setup-<release>` tag;
  - check that the guide's listing prints no tag that a `setup.json` names or records.

## Node.js 22.24.0 runtime base (2026-12-10)

The root `Containerfile` pins the multi-platform index `sha256:bb1bfa8eeb0ecbb463fc52f1b689d147b73f53cc57ab6cf0d22eb27504e27070`. The Docker Registry configs for `linux/amd64` and `linux/arm64` both report Node.js 22.24.0.

The credential-free `python3 -B -m unittest tests.test_image_pins tests.test_alignment tests.test_reference_copy` run passed **45 tests**. The shared base digest was the only change in the root recipe.

The synthetic stale-image case `test_image_freshness_and_build_arguments` passed with a private executable fixture directory on the workspace mount. It verifies stale-image rejection and the maintenance build arguments.

The Linux arm64 session exposes its rootless Podman service over TCP. `HULL_COBALT_NETWORK=unrestricted HULL_COBALT_MAINTENANCE=1 ./hull-cobalt.sh --hull-build` exited before the pull because the launcher requires local Podman or a same-host Unix socket. The local engine probe also lacked subordinate UID/GID mappings and writable CNI configuration. On a supported host, repeat the maintenance rebuild and verify `node --version` reports `v22.24.0`, then run `bash tests/run-runtime.sh` (including image smoke) and `bash tests/run-runtime.sh --qualification` for the supported restricted modes.

## Adoption of `hull-ref-15` (2026-12-10)

Adopted `hull-core` commit `c16ab0d4b013739314ed63e83b72dedc8f7f7211` from `hull-ref-14`.
The copied files are `.github/scripts/package_release.py`, `setup/netlog.py`,
`tests/test_netlog.py` and `tests/test_release_packaging.py`. The manifest checks
all shared files against the reference. The
[reference validation](https://github.com/yarilc/hull-core/blob/c16ab0d4b013739314ed63e83b72dedc8f7f7211/docs/validation.md#release-hull-ref-15-2026-12-10)
holds the results for shared tests and both fixes. The adoption checklist used
map SHA-256 `1eb6b04bd0d60a1f72a7dbbddc6e905662c040f3b5a92f2ec66002c7365dbbd4`.

The working session used Python 3.11.2 and executable workspace-mounted test
storage. The runtime modes ran serially through the session's Podman setup.
The setup guide now links to the authentication heading in `docs/antigravity.md`.

| Check | Result |
| --- | --- |
| `python3 -m unittest tests.test_reference_copy tests.test_alignment tests.test_agent_profile` | Passed, 61 cases with one skip. |
| `python3 -I ../hull-core/tools/legacy-names.py .` | Passed. |
| Reference renderer with `--check --target ../hull-cobalt --tag hull-ref-15` | Passed. |
| `bash tests/run-runtime.sh --setup-runtime` | Unavailable (exit `1`) because the preflight requires the missing `localhost/hull-cobalt:latest` image. |
| `bash tests/run-runtime.sh --qualification` | Unavailable (exit `1`) because the preflight requires the missing `localhost/hull-cobalt:latest` image. |
| `bash tests/run-runtime.sh --wrapper` | Unavailable (exit `1`) because the preflight requires the missing `localhost/hull-cobalt:latest` image. |
| `bash tests/run-runtime.sh --network` | Unavailable (exit `1`) because the preflight requires the missing `localhost/hull-cobalt:latest` image. |

Follow-up after closure:

- Run `bash tools/adoption-run.sh ../hull-cobalt hull-ref-14 hull-ref-15` from the reference checkout on native Linux or WSL with the prepared images and supported rootless Podman service.

## Adoption of `hull-ref-14`: 2026-12-10

Copied from `hull-core` tag `hull-ref-14` (commit `c088844`): `.github/workflows/ci.yml`.
The `tests/test_reference_copy.py` manifest moved to the tag (`checklist map: tools/test-areas.json sha256 1eb6b04bd0d60a1f72a7dbbddc6e905662c040f3b5a92f2ec66002c7365dbbd4`).

| Check | Result |
| --- | --- |
| `HULL_TEST_TMPDIR=<private directory> python3 -m unittest tests.test_reference_copy tests.test_alignment tests.test_agent_profile` | Passed: 61 tests (60 passed, 1 skipped, 0 failed). The reference-copy suite passed 5/5, including `test_sibling_checkout_at_the_reference_tag_matches`, which reads the tagged tree from `hull-core`. |
| `python3 -I ../hull-core/tools/legacy-names.py .` | Passed (0 findings). |

Follow-up after closure:

- on WSL or the native Linux host, from `hull-core`: `bash tools/adoption-run.sh ../hull-cobalt hull-ref-13 hull-ref-14`: pending

## Adoption of `hull-ref-12`: 2026-12-08

Copied from `hull-core` tag `hull-ref-12` (commit `48fa126`): `network/qualify.py`, `tests/test_guard.py`, `tests/test_launcher.py`, `tests/test_qualification.py`, `tests/test_session.py`, `tests/test_setup.py`.
The `tests/test_reference_copy.py` manifest moved to the tag (`checklist map: tools/test-areas.json sha256 98170a496ecc4c568f3e1e2a5c36f96191a4026201c12871f3e9c4d0c5cad569`).

| Check | Result |
| --- | --- |
| `python3 -B -m unittest tests.test_reference_copy tests.test_alignment tests.test_agent_profile` | Passed: 52 tests (51 passed, 1 skipped, 0 failed). |
| `python3 -I ../hull-core/tools/legacy-names.py .` | Passed (0 findings). |
| `git diff --check` | Passed. |
| Targeted Podman unit tests (`localhost/al2023-systemd:1.0.0`, deep `HULL_TEST_TMPDIR`: `test_qualification`, `test_session`, `test_launcher`, `test_setup`) | Passed (9/9). |
| `bash tests/run-runtime.sh` (`--setup-runtime`, `--qualification`, `--wrapper`) | Unavailable in the session: `localhost/hull-cobalt:latest` and `localhost/hull-cobalt-guard-toolchain:development` are absent in the sandbox engine. |

Follow-up after closure:

- on WSL or the native Linux host, from `hull-core`: `bash tools/adoption-run.sh ../hull-cobalt hull-ref-11 hull-ref-12`: pending

## Adoption of `hull-ref-5`: 2026-12-07

Copied from `hull-core` tag `hull-ref-5` (commit `30dc1a2`): `launcher/core.sh`, `launcher/engine/containers.conf`, `network/mirror.py`, `network/platform_check.py`, `network/proxy.py`, `network/qualify.py`, `tests/test_dependency_mirror.py`, `tests/test_platform.py`.

| Check | Result |
| --- | --- |
| `python3 -B -m unittest tests.test_reference_copy tests.test_alignment tests.test_agent_profile` | Passed: 52 tests (51 passed, 1 skipped, 0 failed). |
| `python3 -I ../hull-core/tools/legacy-names.py .` | Passed (0 findings). |
| `git diff --check` | Passed. |
| `bash tests/run-runtime.sh` (`--setup-runtime`, `--qualification`, `--wrapper`, default, `--network`) | Unavailable in the session: `localhost/hull-cobalt:latest` and `localhost/hull-cobalt-guard-toolchain:development` are absent in the sandbox engine. |

Follow-up after closure:

- on WSL or the native Linux host, from `hull-core`: `bash tools/adoption-run.sh ../hull-cobalt hull-ref-4 hull-ref-5`: pending
- verify setup and launch on Apple Silicon with rootless `libkrun` using the `docs/macos.md` checklist: pending
- on a Windows host, from `hull-core`: `.\tools\windows-validate.ps1 -Checkout <the Windows checkout>`, on Windows PowerShell 5.1: pending

## Adoption of `hull-ref-4`: 2026-12-07

Copied from `hull-core` tag `hull-ref-4` (commit `cffd940`): `launcher/macos/entry.py`, `launcher/windows/core.ps1`, `network/agent_profile.py`, `tests/test_agent_profile.py`, `tests/test_macos_launcher.py`.
Wrapper-specific Wave 2 alignment: Wired `NODE_EXTRA_CA_CERTS` from `build-ca` + `--ignore-scripts` for `@fission-ai/openspec`, added `--proto-redir '=https'` on `curl`, recreated `/hull-home` empty after `agy --version`, and added `chmod 644` for `/opt/hull-egress/revisions.py`.

| Check | Result |
| --- | --- |
| `python3 -B -m unittest tests.test_reference_copy tests.test_alignment tests.test_agent_profile` | Passed: 52 tests (51 passed, 1 skipped, 0 failed). |
| `python3 -I ../hull-core/tools/legacy-names.py .` | Passed (0 findings). |
| `git diff --check` | Passed. |
| `bash tests/run-runtime.sh` (`--setup-runtime`, `--qualification`, `--wrapper`, default, `--network`) | Unavailable in the session: `localhost/hull-cobalt:latest` and `localhost/hull-cobalt-guard-toolchain:development` are absent in the sandbox engine. |

Follow-up after closure:

- on WSL or the native Linux host, from `hull-core`: `bash tools/adoption-run.sh ../hull-cobalt hull-ref-3 hull-ref-4`: pending
- verify setup and launch on Apple Silicon with rootless `libkrun` using the `docs/macos.md` checklist: pending
- on a Windows host, from `hull-core`: `.\tools\windows-validate.ps1 -Checkout <the Windows checkout>`, on Windows PowerShell 5.1: pending

## Adoption of `hull-ref-3`: 2026-12-07

Copied from `hull-core` tag `hull-ref-3` (commit `d86e0c6`): `launcher/core.sh`, `launcher/macos/entry.py`, `launcher/macos/guest.py`, `launcher/windows/core.ps1`, `network/agent_profile.py`, `network/guard.c`, `network/policy.py`, `network/relay.py`, `setup/common.py`, `setup/setup.py`, `setup/toolchains.py`, `tests/test_agent_profile.py`, `tests/test_alignment.py`, `tests/test_launcher.py`, `tests/test_macos_launcher.py`, `tests/test_network_policy.py`, `tests/test_setup.py`, `tests/test_toolchains.py`, `tests/windows/shim_tests.ps1`.
The `tests/test_reference_copy.py` manifest moved to the tag (checklist map `tools/test-areas.json` SHA-256 `85139f0882425b96bd06d0f75f257ac9a3650d982489aaa0488e06d7f8a61857`).

| Check | Result |
| --- | --- |
| `python3 -B -m unittest tests.test_reference_copy tests.test_alignment tests.test_agent_profile` | Passed: 51 tests (50 passed, 1 skipped, 0 failed). |
| `python3 -I ../hull-core/tools/legacy-names.py .` | Passed (0 findings after renaming `ANTIGRAVITY_RUNTIME_TESTS`/`ANTIGRAVITY_TEST_STATE_ROOT` to `HULL_*`). |
| `git diff --check` | Passed. |
| `bash tests/run-runtime.sh` (`--setup-runtime`, `--qualification`, `--wrapper`, default, `--network`) | Unavailable in the session: `localhost/hull-cobalt:latest` and `localhost/hull-cobalt-guard-toolchain:development` are absent in the sandbox engine. |

Follow-up after closure:

- on WSL or the native Linux host, from `hull-core`: `bash tools/adoption-run.sh ../hull-cobalt hull-ref-2 hull-ref-3`: pending
- verify setup and launch on Apple Silicon with rootless `libkrun` using the `docs/macos.md` checklist: pending
- on a Windows host, from `hull-core`: `.\tools\windows-validate.ps1 -Checkout <the Windows checkout>`, on Windows PowerShell 5.1: pending

## Provider setup guidance (hull-ref-2)

The wrapper adopts reference commit `ec1c785eb454e9fe041475868368a9ccf3d6ccc6`. The reference copy, alignment and agent profile modules ran 50 tests with one skip and zero failures. The generated documentation, legacy-name scan and diff checks passed. The Rocky Linux PTY setup run against the updated shared inputs recorded 14 passed and one mirror refresh case stopped at the synthetic engine platform check on aarch64.

The adoption checklist selected setup runtime, qualification, wrapper, default runtime and network. All five stopped before discovery because the required runtime image was unavailable. Runtime verification on a prepared host remains pending.

## OpenSpec 2.3.0 image pin (2026-12-06)

Change: `openspec/changes/pin-openspec-2-3-0/`. Selects the newest stable npm
release of `@fission-ai/openspec` at least 72 hours old at the 2026-12-06 check
(verified at `2026-12-06T03:27:16Z` and rechecked at `2026-12-06T09:10:15Z`;
72-hour cutoff `2026-12-03T09:10Z`):

- `@fission-ai/openspec@2.3.0`: published `2026-12-02T23:50:10.174Z` (~81.3 h
  old at `09:10Z`).
- **`agy` remains pinned at `1.5.3`:** both official auto-updater manifests
  (`https://antigravity-cli-auto-updater-974169037036.us-central1.run.app/manifests/linux_amd64.json`
  and `linux_arm64.json`) expose only the live release **`1.5.25`**
  (`1.5.25-4542227695927296`), whose tarball `Last-Modified` header is
  `Sat, 05 Dec 2026 02:05:37 GMT` (~31.1 h old at `09:10Z`, below the 72-hour
  window). `1.5.23`–`1.5.25` also have community-reported
  `VALIDATION_REQUIRED` / `SUBSCRIPTION_REQUIRED` authentication loops. Both
  pinned `1.5.3-6604829099950080` tarballs (`linux-x64` and `linux-arm`) remain
  available on GCS (`Last-Modified: Sat, 07 Nov 2026`). `agent/policies/default.json`
  (`tested.cli` = `1.5.3`, revision `antigravity-2026-11-11-v2`) and
  `openspec/specs/network-egress/spec.md` are unchanged (`skip_specs: true`).

The base image digest is unchanged:
`docker.io/library/node:22-bookworm-slim@sha256:4b150b48b4116e2a22f2c39cc27025fbf4f153e2078fd3b14d159fdb5c7279da`
(Node.js `v22.23.4`, satisfying OpenSpec's `>= 22.20.0` requirement, and Python
`3.11.2`). No shared launcher file, `agent/launcher.sh`,
`container-entrypoint.sh`, policy file, or rendered doc changed.

| Image | Image ID | Reported `agy` | Reported OpenSpec |
| --- | --- | --- | --- |
| Baseline (`localhost/hull-cobalt:latest` in fresh session engine) | Absent (no local `:latest` to tag `:previous`; host images untouched) | — (pinned `1.5.3`) | — (pinned `2.0.0`) |
| Updated (`linux/arm64`) | `93cc2c6b1e2f68935deeaf3c01af6e89ac26c6354e59e69dba5c9d7501f68bcd` | `1.5.3` | `2.3.0` |

Environment: Apple Silicon `hull` Podman Machine (Fedora 45, `aarch64`),
unrestricted session calling rootless Podman `6.2.0` (`netavark`, `cgroupfs`
inside the session engine). Because caller UID is `501` while
`/run/user/1000/podman/podman.sock` inside the engine is owned by UID `1000`,
`./hull-cobalt.sh --hull-build` (`HULL_COBALT_NETWORK=unrestricted
HULL_COBALT_MAINTENANCE=1`) and real-engine suites ran with `--userns=keep-id
--user 1000:1000`, disposable native Podman volumes, and a private `0700` tmpfs.
The wrapper build verified `/tmp/agy/agy.tar.gz: OK` (`sha512sum --check --strict`,
`BuildID[md5/uuid]=eb2a8e76b33a169194bf1e92f13dbf4b`) and recorded
`build-inputs-hash`
`683718ce4df8b604c1d4a5ec03f4334c1fe70dafdee0507c115b59652213a9e2`. Both Debian
`URIs:` use `https://`, and neither `/tmp/apt-bootstrap-ca.pem` nor `/tmp/agy`
remains. Support images reused cached layers:
`localhost/hull-cobalt-guard-toolchain:development` (`17def7afeae7...`) and
`localhost/hull-cobalt-egress:local` (`c6cadce3fdd5...`).

### Offline OpenSpec 2.3.0 round trip

Inside `localhost/hull-cobalt:latest` (`--network=none --read-only --cap-drop=all
--security-opt=no-new-privileges`), `agy --version` and
`/usr/local/bin/hull-cobalt-entrypoint --version` both reported `1.5.3`,
`openspec --version` reported `2.3.0`, and `openspec init --scope project --tools
none`, `openspec new change roundtrip-check` (with `skip_specs: true`),
`openspec validate --all --strict --json`, and `openspec list --json` all passed
offline without creating `/hull-home/.agents`.

### Upstream behavior note

- **OpenSpec `2.1+` default global scope:** `openspec init` defaults to
  `~/.agents/skills/`, which sits on the ephemeral `/hull-home` tmpfs in
  shared-state mode (only `.gemini` persists). Inside `hull-cobalt` sessions,
  pass `--scope project` to `openspec init` and decline global migration during
  `openspec update`. OpenSpec `2.1.1+` bundles skills inside the npm package for
  offline installation; `2.2.0` adds the `/openspec` router; `2.3.0` adds opt-in
  Lifecycle Actions.

### Checks

| Check | Result |
| --- | --- |
| Baseline `tests.test_image_pins` (unchanged tree) | 10 passed in 0.082 s. |
| Updated `tests.test_image_pins` | 10 passed in 0.082 s (all mutation tests rejected, including `policy_divergence` against unchanged `1.5.3`). |
| Post-change host unit shard (15 modules, private `0700` scratch) | 216 ran: 207 passed, 17 failure entries across 9 methods (the 15 baseline `RestrictedTests` + `test_mirror_questionnaire_requires_acknowledgement_and_skips_authentication` + `test_trusted_paths_and_immutable_snapshot`, all preexisting `amd64`-fixture-on-`arm64` findings matching `hull-ref-1`). |
| Real-engine `test_network_runtime.py` (`uid 1000:1000`) | **8 passed, 0 failed** in 304.8 s (including `agy --version` == `1.5.3` under the production guard in both state modes, `test_actual_agy_tool_with_synthetic_gemini_api`, and `test_agy_tui_starts_and_quits_under_the_guard`). |
| Real-engine `test_qualification.py` (`uid 1000:1000`) | **54 passed, 0 failed** in 88.0 s. |
| Real-engine `test_runtime.py` (`ANTIGRAVITY_RUNTIME_TESTS=1`, `ANTIGRAVITY_TEST_STATE_ROOT`, `uid 1000:1000`) | 21 ran: **20 passed** (including `test_account_session_has_no_bus_and_uses_file_tokens` and `test_image_smoke`), 1 skipped (`SessionEngineTests`: no nested `hull-cobalt-engine:latest`), 1 failed (`test_tools_without_capabilities`: `bwrap: Can't mount proc on /newroot/proc: Operation not permitted` inside the nested session engine). |
| Real-engine `test_setup_runtime.py` (`uid 1000:1000`) | 5 ran: 2 passed (`test_shared_state_choice_launches_with_host_gemini`, `test_unrestricted_fresh_setup_and_shell`), 3 failed (`provider` cases stopped at expected nested-engine limitation: `the qualification container engine did not answer as a rootless engine`). |
| Real-engine `test_guard.py` (`HULL_GUARD_TESTS=1`, `uid 1000:1000`) | 26 ran: 23 passed, 1 skipped (`--guard-idle`), 2 preexisting environment/arch failures (`AF_VSOCK` `EPERM` in unguarded control; x86_64 syscall 41 returning `EFAULT` on `aarch64`). |
| `legacy-names.py`, `bash -n`, `git diff --check`, `openspec validate pin-openspec-2-3-0 --strict` | Passed (exit 0). |
| `bash ../hull-core/tools/shellcheck.sh .` | 1 preexisting warning in untouched `launcher/core.sh:1381` (`SC2154`); 0 new findings. |

### Operator smoke test (2026-12-06)

The operator refreshed `hull-cobalt` on the Apple Silicon host and resumed this
session on the rebuilt image in restricted `provider` mode
(`HTTP_PROXY`/`HTTPS_PROXY=http://127.0.0.1:18080`,
`CONTAINER_HOST=tcp://127.0.0.1:2375`). In-session verification confirmed
`agy --version` = `1.5.3`, `openspec --version` = `2.3.0`, and `node --version`
= `v22.23.4`.

### Follow-up

- Run `hull-cobalt --hull-setup` (or `--hull-qualify`) on any remaining hosts after pulling `main`.
- On native Linux/WSL `x86_64`, rerun `--setup-runtime`, `--guard`, and `test_tools_without_capabilities` outside a nested session engine.
- Track updating `agy` beyond `1.5.3` in a dedicated change once an official manifest clears the 72-hour rule and passes an operator authenticated check (requires a `network-egress` spec delta).

## Adoption of `hull-ref-1` (2026-12-05)

Adopted `sandbox-ref-58` through `hull-ref-1`, commit `e4a84058fdcea5df4059d3fb49b1bbb5c6efb9dd`, and renamed the wrapper to `hull-cobalt` (workspace change `rename-to-hull`). The propagation tool updated the changed shared files and moved the manifest to `hull-ref-1` with the `hull-core` sibling. The in-image entrypoint is now `/usr/local/bin/hull-cobalt-entrypoint`. The README and six guides match the tag's rendered output with the new profile, which declares the Google Antigravity harness.

The checks ran in a Claude Code session on Linux aarch64 with independent Haiku subagents and private workspace scratch storage. Every report was checked against its log. The Rocky Linux 9 container and the runner attempts shared the session's Podman engine; the runner attempts stopped at their image preflight. The adoption checklist used map SHA-256 `85139f0882425b96bd06d0f75f257ac9a3650d982489aaa0488e06d7f8a61857`.

| Check | Result |
| --- | --- |
| `python3 -m unittest tests.test_reference_copy tests.test_alignment tests.test_agent_profile tests.test_wrapper tests.test_setup_wrapper tests.test_image_pins` on the host (npm absent from `PATH`) | 88 tests: 15 failures and 1 error. The 15 `RestrictedTests` cases stop at `status=ineligible` because the session has no same-host Unix launch service. The mirror questionnaire case gets `EPERM` for an `AF_UNIX` socket. |
| Same modules on `main` (`7c0174b`, exported, `SANDBOX_` test variables) | 85 tests, the same 15 failures and 1 error, and 2 skips (no siblings beside the export). The adoption adds no failure. |
| `tests.test_wrapper` and `tests.test_setup_wrapper` on Rocky Linux 9.8 (offline, named non-root user, private `/work`) | 28 tests: the same 15 platform failures. The mirror questionnaire case fails because this wrapper's fake engine reports `amd64` on the aarch64 host (the fixture predates the native-architecture fix that `hull-quartz` carries); on the host the case stops earlier at the socket. Every other setup case passed. |
| `python3 -I ../hull-core/tools/legacy-names.py .` | Before archiving, it reported only main specs, which this change's deltas rename. After the sync it passed (exit 0). |
| `python3 -I ../hull-core/tools/render_docs.py --target . --tag hull-ref-1 --check`, `bash -n`, `git diff --check`, `openspec validate adopt-hull-ref-1 --strict`, `openspec validate --specs` | Passed. |
| `bash tests/run-runtime.sh` modes `--setup-runtime`, `--qualification`, `--wrapper`, default and `--network` | Unavailable (1): each stopped at its preflight (`Build the image first`) because `localhost/hull-cobalt:latest` is absent. The Rocky Linux container shared the engine with the slate and quartz checks. |

### Follow-up after closure

- On WSL or the native Linux host, from `hull-core`: `bash tools/adoption-run.sh ../hull-cobalt sandbox-ref-58 hull-ref-1`: pending.
- On Apple Silicon, a first `--hull-setup` and a session: passed on 2026-12-06 (see the live session below). The rest of the host-side checklist of `docs/macos.md` is pending: refusal while `podman-machine-default` runs, machine auto-stop after the last session, abrupt-kill recovery, the sizing replacement prompt, host CA trust, and `offline` and `mirror` qualification.
- The `gemini-api` profile with a real key: untested, because no key is available; since 2026-12-23 no follow-up tracks it. See "Real-account checks (2026-12-23)" above.
- On Windows PowerShell 5.1, `tools/windows-validate.ps1` from `hull-core` and a first `--hull-install`: pending.

### Live session after closure (2026-12-06T00:46Z, live verification report written by the Antigravity session itself)

The session ran on the dedicated `hull` Podman Machine (Fedora 45, kernel `7.2.11-300.fc45.aarch64`, rootless `libkrun`) on Apple Silicon, created by the first `--hull-setup` after the rename. Up to three wrapper sessions shared it at once.

| Check | Result |
| --- | --- |
| Verdict | PASS for session bring-up, naming and namespace compliance, isolation, provider egress (`google-account`) and the private session engine (`rocky9-systemd`). |
| Machine and container | `hull` machine with 4 CPUs, about 7.7 GiB and 100 GiB of disk. Session `sandboxes-2` (`fdb8931b258a`) on Debian 12 arm64, `uid=501`, SELinux `container_t`. |
| Names and paths | `HOME=/hull-home`, `/hull-home/.gemini` (virtiofs, 0700), `HULL_COBALT_CONFIG_DIR`, the `HULL_COBALT_YOLO` bypass (`agy --dangerously-skip-permissions`), `/usr/local/bin/hull-cobalt-entrypoint` (byte-identical to `container-entrypoint.sh`), `/opt/hull-egress`, `/run/hull-egress`, `/tmp/hull-runtime` and `/var/lib/hull-engine`. None of the pre-rename paths exists. |
| Egress | The readiness line matched the policy revision, guard digest, `mux=2`, `tls-clienthello-sni-v2` and `native-aarch64-v1`. Provider traffic went through `127.0.0.1:18080`. The network namespace had only `lo`. |
| Isolation and budgets | All capability sets 0, `NoNewPrivs` 1, two seccomp filters, Landlock ABI 10. `AF_UNIX` and `AF_NETLINK` sockets were refused. Only `/hull-home`, `/tmp`, the state mount and the workspace were writable. The cgroup budgets were 1024 processes, 6 GiB and 4 CPUs. |
| Private engine and toolchain | Podman 6.2.0 on `127.0.0.1:2375` with `rocky9-systemd` 1.0.0 read-only. The offline smoke reached Rocky Linux 9.8 with systemd 252 and left no container behind. |
| macOS share markers | Three concurrent `.hull-macos-share-<token>` markers. One was removed cleanly when its session exited while the machine stayed up for the other two. |
| Static checks | `legacy-names.py` passed in all 14 repositories, the rendered docs of the five wrappers matched, and the six parity rows were byte-identical. |

## Adoption of `sandbox-ref-58` (2026-12-05)

Adopted `sandbox-container` tag `sandbox-ref-58` at
`f5385e6298e5230e365391285e6444a7a6636132` from `sandbox-ref-57`.
The manifest now pins eight updated shared files in the launcher, setup,
budget verification and fixture tests. The adoption regenerated the README and four guides
and updated Antigravity's setup documentation and wrapper-owned tests.
The shared fixture results are in the [reference release record](../../sandbox-container/docs/validation.md#release-sandbox-ref-58-2026-12-05).

The propagation checklist used map SHA-256
`f124dcd8048337ee3be59f9bd09a2c22206f56bb2c7fb809929868ab1091155b`.
Host checks used Linux aarch64, Python 3.11.2, Podman client 4.3.1 and separate
private workspace scratch directories. Runner attempts stopped before an
engine started.

| Check | Result |
| --- | --- |
| `python3 -B -m unittest tests.test_reference_copy tests.test_alignment tests.test_agent_profile` | 47 passed with private `SANDBOX_TEST_TMPDIR` and `SANDBOX_TEST_STATE_ROOT`. The Bash and PowerShell entries also matched the tag byte for byte. |
| `python3 -B -m unittest -v tests.test_setup_wrapper` | 14 passed. The mirror questionnaire case hit `PermissionError: [Errno 1] Operation not permitted` while creating an `AF_UNIX` socket. The same test failed at the same operation on `main` (`f1dd452`). |
| `python3 -B -m unittest -v tests.test_wrapper` | 13 tests. The fake engine advertises amd64 on an aarch64 host, which caused 15 failing cases or subcases on both the adoption and `main`. |
| Host `tests.test_wrapper` with the fake architecture matched to the host | 13 tests with 10 failing cases or subcases. The remaining cases succeeded. The failures were identical on `main` and came from `AF_UNIX` socket creation denied by the session. |
| `python3 -IB ../sandbox-container/tools/propagate.py --checklist . sandbox-ref-57 sandbox-ref-58` | Passed. Returned the manifest tests and the five runner modes below. |
| `bash tests/run-runtime.sh --setup-runtime` | Unavailable. Podman exited 125 before discovery. |
| `bash tests/run-runtime.sh --qualification` | Unavailable. Podman exited 125 before discovery. |
| `bash tests/run-runtime.sh --wrapper` | Unavailable in the containerized runner. Podman exited 125 before discovery. See the host wrapper results above. |
| `bash tests/run-runtime.sh` | Unavailable. Podman exited 125 before discovery. The default agent cgroup and explicit 512-task sandbox / 460-task engine fallback cases await a live run. |
| `bash tests/run-runtime.sh --network` | Unavailable. Podman exited 125 before discovery. |
| Static and planning checks | Diff whitespace check, Bash syntax, host Python compilation, parsing with Python 3.9 grammar, tagged render check and strict OpenSpec change validation passed. |

Podman could not start the listed modes because the local client returned `operation not permitted`.

The operator confirmed successful testing of the adopted Antigravity sandbox on 2026-12-05.

Follow-up after closure

- WSL or native Linux. Run `bash tools/adoption-run.sh ../antigravity-container sandbox-ref-57 sandbox-ref-58` from `sandbox-container`. Measure the default engine cgroup and the process rlimit fallback on supported hosts.
- Apple Silicon. Verify both sizing questionnaires, manual replacement guidance and the private engine limits with an image toolchain.
- Windows PowerShell 5.1. Verify both WSL setup modes and run `tools/windows-validate.ps1`.
- The synthetic mirror questionnaire check is pending in an environment that permits Unix sockets.

## Adoption of `sandbox-ref-57` (2026-12-04)

Propagated `sandbox-ref-56 -> sandbox-ref-57` at
`f09d90b3e4d3a397a811429db69a77bbf476b805`. The two shared files,
`network/qualification_records.py` and `tests/test_qualification.py`, match the
reference tag byte for byte. The reference manifest moved to the new tag and
the README was regenerated. The
[reference release record](../../sandbox-container/docs/validation.md#release-sandbox-ref-57-2026-12-04)
covers the three shared CA regression cases and the reference wrapper smoke
test with imported host CAs on the enforcing Apple Silicon Podman Machine.

The adoption checklist came from
`python3 -I ../sandbox-container/tools/propagate.py --checklist . sandbox-ref-56 sandbox-ref-57`.
The checklist map `tools/test-areas.json` has SHA-256
`f124dcd8048337ee3be59f9bd09a2c22206f56bb2c7fb809929868ab1091155b`.
The session used Linux aarch64 `7.2.11-300.fc45.aarch64`, Python 3.11.2,
and Podman 4.3.1.

| Check | Result |
| --- | --- |
| `python3 -B -m unittest -q tests.test_reference_copy tests.test_alignment tests.test_agent_profile tests.test_network_runtime.NetworkRuntimeInstallation` with private workspace scratch storage | 48 passed, including tagged file identity and installed qualification inventory. |
| `python3 -B -m unittest -q tests.test_qualification -k security_probe` | Four probe tests passed, including private staging and cleanup after label or probe failure. |
| `python3 -B -` with a disposable fingerprint harness | Six identity cases and four failure-cleanup cases passed across `google-account` and `gemini-api`. The real fingerprint code used Antigravity's policy with simulated engine replies. It recorded the digest from the read-only CA mount, omitted the mount when trust was disabled, and removed the staged copy after success, label failure, and probe failure. The harness also exercised the read-only mount on engines without SELinux. |
| `bash tests/run-runtime.sh --qualification` | Unavailable. The initial local `podman info` returned exit 125 with `operation not permitted` before the runner could check images or start tests. No session engine endpoint was configured. |
| `tools/render_docs.py --check`, `git diff --check`, and `openspec validate adopt-sandbox-ref-57 --type change --strict` | Passed. |

### Follow-up after closure

- Repeat Antigravity setup with host CA import enabled and verify a cold managed
  launch on the enforcing Apple Silicon Podman Machine that showed
  `PermissionError` on `sandbox-ref-56`.
- Run `bash tools/adoption-run.sh ../antigravity-container sandbox-ref-56 sandbox-ref-57`
  from the reference checkout on WSL or native Linux with the prepared images.

## Adoption of `sandbox-ref-56` (2026-12-04)

The propagation tool updated 24 shared files and added
`launcher/macos/machine.py` and `launcher/windows/machine.ps1`. The reference
manifest pins `f364e6913959053be1238eef54938b0b708aeb15`. Both thin entries
already dispatch to the shared launchers. The generated guides reproduce from
the tag and the Antigravity notes.

The checklist map is `tools/test-areas.json` with SHA-256
`f124dcd8048337ee3be59f9bd09a2c22206f56bb2c7fb809929868ab1091155b`.
Independent host checks used parallel workers and private workspace storage.
The five runtime runner attempts used one rootless Linux aarch64 engine
sequentially (kernel `7.2.11-300.fc45.aarch64`, Podman client 4.3.1,
server 6.2.0). The reference validation record covers the shared fixture suites.

| Check | Result |
| --- | --- |
| `python3 -B -m unittest -v tests.test_reference_copy tests.test_alignment tests.test_agent_profile tests.test_network_runtime.NetworkRuntimeInstallation` with private `SANDBOX_TEST_TMPDIR` and `SANDBOX_TEST_STATE_ROOT` | 48 passed, including protected-ancestor validation and the installed qualification file inventory. |
| `tests.test_setup_wrapper` | 14 passed. Covers the basic provider/account default, saved Gemini preferences, acknowledgement reuse, desktop CA handoff, budgets, and preservation of the active release and portable preferences after candidate smoke failure. One existing mirror case hit `EPERM` at `socket(AF_UNIX)` before binding. The same case failed at the same call on `main` in a disposable checkout. |
| Managed qualification with simulated engine and guard responses | The adopted gate ran real protected-path validation, provider preflight, fingerprinting and report I/O. It created and reused distinct `google-account` and `gemini-api` reports and created separate evidence for offline mode. A simulated Gemini gate failure preserved the Google account report and published no Gemini report. The live acceptance test covers piped input after qualification and refusal before application startup on failure. |
| `bash tests/run-runtime.sh` with `--setup-runtime`, `--qualification`, `--wrapper`, no options, and `--network` | Unavailable. Each exited 1 before test discovery because `localhost/antigravity-cli:latest` was absent. `localhost/antigravity-guard-toolchain:development` was also absent. The pinned Node base was absent from the image cache and the remote digest manifest check failed on DNS resolution for `registry-1.docker.io`. |
| Static checks | Tagged guide comparison, Bash syntax, compilation of both Antigravity setup test modules, strict OpenSpec change validation and `git diff --check` passed. The generated engine shim compiled and rejected only the selected qualification network creation during a standalone synthetic check. |

Follow-up after closure:

- WSL and native Linux adoption runner using `tools/adoption-run.sh` from
  `sandbox-container`, including the live guard, input and report checks.
- Complete the remaining Apple Silicon rootless `libkrun` checks and the
  Windows PowerShell 5.1 and 7 checks. Verify overlapping sessions, host
  configuration persistence and machine shutdown after the last session.
  On Windows also verify setup and first launch, `--container-install`,
  and the reference Windows validation script.
- On both desktop platforms, verify recovery after machine recreation and
  optional toolchain restore.
- Verify real Google account sign-in and a separate Gemini API-key session as
  operator checks.

### Operator smoke on macOS (2026-12-04)

**Passed with standard CA trust.** The operator reran the Antigravity smoke
test with macOS host CA import disabled and reported success.

**Failed with host CA import enabled.** Setup prepared the candidate images, then failed
during credential-free qualification with `PermissionError: [Errno 13]`
while checking `/qualification-ca`. Setup reported an incomplete candidate
and removed its image tags. The host configuration directory remained at
`${HOME}/.config/sandboxes/antigravity-container/config`. The setup did not
reach an Antigravity session.

The shared security probe bind-mounts the selected guest CA bundle directly
as `/qualification-ca:ro`. The build and session paths already stage private
CA copies with a container-readable label on SELinux. The direct probe
mount is consistent with the permission error on the enforcing guest.
The supplied log does not include an SELinux audit record. Repeat the macOS
smoke with host CA trust enabled after the shared probe is corrected.

## Adoption of `sandbox-ref-55` (2026-12-03)

Copied from `sandbox-container` tag `sandbox-ref-55` (commit `2239158`, `22391588aaca1e6d65092c23850324059a534f8a`): `launcher/core.sh`, `launcher/macos/entry.py`, `launcher/macos/guest.py`, `launcher/windows/core.ps1`, `setup/launch.py`, `setup/setup.py`, `tests/test_macos_launcher.py`, `tests/test_setup.py` and `tests/windows/shim_tests.ps1`.
- No shared file was added, removed or left unadopted.
- The `tests/test_reference_copy.py` manifest moved to the tag. The tag references in `AGENTS.md`, `docs/setup.md` and `docs/network-contract.md` moved too, and `README.md`, `docs/macos.md` and `docs/windows.md` were re-rendered.
- `../sandbox-container` has no local `sandbox-ref-54` tag. `tools/propagate.py --apply` therefore ran from a disposable `sandbox-container` clone with that tag recreated at `c712cd3`; the clone was then deleted.
- The Bash and PowerShell entries already matched the tag. The Darwin dispatch named in the propagation follow-up is already present.
- `RuntimeTests` already stages under a native `TMPDIR`, which satisfies `fix-runtime-ca-staging-path`.

The adoption brings basic `--container-setup` and the full questionnaire as `--container-advanced-setup`:
- Basic setup selects provider with `account`, or a saved `gemini`, and saves `ANTIGRAVITY_YOLO=1`. It asks only the budget and CA questions and refreshes without refresh or apply questions.
- Basic setup does not offer the Google sign-in; it names the command that starts `agy` for it.
- Both commands record the provider and mirror acknowledgements in `<installation>/network-acknowledgements.json`.

Antigravity's own changes:
- `tests/test_setup_wrapper.py` routes the full-questionnaire tests to advanced setup and covers both flags. The mirror acknowledgement test now checks decline, the recorded acceptance, a rerun without the notice and the separate provider notice.
- Four new basic tests cover the `provider`/`account`/`google-account`/YOLO plan, acknowledgement reuse after a failed refresh, refusal without a service, a saved `gemini` method, and the pending sign-in action on Linux and Windows.
- `tests/test_setup_runtime.py` drives advanced setup and answers each acknowledgement only while it is unrecorded.
- `docs/setup.md` and `AGENTS.md` describe both commands.

### Working session

- Linux `aarch64` (`7.2.11-300.fc45.aarch64`). Podman client 4.3.1 uses a rootless Podman 6.2.0 engine (`cgroupfs`) at `CONTAINER_HOST=tcp://127.0.0.1:2375`. Host Python is 3.11.2.
- Docgen `localhost/docgen:1.0.0` (Python 3.12.3) ran the suites as uid 501 with `SANDBOX_TEST_TMPDIR` on the workspace mount. Rocky 9 `21dfb2320b56` (Python 3.9.25) compiled the changed Python files.
- Host processes cannot create `AF_UNIX` sockets. Neither the host nor the engine can resolve `registry-1.docker.io`.
- All checks shared that one engine and the workspace mount. The agent ran independent suites as parallel processes itself rather than on subagents.

The `tools/propagate.py --checklist` selection uses `tools/test-areas.json` with SHA-256 `f124dcd8048337ee3be59f9bd09a2c22206f56bb2c7fb809929868ab1091155b`. The reference's `sandbox-ref-55` record supplies the evidence for the fixture-only shared suites.

| Check | Result |
| --- | --- |
| Host unit checklist, `tests.test_reference_copy tests.test_alignment tests.test_agent_profile` | 47 tests, OK with one skip: the profile overlap test needs protected native ancestors. All 21 profile tests, that one included, passed in Docgen on a private tmpfs. |
| `bash tests/run-runtime.sh --setup-runtime`, `--qualification`, `--wrapper`, default and `--network` | Unavailable. Each runner stopped at the missing `localhost/antigravity-cli:latest`. The image could not be built because the engine cannot resolve `registry-1.docker.io` for the pinned Node base. `--wrapper` with `ANTIGRAVITY_CONTAINER_IMAGE=localhost/docgen:1.0.0` stopped at import with `PermissionError` on the runner's native volume, and did the same on `main`. |
| Antigravity setup wrapper suite, `tests.test_setup_wrapper` (Docgen) | 14 tests, 13 passed, including the four new basic tests. The mirror test passed its decline, recorded-acceptance and provider-notice steps; its final plan step stopped at `Unsupported restricted platform` because the shared fake engine reports `amd64` on this `aarch64` host. `main` fails that test with the same message. In a disposable copy with the fake engine reporting the host architecture, all 14 passed. |
| `tests/test_setup_runtime.py` | Python 3.9.25 compile and Docgen import through `discover -s tests` passed (5 tests skipped without the runtime runner). The real-engine run is unavailable with the runner modes above. |
| Adopted `tests.test_setup` (Docgen, alone) | 109 tests, including the six new `sandbox-ref-55` tests, which passed. The same seven failure entries in five tests also fail on `main` (103 tests): platform eligibility with the `amd64` fake engine, `OSError: [Errno 9] Bad file descriptor` and the SELinux label mock. |
| Adopted `tests/test_macos_launcher.py` (Docgen, `discover -s tests`) | 19 tests passed in three runs alone. In a run in parallel with three other Docgen suites on the same mount, one test hit `EACCES` while reading the fixture copy; `main` passed its 17 tests in that run. |
| `tests.test_wrapper` (Docgen, synthetic) | Unchanged by this adoption. 13 tests with 15 failure entries, all `ineligible restricted platform` from the `amd64` fake engine; `main` has the same set. With the fake engine reporting the host architecture, the offline cases passed and the mirror and provider cases stopped at `AF_UNIX path too long` because of the long workspace path. |
| Static checks | Tagged README and guide render check, `git diff --check`, `bash -n` for the entry, agent part, core, runner and `container-entrypoint.sh`, Python 3.9.25 `py_compile` of the nine changed Python files, and `openspec validate adopt-sandbox-ref-55 --strict` passed. |
| `bash ../sandbox-container/tools/shellcheck.sh .` | Unavailable: the pinned `docker.io/koalaman/shellcheck` image could not be pulled (`registry-1.docker.io` name resolution). |
| `bash ../sandbox-container/tools/powershell.sh .` | Unavailable: the PSScriptAnalyzer package endpoint returned HTTP 502. |

Follow-up after closure:

- WSL or native Linux, from the reference checkout: `bash tools/adoption-run.sh ../antigravity-container sandbox-ref-54 sandbox-ref-55`. This includes production qualification, the session engine cases and the setup runtime acceptance with persistent acknowledgements. Pending.
- Apple Silicon `libkrun` Podman Machine: `--container-setup`, `--container-advanced-setup` and session launch with the macOS checklist. Pending.
- Windows PowerShell 5.1 validation, `--container-install` with basic setup, and the first Google sign-in through `antigravity-container.ps1`. Pending.
- Google account sign-in after basic setup, the advanced sign-in offer and the Gemini API key with the adopted release. Pending.
- ShellCheck and PSScriptAnalyzer with the pinned tools. Pending.
- Report to `sandbox-container`: the shared fake engines in `tests/test_setup.py` and `tests/fake_podman.py` always report architecture `amd64`, which blocks restricted setup and wrapper paths on `aarch64` runners. Pending.

## Adoption of `sandbox-ref-54` (2026-12-03)

The shared copy and manifest now point to `c712cd3b3eff0175f8ba767ebc940c52bdeb98f2`. Propagation changed 36 shared files, added the two macOS launcher files and their test, and removed 12 bundled catalog files. The thin Bash entry gained the tagged Darwin dispatch. The PowerShell entry remains byte-identical to the tag.

The wrapper runner selects only `test_wrapper.py` for `--wrapper`. The network suite keeps Antigravity-specific provider, TUI, credential, policy, and argument coverage, plus the provider harness used by the shared guard suite. The restricted fixture installs the qualified files and the Antigravity profile's inputs. The runtime suites use unique workspace names and native temporary storage. The offline wrapper probe test uses the gate's canonical scratch layout.

### Working session

Linux x86_64 on WSL2 6.6.87.2 with rootless Podman 6.2.0, Netavark, and the `cgroupfs` manager. The session exposed four CPUs and used one Podman engine. GPT Luna was unavailable through the session's subagent interface. The independent unit and static checks ran as parallel processes, and the five runner invocations ran together for preflight. ShellCheck and Docgen used the same engine, with separate containers and scratch storage.

The `tools/propagate.py --checklist` selection uses `tools/test-areas.json` with SHA-256 `f124dcd8048337ee3be59f9bd09a2c22206f56bb2c7fb809929868ab1091155b`. The reference's `sandbox-ref-54` record supplies the evidence for the fixture-only shared suites.

| Check | Result |
| --- | --- |
| Host unit checklist, `tests.test_reference_copy tests.test_alignment tests.test_agent_profile` | 47 tests, OK with one skip because the checkout's drvfs ancestors are not protected. The skipped profile test passed separately in Docgen on private native storage. |
| `bash tests/run-runtime.sh --wrapper` | The default image was unavailable. The same runner with `ANTIGRAVITY_CONTAINER_IMAGE=localhost/docgen:1.0.0` ran all 13 synthetic wrapper tests and passed, including the offline qualification probe case. |
| `bash tests/run-runtime.sh --setup-runtime` | Unavailable. The runner stopped at the missing Antigravity runtime image. |
| `bash tests/run-runtime.sh --qualification` | Unavailable. The runner stopped at the missing Antigravity runtime image. |
| `bash tests/run-runtime.sh` | Unavailable. The runner stopped at the missing Antigravity runtime image. A local fixture check verified unique workspace names and native temporary storage outside the worktree mount. |
| `bash tests/run-runtime.sh --network` | Unavailable. The runner stopped at the missing Antigravity runtime image. The fixture inventory check passed in Docgen. |
| Antigravity setup wrapper, image pins, and network fixture inventory | 21 passed in Python 3.12.3 in Docgen. An initial direct host run of the wrapper and setup fixtures failed on unprotected drvfs ancestors and passed when rerun on private native storage. |
| Runtime and guard toolchain image preparation | The pinned Node and Alpine base pulls failed because Podman could not resolve `registry-1.docker.io`. Runtime image ID and build-inputs hash were unavailable. |
| Session engine image preparation | The checklist's `--pull=never` build stopped at its missing pinned Quay base. |
| Static checks | Tagged README and guide render check, `git diff --check`, Bash syntax, pinned ShellCheck, Python 3.9.25 syntax for the changed tests, and `openspec validate adopt-sandbox-ref-54 --strict` passed. PSScriptAnalyzer was unavailable because the package endpoint returned HTTP 502. |

### README migration

| Earlier content | Current location |
| --- | --- |
| Installation, systemd and foreground launch service, direct launches and diagnostics | README Quick Start, Linux guide and setup guide |
| Network modes, mirror management, trust, and supported dependency clients | README Network Modes, mirror guide, setup guide, and network contract |
| Google account and Gemini API-key authentication, persistent state, keyring migration, approval and internal sandbox behavior | Antigravity Notes and security guide |
| Session engine, nested systemd, toolchain recipes and telling the agent | Toolchain guide and Antigravity Notes |
| Windows install, arguments and environment, trust, and mirror and toolchain access | Windows guide, setup guide and Antigravity Notes |
| Worktree scope, state and mount protections, and budgets | Security guide |
| Runtime image, build inputs, updates and rollback | Linux and security guides, Antigravity Notes and image-pin tests |
| Shared copy, wrapper responsibilities, and verification | `AGENTS.md`, network contract and validation record |

Follow-up after closure:

- WSL or native Linux, from the reference checkout: `bash tools/adoption-run.sh ../antigravity-container sandbox-ref-38 sandbox-ref-54`. Pending, including production qualification and the session engine cases.
- Windows PowerShell 5.1 validation and Apple Silicon guided setup and launch. Pending.
- Google account and Gemini API-key acceptance with the adopted release. Pending.

## Adoption of `sandbox-ref-38`: 2026-11-30

Copied from `sandbox-container` tag `sandbox-ref-38` (commit `8f5495a`):
`network/mirror.py`, `network/mirror_policy.py`, `setup/common.py`,
`setup/mirrors.py`, `setup/toolchain-catalog/go.json`,
`setup/toolchain-catalog/maven3.9.json`, `setup/toolchain-catalog/node24.json`,
`setup/toolchain-catalog/python3.13.json`, `setup/toolchain-catalog/rust.json`,
`setup/toolchains.py`, `tests/test_dependency_mirror.py`,
`tests/test_mirror_profiles.py`, `tests/test_toolchains.py`,
`setup/mirror-catalog/crates-io.json`, `setup/mirror-catalog/maven-central.json`,
`setup/mirror-catalog/npm.json` and `setup/mirror-catalog/pypi.json`.
The `tests/test_reference_copy.py` manifest moved to the tag
(`8f5495a6a12b4698e106ebdf0103dafed30811a4`).

The propagation tool reported 13 modified and 4 added files, with no
removals and nothing left unadopted. It also moved the tag references in
`README.md`, `AGENTS.md`, `docs/setup.md` and `docs/network-contract.md`.
Each rewritten statement still holds:

- `network/revisions.py`, `network/mux.py`, the guard, the relay and the
  proxy are unchanged in the range, so mux protocol 2 and guard revision
  `abi3-seccomp-mux-v2` stay;
- the proxy image and the qualification digests include the changed mirror
  modules, so the upgrade note still requires an image refresh.

No Antigravity code, build context, runner or wrapper test changed.
`docs/setup.md` and `README.md` now document:

- the Go `sumdb` origin, with a sample public Go profile;
- the four opt-in language catalog profiles;
- the `registries` warning rule;
- refreshing installed catalog toolchains.

The working session used:

- WSL2 kernel `6.6.87.2-microsoft-standard-WSL2` and host Python 3.11.2;
- Podman client 4.3.1, against a rootless Podman 6.2.0 server with Netavark
  and `cgroupfs` at the session's TCP endpoint.

The session itself runs in provider mode with the dependency mirror, so its
relay holds `127.0.0.1:18081`. Containerized runs used UID 1000 on a private
`0700` tmpfs, with `HOME` under it and `--network=none`.

| Check | Working-session result |
| --- | --- |
| `tests.test_reference_copy`, `tests.test_alignment` and `tests.test_image_pins` on host Python 3.11.2 | 36 passed, including the tagged sibling comparison |
| `tests.test_dependency_mirror` on host Python 3.11.2 | 27 passed in a private network namespace (`unshare -rn` with loopback up). The run included the Go `sumdb` and parent-probe transport case, dual-origin verification, and an `npm install` with the real npm 10.9.9 client from an empty cache. In the session's own network namespace, the npm case cannot bind `127.0.0.1:18081`, which the session relay holds, and the run then hangs on the readiness pipe. This failure is environmental. |
| Mirror host command in a protected temporary release | Ran in `localhost/docgen:1.0.0` on a private tmpfs, because the session's `/claude-home` and `/tmp` fail the protected-path check (their owner is foreign). Help listed `--container-mirror`. `list` showed `al2023`, `crates-io`, `maven-central`, `npm`, `pypi` and `rocky9` as available. `add pypi` installed revision 1 with `default=no`, and `remove pypi` restored its catalog-only listing. |
| Sample Go profile in `docs/setup.md` | The tagged `network/mirror_policy.py` parsed and accepted it. The same `sumdb` on an npm upstream is rejected with `sumdb requires a Go upstream`. |
| Unit discovery in `localhost/docgen:1.0.0` on Python 3.12.3, in four shards | 644 ran: 551 passed, 91 skipped and 2 errors. Both errors are `test_alignment.LineEndings` cases that need `git`, which the image lacks; they passed on the host above. The image also lacks `npm`, and the modules' own skip conditions account for the skips. |
| Rocky Linux 9 `c7307cfbcff9` host-side suites on Python 3.9.25, in two shards | 365 ran: 357 passed, 8 skipped and 0 failed. The run covered `test_mirror_profiles`, `test_toolchains`, `test_setup`, `test_setup_wrapper`, `test_session`, `test_agent_profile`, `test_platform`, `test_qualification`, `test_windows_bootstrap`, `test_windows_enter`, `test_wrapper`, `test_engine`, `test_tls_client_hello` and `test_image_pins`. `test_dependency_mirror` was limited to `RequestTests`, `UpstreamTests`, `VerifiedUpstreamTests` and `CacheTests`, because `ConfinedTransportTests` uses Python 3.11 `asyncio` APIs that only the runtime image provides. |
| `bash tests/run-runtime.sh --shared` | Stopped at preflight with exit 1: `localhost/antigravity-cli:latest` is absent from the session's image store, and the session has no network to build it. The shared modules ran in the host and container sweeps above. |
| `bash tests/run-runtime.sh --setup` | Stopped at preflight with exit 1 because the runtime image is missing. `test_setup` and `test_setup_wrapper` passed on Python 3.12.3 and 3.9.25. |
| `bash tests/run-runtime.sh --setup-runtime` | Stopped at preflight with exit 1 because the runtime image is missing. The five opt-in real installation cases (`SANDBOX_RUNTIME_TESTS=1`) were discovered and skipped in the Python 3.12.3 sweep. |
| `bash tests/run-runtime.sh --qualification` | Stopped at preflight with exit 1 because the runtime image is missing; `localhost/antigravity-guard-toolchain:development` is also absent. `test_qualification` passed on Python 3.12.3 and 3.9.25. |
| Pinned ShellCheck and PSScriptAnalyzer | Unavailable: the analyzer images are absent from the session's image store. `bash -n` passed for all 14 tracked Bash scripts. This adoption changes no shell or PowerShell file. |
| OpenSpec and whitespace | `openspec validate adopt-sandbox-ref-38 --strict` and `git diff --check` passed. A sync projection with `openspec archive --yes` in a scratch copy modified three `dependency-mirror` and three `toolchain-library` requirements, kept every scenario and Purpose, and validated all 15 specs. The strict canonical findings fell from 25 to 24. |

The reference's validation record for `sandbox-ref-38` reports a live
Windows 11 Podman Machine run at `c140b41`:

- `--container-install` rebuilt the proxy image with the updated mirror
  modules;
- `--container-mirror verify go-public` probed both `proxy.golang.org` and
  `sum.golang.org`;
- in a `mirror` session, `go get github.com/google/uuid` downloaded the
  module and verified its checksum;
- `go get github.com/pkg/errors` failed closed with HTTP `403`.

These runs cover the reference release, not Antigravity.

Follow-up after closure

- Refresh Antigravity's setup images on WSL or native Linux. Then run these
  from `sandbox-container`:
  - `bash tools/adoption-run.sh ../antigravity-container sandbox-ref-37 sandbox-ref-38`;
  - `bash tools/mirror-validate.sh ../antigravity-container`, including the
    live `go get` with `GOSUMDB=sum.golang.org` and provider plus
    `/mirror/` coexistence;
  - `bash tools/shellcheck.sh ../antigravity-container`;
  - `bash tools/powershell.sh ../antigravity-container`.

  All pending.
- On Windows, run `.\antigravity-container.ps1 --container-install` and
  `--container-setup` with the image refresh, then
  `.\tools\mirror-validate.ps1 -Checkout <Windows checkout>` on Windows
  PowerShell 5.1 and PowerShell 7: pending.
- After merge, copy Antigravity's parity row to the reference and the
  sibling wrappers. The `sandbox-ref-37` host follow-ups below remain
  pending. Track any defect found in a separate change.

## Adoption of `sandbox-ref-37` (2026-11-30)

Antigravity's manifest now pins `sandbox-container` at
`be3756828e78aef03770ad8ad9d273051bfe2311`. The propagation tool copied
33 updates and 10 new shared files with zero removals. The thin Windows entry
and `.gitattributes` match the tag byte for byte. The Antigravity runtime
context admits the three egress modules and excludes other descendants of
`network/`, as verified by a real Podman build.

The working session used WSL2 kernel `6.6.87.2-microsoft-standard-WSL2`,
host Python 3.11.2 and Podman client 4.3.1. The Windows Podman Machine
exposed a rootless Podman 6.2.0 engine with Netavark and `cgroupfs` through
the session's TCP endpoint. Tests needing private executable storage ran
as UID 1000 on native `0700` tmpfs because the Windows checkout reports
Unix modes as `0777` and the session's own temporary directories are
`noexec`.

| Check | Working-session result |
| --- | --- |
| `tests.test_reference_copy`, `tests.test_alignment` and `tests.test_image_pins` on host Python 3.11.2 | 36 passed, including the tagged sibling comparison and LF and Windows script alignment |
| Native private-storage unit discovery in `localhost/docgen:1.0.0` on Python 3.12.3 | 611 ran across four shards, 521 passed and 90 skipped. The Git-dependent reference-copy and alignment modules ran in the host checkout above. Skips cover opt-in engine and guard cases, the npm client and the Windows drive mount. All 10 setup-wrapper tests passed on a repeat run after stabilizing the PTY prompt cancellation with terminal EOF. The dedicated signal-cancellation test remains covered. |
| Rocky Linux 9 host-side suites on Python 3.9.25 | 359 ran, 351 passed and eight opt-in cases skipped after the PTY fixture correction. Includes mirror profile import, verified HTTPS, probe timeouts, guided setup and wrapper checks. Relay transport cases use the runtime Python 3.11+ APIs and ran on Python 3.11.2 and 3.12.3. |
| Dependency mirror suite on host Python 3.11.2 | 22 passed, including an npm install from an empty cache, read-only transport and upstream TLS checks |
| Mirror host command in a protected temporary release | Help showed the four modes and `--container-mirror`. Both public catalog entries were listed and installed. Listing showed the installed revisions and removing Rocky 9 restored its catalog-only listing. |
| `bash tests/run-runtime.sh --shared` | Runtime image unavailable at preflight. The credential-free modules ran through host and private-storage tests above. |
| `bash tests/run-runtime.sh --setup` | Runtime image unavailable at preflight. The setup unit and PTY suites ran against credential-free fixtures. |
| `bash tests/run-runtime.sh --setup-runtime` | Runtime image unavailable at preflight. Real installation and rollback cases were discovered with their opt-in disabled. |
| `bash tests/run-runtime.sh --qualification` | Antigravity runtime and guard-toolchain images unavailable. The qualification contract tests ran in the unit sweep. |
| `bash tests/run-runtime.sh --wrapper` | Runtime image unavailable at preflight. Synthetic wrapper tests exercised offline, mirror and combined mirror/provider relay arguments. |
| `bash tests/run-runtime.sh` | Full Antigravity runtime unavailable. The build-context case passed on the real Podman engine using the available Docgen image as the fixture's base. That case checks the context inventory and egress module copies independently of `agy`. |
| `bash tests/run-runtime.sh --network-policy` | Runtime image unavailable at preflight. The network-policy unit suite ran in the Python 3.12.3 sweep. |
| `bash tests/run-runtime.sh --mux` | Runtime image unavailable at preflight. The mux unit suite ran in the Python 3.12.3 sweep. |
| `bash tests/run-runtime.sh --guard` | Antigravity runtime and guard-toolchain images unavailable. Guard runtime cases were skipped. |
| `bash tests/run-runtime.sh --network` | Antigravity runtime and guard-toolchain images unavailable. Network runtime, setup runtime and default runtime discovery found 55 opt-in tests. |
| Pinned ShellCheck and PSScriptAnalyzer | The session image store lacked both analyzer images. Syntax checks passed for all 14 tracked Bash scripts and all six modified Python test files. |
| OpenSpec and whitespace | Strict change validation and `git diff --check` passed. A sync preview in a temporary copy validated 15 specs and kept the existing scenarios and engine capability label. The strict canonical findings remained at 25. |

The reference's validation record for `be37568` reports mirror validator
results of 22 passed on native Rocky 9, 21 passed with one skip on WSL, and
23 passed with one skip on PowerShell 7. These runs cover the reference
release. The Antigravity host checks below track the wrapper's own evidence.

Follow-up after closure

- Refresh Antigravity's setup images and run
  `bash tools/adoption-run.sh ../antigravity-container sandbox-ref-36 sandbox-ref-37`
  and `bash tools/mirror-validate.sh ../antigravity-container` from
  `sandbox-container` on WSL or native Linux. Check provider coexistence and
  nested systemd/DNF with registered test toolchains. Pinned lint checks and
  host runtime smoke checks are pending.
- Refresh the Windows installation through setup. Run
  `.\tools\windows-validate.ps1 -Checkout <Windows checkout>` with Windows
  PowerShell 5.1 and `.\tools\mirror-validate.ps1 -Checkout <Windows checkout>`
  with PowerShell 5.1 and 7. Windows drive imports, live mirror and nested
  validation are pending.
- Record the host results and propagate the Antigravity parity row after
  merge. Track defects found during host validation in separate changes.

## Adoption of `sandbox-ref-36` development checks: 2026-11-26

Copied the shared files from `sandbox-container` commit
`ce2c9d28873838a4ac541da34edaf7d8b5264be4`. The adoption runner generated
the checklist for the full shared, setup, setup-runtime, qualification,
wrapper, runtime, network-feasibility, guard and network modes.

The development session had a WSL2 6.6.87.2 kernel, a Windows-mounted 9p
checkout, and a read-only container root. The mounted drive permits
fixture script execution and reports file and directory modes as `0777`.
The local Podman client returned `Operation not permitted`.

| Check | Result |
| --- | --- |
| Manifest, alignment, engine fixtures, profile, image pins, Windows bootstrap and wrapper help | 84 passed and one skipped on executable 9p storage. This group includes the byte comparison against the tagged reference |
| Legacy Podman opt-in | Nine configured mode and argument combinations, including build-only, refused it before state creation |
| Network policy, TLS, multiplexing and platform | 67 passed and one skipped |
| Qualification contracts and toolchain recipe validation | 30 passed, including schema 2, image recipe and catalog checks |
| Shared setup on `/tmp` | 25 passed, 19 failures and 49 errors. The failing cases and result categories matched the reference checkout in the same environment. They include rejected writable ancestors and unavailable executable fixtures or engine calls |
| Windows namespace entry and library path fixtures | The Windows enter fixture failed its `0700` and `0600` assertions on 9p because the mount reports `0777`. The recipe and archive translation test reached library preparation and was blocked by the world-writable `/tmp` ancestor |
| Runtime discovery | 55 Podman-dependent tests discovered and skipped. The wrapper runner stopped when Podman returned `Operation not permitted` |
| Syntax, whitespace and specification checks | Bash and Python syntax, `git diff --check`, strict OpenSpec validation and the spec merge preview passed |
| Pinned ShellCheck and PSScriptAnalyzer | Unavailable. Podman returned `Operation not permitted` and the analyzer package endpoint returned HTTP 502 |
| Adoption runner | Generated the checklist and stopped in preflight. The Podman queries failed, image availability could not be established, and both the home and temporary filesystems had less than 1 GiB free |

Production validation follows closure of this change. The Linux or WSL run
uses the recorded checklist, including the runtime and guard-toolchain
images and the Alpine sample pinned in `tests/test_runtime.py`. The runner
rebuilds `localhost/antigravity-cli-engine:latest`. Record its identity and
`SETUID,SETGID,SYS_CHROOT,CHOWN` label, the native setup and guarded Gemini
results, and the Windows post-release validation as they are performed.
Open separate changes for defects found in production. The older entries
below retain the evidence for their tags.

## Environment

Initial implementation checks on 2026-10-31 used Linux amd64, rootless
Podman 4.9.3 on Ubuntu 24.04 / WSL2 kernel 6.6.87.2, with SELinux disabled.
Codex ran in a container connected to the host through a Unix socket.
Workspace bind sources retained their host absolute paths.

The official installer selected Antigravity CLI 1.4.12, verified its SHA-512
checksum, and installed an x86-64 dynamically linked ELF executable.
The image reported glibc 2.36 and OpenSpec 1.16.0. Required shared libraries
resolved successfully as UID/GID 1000 with a read-only root filesystem.

## Commands and coverage

The initial implementation automated run passed **19 wrapper tests and 9 runtime tests**.
ShellCheck passed for the wrapper, entrypoint, keyring helper, and verification
scripts. `openspec validate add-antigravity-container-runtime --strict` passed.

- `python3 -m unittest discover -s tests -p test_wrapper.py -v`: wrapper
  argument forwarding, boolean combinations, help without Podman, build paths,
  errors, identity/mount argv, name collisions, stdin, exit status, signals,
  and API key forwarding by name.
- `bash tests/run-runtime.sh`: opt-in runtime checks using the built image,
  rootless service, real workspace binds, and private native Linux storage for
  dummy keyring data. The runner creates and removes its own Podman volume.
- `tests/image-smoke.sh`, fed to Bash inside the image: non-root CLI startup,
  tool availability, ABI, writable home/tmp, read-only system, and disabled
  automatic updates.

The runtime suite checks project isolation with an external sentinel,
file ownership, persistent state, ephemeral `/tmp`, Git worktrees with shared
metadata, child container binds through the host socket, concurrent shell
sessions, Secret Service persistence, incorrect passphrases, and native
missing-API-key diagnostics. Test secrets are synthetic and never represent
Google credentials.

## Filesystem findings

The Windows-backed workspace did not enforce mode 0700 for new directories.
The wrapper rejects application state with group/other permissions or the
wrong owner. Credential tests therefore use a disposable native Linux Podman
volume mounted at its original host path in the verification runner.
Projects can remain on Windows-backed storage; choose a private native Linux
path for `ANTIGRAVITY_CONTAINER_STATE_DIR`.

In the initial implementation, the image's `/run` directory was not writable
by the non-root process; the explicit mount policy below supersedes that layout. The
private D-Bus/keyring runtime directory is created with mode 0700 in `/tmp`,
which is a per-container ephemeral tmpfs.

Concurrent account helpers using the same state are rejected by an exclusive
keyring lock; this was verified with two real container sessions. Sequential
sessions reused a dummy credential after container recreation and rejected
an incorrect passphrase. An in-container `/proc` audit found no plaintext
keyring passphrase in readable process arguments or environments. Concurrent
shell sessions completed independently. Targeted checks also confirmed that
YOLO combined with `--version` does not prompt for a keyring passphrase.

An interactive probe of the actual CLI reached the Google OAuth menu and,
after selecting it, printed an external authorization URL without using a
host display, browser, keyring, or bus. That initial probe did not sign in to
a Google account. No live authorization URL was retained in this report.

## User-reported account acceptance

The user subsequently completed manual acceptance on Linux amd64 with
rootless Podman 4.9.3 and Antigravity CLI 1.4.12, using a new dedicated state
directory with mode 0700 and owner UID 1000. They confirmed:

- Google OAuth completed and the CLI opened an authenticated session.
- The agent created `acceptance.txt` containing `antigravity-container-ok`.
  The host reported owner `1000:1000` and permissions `600`.
- After exiting and recreating the container, entering only the keyring
  passphrase restored the authenticated session without repeating OAuth.
- `/logout` returned the CLI to authentication. After exiting and recreating
  the container again, Google authentication was still required.

These results establish the account login, model-backed project operation,
session persistence, and logout lifecycle for the tested environment. No
credentials or authorization codes were supplied to Codex.

The user then completed the account-backed worktree check with
`--container-git-worktree`, YOLO disabled, and Podman socket access disabled.
Inside the linked worktree, the agent ran `git status --short` successfully
with a clean initial result, and `git rev-parse --git-common-dir` resolved to
the main repository's `.git` directory under the mounted common parent.
The agent created `worktree-acceptance.txt` containing `worktree-ok`. After
exiting the container, the user's host-side `cat` confirmed that content and
`git status --short` reported `?? worktree-acceptance.txt`. Together with the
earlier login/restart/logout results and automated mount-boundary checks,
this completes task 5.2 for the tested amd64 environment.

## User-reported API provider acceptance

The user ran a headless prompt with session-only
`--settings '{"modelProvider":"gemini"}'`, an exported API key, stdin
redirected from `/dev/null`, and a 60-second print timeout. The CLI returned
`api-provider-ok` and the wrapper exited with code 0. The key was entered
privately in the user's terminal and was not supplied to Codex.

The user then ran a headless API-provider prompt with
`ANTIGRAVITY_YOLO=1` and `ANTIGRAVITY_CONTAINER_PODMAN=0`. The agent executed a
terminal command that checked that `/run/podman/podman.sock` was not a socket
and `CONTAINER_HOST` was empty before writing `yolo-acceptance.txt`. The
agent reported command exit status 0, the wrapper exited with code 0, and
the user's host-side `cat` returned `yolo-no-podman-ok`. Stdin was redirected
from `/dev/null`, so the command completed without interactive approvals.

## User-reported sandbox failure

With YOLO and Podman access disabled, the user ran `--sandbox` with the API
provider and `toolPermission: proceed-in-sandbox`. The agent reported:

```text
Command failed to run: connecting to sandbox server: read unix @->@: recvmsg: connection reset by peer.
```

The wrapper returned exit code 0, but `sandbox-acceptance.txt` was absent.
This is a failed sandbox operation, not a successful execution. Native CLI
completion status alone does not establish success of an agent tool call.

Credential-free probes in the built image, with a read-only root, UID 1000,
and the wrapper's tmpfs options, successfully ran both
`unshare --user --map-root-user true` and a Bubblewrap user-namespace command.
These probes establish basic namespace availability in the tested engine;
they do not establish that Google's sandbox starts correctly.

The user subsequently supplied the specific CLI diagnostic:

```text
sbox: sethostname: operation not permitted
```

The host's actual default seccomp profile allows `sethostname` only when the
container has `CAP_SYS_ADMIN`, and explicitly returns EPERM otherwise. A
credential-free probe reproduced EPERM when calling `sethostname` as root
inside newly created user and UTS namespaces under the default profile.

A temporary diagnostic profile retained the host policy and changed only
`sethostname` to unconditional syscall allowance. The same namespaced probe
then succeeded without adding capabilities or changing the read-only root.
Outside the nested user namespace, the call still failed with EPERM and the
container hostname remained unchanged. These tests isolate a seccomp obstacle;
full Google sandbox execution with the diagnostic profile has not yet been
tested. No production wrapper policy was changed.

The earlier certificate-installation hypothesis from a similar Google issue
is not supported by the diagnostic supplied for this environment.

### Accepted limitation

The user chose to document this incompatibility and retain the standard
container security policy. The project does not add a custom seccomp profile,
a profile-selection environment variable, `CAP_SYS_ADMIN`, or privileged
execution. The temporary profile was a diagnostic experiment, not a supported
runtime configuration or proof of successful Google sandbox execution.

The sandbox compatibility check is complete with a documented failure on the
tested versions; sandboxed command execution did not pass. Headless API and
YOLO operations passed independently. Task 5.3 is satisfied by recording
these outcomes and the seccomp limitation without expanding privileges.
Recheck the internal sandbox after relevant CLI or engine updates.

## Acceptance checks requiring additional environments or credentials

The following checks remain separate from synthetic Secret Service and
wrapper tests and must not be counted as passed based on those tests:

- Linux arm64 image build and execution on a suitable runner.
- SELinux enforcing socket and workspace access.

The user confirmed that no ARM machine is currently available. The local
amd64 engine also had no registered ARM emulator when checked. No arm64
build or execution result is claimed. Task 5.1 remains open for its arm64
portion; its amd64 checks have passed. The user explicitly authorized
archiving the change with this task incomplete. The archived checklist
preserves that status; future arm64 verification can be tracked separately
when a suitable runner becomes available.

To reproduce manual account acceptance, start with a new private state directory on a
native Linux filesystem, launch the wrapper in a terminal, set its keyring
passphrase, and finish Google sign-in in your own browser. Ask the agent to
create a harmless file in a disposable project. Restart with the same state,
unlock the keyring, confirm session reuse, then run `/logout` and verify a new
launch no longer reuses the account. Never put credentials, authorization
codes, or live authorization URLs into a test report.

For the API provider, set `modelProvider: gemini` in the dedicated settings,
export your key privately in your shell, and run a harmless `-p` prompt with a
finite `--print-timeout`. Repeat with `ANTIGRAVITY_YOLO=1` and inspect the
container to confirm that YOLO did not add a Podman socket. Test `--sandbox`
separately, recording the actual host behavior without expanding privileges.


## Launch preflight hardening (2026-11-01)

Change: `harden-container-launch-preflight`. Tests used the existing Linux
amd64 image through the same-host Unix rootless Podman service, retaining host
absolute bind paths and using disposable native Linux volume storage for state.
The host engine is Podman 4.9.3 on WSL2 kernel
`6.6.87.2-microsoft-standard-WSL2`; the outer client is Podman 4.3.1.
SELinux is disabled and the standard seccomp policy remains enabled.
The existing image reports Antigravity CLI 1.4.12 and OpenSpec 1.16.0.

Final checks passed:

- `python3 -m unittest discover -s tests -p test_wrapper.py -v`:
  **32 tests passed** (41.389 seconds).
- `bash tests/run-runtime.sh`: **12 tests passed** (65.684 seconds), using
  a disposable native-state volume that the runner removed after completion.
- Bash syntax checks for all five shell scripts, and ShellCheck 0.11.0
  through `docker.io/koalaman/shellcheck:stable`: passed.
- `openspec validate harden-container-launch-preflight --strict`: passed.

The expanded wrapper regressions cover complete engine and delegation
responses (including extra blank records), failed queries, empty Unix launch
endpoints, socket precedence/canonicalization/remapping and spaces, exact
opt-in across CLI/shell and YOLO combinations, early private-state rejection,
state symlinks, inherited wrapper umask, explicit mount arguments, and cleanup
on success, failure, retry exhaustion, unexpected command failure, and handled
TERM/INT/HUP interruption after diagnostic allocation. Fault injection tests
exercise ownership, non-native mode reporting, and path-resolution failures
without requiring administrator privileges or filesystem races.

The real rootless runtime checks established:

- `/tmp` is executable tmpfs, `/var/tmp` and `/run` are `noexec` tmpfs;
  all use `nosuid,nodev` and are writable by the session user. Their limits
  are respectively 512 MiB, 512 MiB, and 32 MiB. The wrapper explicitly sets
  mode `1777`, including `/run`, rather than copying its root-owned image mode.
  Native executable probes succeed from `/tmp` and are denied on the other
  two mounts; temporary sentinels disappear on container replacement.
- A disposable derived image defining `CONTAINER_HOST` cannot retain that
  value when delegation is `0` or `true`; the environment variable is absent,
  no socket is exposed, and the outer Unix launch connection still works.
- Delegation enabled with `1` supports a real child-container project bind
  and preserves caller ownership. Fake-engine checks separately establish
  that choosing a distinct delegation endpoint does not retarget launch calls.
- Shell and API-entrypoint probes observed umask `022` and controlled file
  mode `0644`. The API test substitutes a harmless `agy` probe after selecting
  the native `gemini` provider; it performs no model request. The real account
  helper with dummy passphrases observed umask `077`, file mode `0600`, and
  private runtime mode `0700`. These are measured runtime properties, not
  consequences inferred from the wrapper's temporary state-creation umask.
- Image smoke checks, state persistence and ownership, worktree boundaries,
  concurrent sessions, keyring persistence/unlock and rejection of wrong or
  mismatched passphrases, credential process audits, and native missing-key
  diagnostics pass with the explicit mount policy.

These tests use synthetic secrets and do not repeat Google OAuth or paid
model acceptance. Existing arm64, SELinux-enforcing, and internal sandbox
limitations remain as recorded above. Temporary diagnostic cleanup covers
exits where the EXIT handler can run; SIGKILL and host failure are excluded.


### TODO acceptance mapping

| TODO item | Evidence |
| --- | --- |
| Complete launch response | `test_complete_launch_response_required`, both normal and explicit rebuild paths |
| Empty Unix launch endpoint | `test_launch_endpoint_rejected_before_query`, no engine calls |
| Exact delegation opt-in | `test_exact_delegation_cli_and_shell`, independent YOLO combinations |
| Strict socket path and response | Socket response, inaccessible/relative socket, selection, canonicalization, and host remapping wrapper regressions |
| Clear disabled connection | `test_disabled_delegation_removes_image_default` plus launch-connection independence checks |
| State before image operations | `test_state_preflight_failures_before_images`, creation/resolution/ownership/access/mode failures |
| Explicit temporary mounts | Argument regression, `test_explicit_temporary_mounts`, image smoke and keyring lifecycle |
| Scoped state umask | `test_private_state_symlink_and_scoped_umask` and `test_runtime_file_modes_by_execution_path` |
| Diagnostic cleanup | `test_diagnostic_cleanup_all_exit_paths` and `test_diagnostic_cleanup_on_startup_signals` |


## Bounded shutdown and build-context alignment (2026-11-01)

Change: `harden-session-shutdown-and-build-context`. Checks used the existing
Antigravity CLI 1.4.12 image, Linux amd64, and the same-host Unix rootless
Podman 4.9.3 service on WSL2, with SELinux disabled and standard seccomp.
Runtime state used a disposable native Linux volume at its original host path.

Final checks passed:

- `python3 -m unittest discover -s tests -p test_wrapper.py -v`:
  **39 tests passed** in 126.591 seconds.
- Bash syntax checks and ShellCheck 0.11.0 for all five shell scripts: passed.
  ShellCheck ran through the existing `docker.io/koalaman/shellcheck:stable`
  container because the host sandbox does not provide the executable.
- `openspec validate harden-session-shutdown-and-build-context --strict` and
  `git diff --check`: passed.

`bash tests/run-runtime.sh` passed **14 tests** in 82.729 seconds. The new real
shutdown check started a shell ignoring TERM, identified its unique workdir
and owned container ID, interrupted the wrapper, observed bounded status 143,
and confirmed that the owned container was gone while an unrelated stopped
sentinel container survived. Test resources were removed afterward.

The new build fixture used the actual `.containerignore` and both real helper
sources. Podman successfully copied and installed the executable entrypoint
and keyring helper. A `COPY .` inventory contained exactly the root-level
`Containerfile`, `.containerignore`, `container-entrypoint.sh`, and
`keyring-session.sh`. Synthetic unknown files, `.env`, local Gemini settings,
keyring/state files, Git metadata, and nested same-named files were absent.
The fixture image and synthetic context were removed. This verifies engine
ignore matching independently of Git ignore rules without a release download.

Wrapper lifecycle regressions exercise first-signal precedence in CLI and
shell modes; CID publication before and after interruption; five-second
interrupted-create completion followed by bounded cancellation; CID recovery
from a TERM cancellation handler; stalled creation with no recoverable ID;
ignored application TERM; stalled or failed kill/removal calls; and clients
ignoring TERM. Real timeout budgets remain active, with a conservative
30-second outer ceiling for combined failure paths. Normal exit statuses 0,
23, and 125 survive failed or timed-out removal without create retries.
Private bookkeeping directories use mode 0700; redirected output/error files
use mode 0600 without changing the engine client's inherited umask.

The full existing runtime suite also passed keyring/D-Bus persistence,
wrong-passphrase/mismatch rejection, account locking, native API missing-key
diagnostics, measured shell/API/account file modes, temporary mount limits and
execution policies, workspace/worktree boundaries, and delegated child binds.
No real Google OAuth or paid model request was repeated. Existing arm64,
SELinux-enforcing, and internal sandbox limitations remain unchanged.

Coreutils timeout is now a checked host prerequisite. Five seconds of
application grace is one phase, not the total shutdown budget. Every engine
forward/removal call has five seconds plus one second for KILL escalation;
local client TERM grace is five seconds with at most one second for final
observation/reaping. Successful client cancellation does not prove that a
remote create request was cancelled: unresolved ownership is reported for
manual inspection and never permits deletion by guessed name. Engine loss,
SIGKILL, host failure, and uninterruptible kernel tasks can prevent resource
removal despite bounded userspace cleanup attempts.

## Common specification names: 2026-11-09

The OpenSpec capabilities were renamed to the scheme shared by the five wrappers (Wave 1, `sandbox-ref-2`). Requirements and scenarios are unchanged; only directory names and spec titles changed. Earlier sections and archived changes keep the names that were current at the time.

| Previous name | Current name |
| --- | --- |
| `agent-permissions` | `container-podman-access` |
| `container-authentication` | `agent-authentication` |

`openspec validate --specs` passed: 5 specs, 0 failures.

## Session hardening baseline (B01–B05): 2026-11-09

Change `harden-session-baseline` (Wave 2), ported from the `claude-container`
reference at tag `sandbox-ref-2` and the matching Codex change. Host: WSL2
x86_64, kernel 6.6.87.2-microsoft-standard-WSL2, rootless Podman 4.9.3 with
cgroup v2. No credentials, Google login or model requests were used.

Pre-change baseline with image `5c425a152ccc` (agy 1.4.12 from the latest-release
installer, OpenSpec 1.16.0 unpinned): capability sets 0 except bounding
`00000000800405fb`, `NoNewPrivs` 0, `memory.max` `max`, `pids.max` 2048 (engine
default), `cpu.max` `max 100000`. The existing runtime suite passed 14 tests.
Before changing the wrapper, the same image was run with `--cap-drop=all`,
`--security-opt=no-new-privileges` and the default budgets: a private
`dbus-run-session` with `gnome-keyring-daemon --unlock` reported the collection
unlocked, `secret-tool` stored and looked up a dummy secret, and Bubblewrap and
the delegated Podman client worked. No capability was needed.

After the change, image `ec5d5f1df09e` built from the pinned recipe: base
`docker.io/library/node:22-bookworm-slim@sha256:4b150b48b4116e2a22f2c39cc27025fbf4f153e2078fd3b14d159fdb5c7279da`,
`agy --version` `1.5.3` from the recorded `linux-x64` artifact and SHA-512,
`openspec --version` `1.16.0`. A build with a wrong SHA-512 failed at
`sha512sum --check` and produced no image. The arm64 artifact and checksum are
recorded from the official manifest but were not built on this host.

| Check | Result |
| --- | --- |
| `tests/test_wrapper.py` (runner container) | Initial run: 2 failures and 1 error, because the existing fake engine keeps its call log across invocations; the ported tests now clear it. Then 1 failure: a fast exit with a 1-second limit printed the lifetime notice because Bash `SECONDS` has whole-second granularity; the test uses a 2-second limit and a 30-second limit for the early exit. Rerun: passed, 48 tests |
| `tests/test_image_pins.py` | Passed: 2 tests, including mutated recipes (tag-only base, `@latest`, unversioned OpenSpec, installer, manifest URL, missing or malformed SHA-512, missing architecture, version mismatch, missing verification) |
| `bash tests/run-runtime.sh` | Initial run: 2 failures, because two unrelated `pi-container` containers named `project-with-spaces-*` (created 2026-11-03) were present; the checks now compare the session list before and after. Rerun: passed, 18 tests |
| Effective hardening | All capability sets 0, `NoNewPrivs` 1, private cgroup namespace; `memory.max`, `pids.max` and `cpu.max` matched 4 GiB/512/2 CPUs and 1536 MiB/256/1.5 CPUs, with and without delegation; 80 children with a 32-process budget failed as expected |
| Keyring under hardening | The keyring runtime tests now run with the wrapper's capability drop, no-new-privileges and default budgets: creation, persistence, wrong passphrase, missing terminal, mismatch and concurrent locking passed |
| Tools under hardening | Bubblewrap, Git, OpenSpec, image smoke, the build-context inventory and a delegated child container passed. The Gemini API-key missing-key diagnostic passed without a terminal |
| Lifetime | `ANTIGRAVITY_CONTAINER_RUN_TIMEOUT=3` stopped `sleep 60`; the client returned 255, the notice was printed and the owned container was removed. An early `exit 7` returned 7 without a notice |
| Refused workspace | A launch with the workspace equal to `HOME` exited 1 before any engine operation |
| `bash -n`, `git diff --check`, `openspec validate harden-session-baseline --strict` | Passed |

Known limitation shared with the reference wrappers: the lifetime notice
compares whole seconds, so with a 1-second limit a fast non-zero exit can
print the notice; the exit status is never altered. Not covered by the
automated checks: the Python budget module, setup questions and qualification
binding (Wave 3).

Operator check, 2026-11-09: authenticated account login with agy 1.5.3 on the
hardened, pinned image succeeded.

## Network egress port (`add-network-egress`): 2026-11-10

Target: WSL2 kernel 6.6.87.2, Landlock ABI 3, rootless Podman client 4.3.1 and
server 4.9.3 with Netavark. Shared files at `claude-container` `sandbox-ref-8`
(commit `12cffab`). The guard was packaged from the reference toolchain
(`localhost/antigravity-guard-toolchain:development`, `0b69ba43c894…`). Its
SHA-256 `0c647dfea75667a46a8cd4cc4dfea4ee3d10363752ea7ce5957162bacd6d7ec9`
equals the guard of the other wrappers. The proxy image
`localhost/antigravity-egress:local` is `13adbfafd7bd…`, the same agent-neutral
image.

### Keyring decision

The guard denies new Unix sockets and listeners, so the private D-Bus session
and GNOME keyring cannot work in restricted modes. On 2026-11-10 the operator
chose `agy`'s file token storage in every mode and the removal of the keyring.
The measurements below confirm the fallback without a bus.

### Measured `agy` 1.5.3 behavior

Image `ec5d5f1df09e` (before this change) and `8084f5fea2ba` (after), with
dummy credentials only:

| Check | Result |
| --- | --- |
| Token storage | `agy` logs `Using file-based token storage because SSH session detected` (with the sign-in marker) or `because no D-Bus session bus detected` (under the guard). It reads `~/.gemini/antigravity-cli/antigravity-oauth-token` (traced with `strace`). Plugin secrets and the user scope live in `~/.config/antigravity/` |
| Sign-in without a bus | The TUI offers Google OAuth; the URL/code flow reached the code prompt with no keyring prompt. The authorization URL uses `accounts.google.com` with redirect `https://antigravity.google/oauth-callback` |
| Concurrent sessions on one state | Two concurrent `agy -p` sessions left valid configuration JSON; `agy` writes it with a temporary file and rename. Concurrent token refresh needs a real account and is part of the operator checks |
| Hosts, logging proxy | Account mode without a token: only `CONNECT play.googleapis.com:443` (telemetry). Gemini API mode: `generativelanguage.googleapis.com:443` plus telemetry. `strace` showed no direct connection besides the proxy |
| Account hosts (static) | Token endpoint `https://oauth2.googleapis.com/token`, model service `https://cloudcode-pa.googleapis.com`; `www.googleapis.com` (user information) is excluded. A synthetic token file was not accepted (the stored token also records the authentication method), so post-sign-in hosts remain an operator check |
| Telemetry and update | `AGY_CLI_DISABLE_AUTO_UPDATE=true` logged as honored. Telemetry to `play.googleapis.com/log` continued with `telemetryEnabled: false`; no environment control was found. The proxy denies it |
| Proxy and CA | `HTTPS_PROXY` honored. With a synthetic CA: no trust gave `x509: certificate signed by unknown authority`; `SSL_CERT_FILE` with the bundle reached the fixture; `AGY_CA_CERT` alone did not |
| Under the guard (offline) | `enforced revision=abi3-seccomp-mux-v1 abi=3`. `agy --version` 1.5.3. `agy -p` against a loopback Gemini stub (`GOOGLE_GEMINI_BASE_URL`) streamed `fixture-done`. With `--dangerously-skip-permissions`, a `run_command` tool call wrote a sentinel owned by UID 1000. The language server listened on loopback TCP. The TUI rendered and exited 0 after two Ctrl+C |
| Denied under the guard | A Unix listener (`PermissionError`); Bubblewrap (`Failed to make / slave: Operation not permitted`). `agy`'s only Unix-socket use was a connection attempt to the absent `/var/run/nscd/socket` |
| Layout | The guard accepted the dedicated home, exec `/tmp`, noexec `/run` and `/var/tmp` (mode `1777`), and a shared `.gemini` bind below a mode-`1777` tmpfs home (a mode-`0700` tmpfs home blocked traversal) |

### Results

Runtime image after the change: `localhost/antigravity-cli:latest`
`8084f5fea2ba…` (`agy` 1.5.3; `relay.py` and `mux.py` match `network/` by
SHA-256; no `dbus-daemon`, `gnome-keyring-daemon` or `secret-tool`).

| Check | Result |
| --- | --- |
| `bash -n`, ShellCheck | Passed, no findings |
| `tests/test_reference_copy.py` | Passed; fails on an injected byte change and an injected identifier |
| `--wrapper` | Passed: 61 tests. First run: 7 expected failures from the new maintenance gate, the D-Bus `--unsetenv` and the state-resolution message; tests and the build-status propagation were updated |
| `--shared` | Passed: 138 tests, 27 skipped (run by the modes) |
| `--guard`, `--guard-idle` | Passed: 19 tests (1 skipped) and 1 test. Before `tests/test_network_runtime.py` existed, the three guarded TLS cases could not import it |
| `--network-feasibility`, `--network-policy`, `--mux` | Passed: 1, 14 and 26 tests |
| `--qualification` | Passed: 18 tests (before the wrapper integration: 6 expected failures) |
| `--network` (offline, provider, TLS fixture, CA off and on, budgets, concurrency, cleanup, real `agy` tool call through the relay, TUI) | Passed: 21 tests |
| default (unrestricted runtime suite) | Passed: 16 tests, including the five-file build context, image smoke, no bus and file token storage. A first run failed because the runner mounted the project read-only; the default mode now mounts it read-write, as before |
| `openspec validate add-network-egress --strict`, `git diff --check` | Valid, clean |
| markdownlint | No findings except MD013 (line length), which the existing README already had; the repository has no markdownlint configuration |

The provider acceptance ran `agy --dangerously-skip-permissions -p` with a
synthetic key under `controlled-gemini-api`: the request to
`generativelanguage.googleapis.com` went through the relay and the production
proxy to the TLS fixture, trusted through the host CA bundle; the returned
`run_command` call wrote the workspace sentinel, and the second turn returned
`fixture-tool-complete`.

No container, network or volume labeled `io.antigravity-container` remained
after the runs; pre-existing containers were untouched.

Operator-run authenticated checks (Google account sign-in, token reuse and
refresh, model requests and `/logout` under `google-account`; Gemini API-key
requests under `gemini-api`) are pending until all Waves are complete. They
also decide whether `google-account` needs another host.

## Guided setup (`add-container-setup`): 2026-11-10

Target as in the network egress port (WSL2 kernel 6.6.87.2, Landlock ABI 3,
Podman client 4.3.1 and server 4.9.3, Netavark). Shared files at
`claude-container` `sandbox-ref-9` (commit `8b191e5`). Images:
`localhost/antigravity-cli:latest` `8084f5fea2ba…`,
`localhost/antigravity-egress:local` `13adbfafd7bd…`, toolchain
`0b69ba43c894…`.

`sandbox-ref-9` was created for this change. `agy` 1.5.3 has no login
subcommand, so the `account` method declares empty `login_args`, and setup
offers sign-in inside the interactive `agy` through the installed wrapper.
Codex, OpenCode and Pi adopted the tag before this copy, with `--shared` and
`--setup` (Pi also `--setup-runtime`) passing.

Found during apply: the shared smoke check requires a writable
`ANTIGRAVITY_CONTAINER_CONFIG_DIR`, but a fresh dedicated or isolated home has
no `.gemini` until `agy` runs. The wrapper now creates a private `.gemini` in
that home when it is missing, as the other wrappers create their configuration
directory, and leaves an existing one unchanged.

### Setup transcripts (provider mode, disposable `HOME`, no credentials)

| Run | Observed |
| --- | --- |
| `gemini`, no key | Residual exfiltration notice and acknowledgement; maintenance authorization; guard `abi3-seccomp-mux-v1` packaged; `Sandbox qualification: locally-qualified`; `Sandbox: ready`; `Authentication pending. Supply GEMINI_API_KEY`; the managed `--version` launch printed 1.5.3 |
| `account`, offer declined | `Run Antigravity account sign-in now? It opens Antigravity interactively; exit it when signed in.`; `Next authentication action: <managed command> (sign in inside the interactive session, ...)`; `Authentication: pending` |
| `account`, offer accepted | The installed wrapper started `agy` under the guard in provider mode with `google-account` (`network profile=google-account`); the TUI showed the sign-in menu and was quit with two Ctrl+C without signing in; setup reported `verified (Antigravity account interactive sign-in session exited successfully; no model request tested)` |
| `shared` state | Setup saved an empty state directory and `~/.gemini`; the managed shell saw `ANTIGRAVITY_CONTAINER_CONFIG_DIR=$HOME/.gemini` and wrote to the host `~/.gemini` (mode `0700`) |

The accepted-offer status reports that the session exited, not a confirmed
sign-in; real sign-in remains an operator check. A raw PTY driver in the test
sends Ctrl+C without the trailing newline of the shared `pty_run`, which would
otherwise select the first menu entry.

### Final verification

| Check | Result |
| --- | --- |
| `bash -n`, ShellCheck | Passed, no findings |
| `--wrapper` | Passed: 63 tests |
| `--shared` (includes `test_reference_copy.py` and `test_alignment.py`) | Passed: 148 tests, 27 skipped (run by the modes) |
| `--setup` (shared `test_setup.py`, unchanged) | Passed: 65 tests |
| `--setup-runtime` | Passed: 5 tests (fresh provider with rerun, offline and failed update; unrestricted and relocation; shared state; Gemini transcript; account sign-in declined and accepted) |
| `--qualification` | Passed: 18 tests |
| `--network` | 21 tests: one run had a `test_agent_budgets_are_effective_and_lifetime_cleans_owned_proxy` failure (the lifetime notice missed by the known whole-second `SECONDS` granularity); two reruns of that test passed |
| default (unrestricted runtime suite) | Passed: 16 tests |
| `openspec validate add-container-setup --strict`, `git diff --check` | Valid, clean |

The shared setup notice refers to a "Residual exfiltration" section of
`docs/network-contract.md`; this repository now has it. Codex, OpenCode and Pi
lack that section (a documentation gap for Wave 4).

Operator-run authenticated checks remain pending until all Waves are complete.

## Account profile hosts (`add-daily-cloudcode-host`): 2026-11-11

### Operator sessions (google-account)

In both sessions the operator signed in with a Google account in provider mode,
and the banner showed the account e-mail. The eligibility check then failed with
`Bad Gateway`, which the relay returns for every policy denial. The client
reports one failure at a time, so the sanitized denial logs are the complete
evidence. They contained only `policy-denied` entries, plus a final
`transport-closed` entry.

1. **Session `session.EPGcuRaMkTsB`**, policy `antigravity-2026-11-10-v1`.
   Failure: `Post "https://daily-cloudcode-pa.googleapis.com/v1internal:loadCodeAssist"`.
2. **Session `session.9TeqMf00VuXH`**, policy `antigravity-2026-11-11-v1`, with
   `daily-cloudcode-pa` allowed. The banner also showed the selected model
   (`Gemini 4 Argon (Medium)`). Failure:
   `Get "https://www.googleapis.com/oauth2/v2/userinfo"`.

| Host | Denials (session 1 / 2) | Decision |
| --- | --- | --- |
| `daily-cloudcode-pa.googleapis.com:443` | 11 / allowed | Allowed (default Cloud Code URL) |
| `www.googleapis.com:443` | 1 / 3 | Allowed (user information; general API host that also serves Drive) |
| `aicode.googleapis.com:443` | 0 / 2 | Allowed |
| `www.gstatic.com:443` | 0 / 2 | Allowed |
| `play.googleapis.com:443` | 3 / 4 | Allowed under `google-account` only (telemetry) |

The operator approved every host denied in these sessions. Under `gemini-api`,
telemetry and all account hosts stay denied. The proxy logs denials only, so
the logs cannot show whether `cloudcode-pa.googleapis.com` was used.

### Offline binary scan (`agy` 1.5.3, `--network none`)

- `https://daily-cloudcode-pa.googleapis.com` is embedded as the default Cloud
  Code URL, next to the CLI flag help. `cloudcode-pa.googleapis.com` appears
  five times.
- Sandbox variants: `autopush-cloudcode-pa.sandbox.googleapis.com` and
  `preprod-daily-cloudcode-pa.sandbox.googleapis.com`. Both stay denied.
- Overrides: `CLOUD_CODE_URL`, `cloud_code_endpoint` and
  `ForceUseCloudCodeAPI`. The wrapper neither sets nor forwards them.
- `www.googleapis.com` paths: `oauth2/v2/userinfo`, `oauth2/v3/tokeninfo`, Drive.
- `https://aicode.googleapis.com` sits next to `to get entitlement` and
  `Making Gateway request to`, and the binary contains the
  `https://www.googleapis.com/auth/aicode` OAuth scope.
- `www.gstatic.com` is referenced as `www.gstatic.com/antigravity/web/...`
  (scripts of the embedded web pages).

### Test defect found

The controlled TLS binding test passed the `google-account` hosts separated by
spaces. The shared fixture reads one comma-separated argument, so only
`oauth2.googleapis.com` was checked from `add-network-egress` onward. Codex,
Claude, OpenCode and Pi already pass comma-separated hosts. The test now passes
a comma-separated list and asserts that the fixture reports every host.

### Test results

| Check | Result |
| --- | --- |
| `bash -n`, ShellCheck | Passed, no findings |
| `--network-policy` | Passed: 14 tests. `tested` values stay within the 120-character limit; the session details are kept here |
| `--shared` (includes the exact base-profile check in `test_agent_profile`) | Passed: 148 tests, 27 skipped (run by the modes) |
| `--wrapper` (help names all seven account hosts and the telemetry treatment) | Passed: 63 tests |
| `--network` | Passed: 21 tests. Under `controlled-google-account`, TLS binding is asserted for all seven hosts, and the updater, `generativelanguage` and both sandbox variants are denied. Under `controlled-gemini-api`, telemetry and every account host are denied |
| `--setup-runtime` (the provider notice lists all seven account hosts) | Passed: 5 tests |
| `openspec validate add-daily-cloudcode-host --strict`, `git diff --check` | Valid, clean |
| markdownlint | No new findings except MD013 (line length) |

### Operator authenticated test (after the change)

On 2026-11-11, after requalifying with policy `antigravity-2026-11-11-v2`, the
operator reported that their authenticated `google-account` test passed. The
report did not list the individual steps.

Still open:

- Gemini API-key requests under `gemini-api`.
- Whether `cloudcode-pa.googleapis.com`, `aicode.googleapis.com` and
  `www.gstatic.com` are needed. The proxy logs denials only, so a passing
  session cannot show that a host went unused.

## Adoption of `sandbox-ref-10`: 2026-11-11

Copied from `claude-container` tag `sandbox-ref-10` (commit `0f6585f`):

- `network/agent_profile.py`, `setup/common.py`, `setup/setup.py`;
- `tests/test_agent_profile.py`, `tests/test_setup.py`.

The `tests/test_reference_copy.py` manifest moved to the tag. Antigravity has
no shared directories, so the profile keeps the default
`native.private_shared_dirs: false`. A failed setup smoke launch now shows the
wrapper's sanitized stderr.

| Check | Result |
| --- | --- |
| `bash tests/run-runtime.sh --shared` | Passed: 149 tests, 27 skipped (run by the modes) |
| `bash tests/run-runtime.sh --setup` | Passed: 68 tests |
| `bash tests/run-runtime.sh --setup-runtime` | Passed: 5 tests |
| `bash tests/run-runtime.sh --wrapper` | Passed: 63 tests |

A first run of all wrappers' suites was interrupted by a host crash. Its
leftover test containers were removed before this run.

## Operator authenticated session: 2026-11-11

The operator ran an authenticated Antigravity session in provider mode with the
setup-default profile `google-account`. In the TUI, they asked the model to confirm
that it could use the harness tools and to report the sandbox's access limits.
The model did both, and the operator found the result correct.

The session ran on policy `antigravity-2026-11-11-v2`, after `add-daily-cloudcode-host` allowed the hosts that the first two sessions saw denied.

This covers an authenticated model request with tool use through the sandbox.
Token refresh, `/logout` and the `gemini-api` key checks remain pending. Full profile verification under the readiness checklist is not
claimed. The checklist also covers streaming and long-lived requests,
WebSockets, sign-in, token reuse and refresh, CA behavior and shell mode.

## Adoption of `sandbox-ref-12` and lab-host fixes (`adopt-lab-host-fixes`): 2026-11-12

Copied from `claude-container` tag `sandbox-ref-12` (commit `fd196c9`),
adopted directly from `sandbox-ref-10`:

- `network/.containerignore`, `network/README.md`, `network/agent_budgets.py`;
- `network/control.py`, `network/guard-build.Containerfile`, `network/guard.c`;
- `network/proxy.py`, `network/proxy_hardening.py`;
- `network/qualification_peer.py`, `network/qualification_probe.py`,
  `network/qualification_records.py`, `network/qualification_runtime.py`;
- `network/qualify.py`, `network/session.py`;
- `setup/setup.py`, `setup/smoke.py`;
- `tests/test_guard.py`, `tests/test_network_policy.py`,
  `tests/test_qualification.py`, `tests/test_session.py`, `tests/test_setup.py`.

The `tests/test_reference_copy.py` manifest moved to the tag.

Antigravity adaptations, equivalent to the other wrappers' ports:

- the delegation response accepts a Podman 5 `unix://` host socket report;
- each budget is requested only when its cgroup controller is delegated,
  with notices, and the inspection requires enforced budgets and no
  unenforced one;
- the `/run/secrets` and `/dev/shm` read-only masks;
- `--read-only-tmpfs=false` is removed;
- the `build-ca` secret is passed to the build;
- Debian packages are fetched over verified HTTPS;
- `/workspace` is created in the image.

Antigravity also passes the optional `build-ca` secret to the agy artifact
download (`curl --cacert`), keeping the SHA-512 check.

**PTY defect found and fixed.** The reference layout also mounts its own
`/dev` tmpfs and `--mount type=devpts,destination=/dev/pts`. That `devpts`
gets the kernel defaults `mode=600,ptmxmode=000`, so no pseudo-terminal can be
opened inside the session ("out of pty devices"). agy runs tool commands in a
PTY, and `test_actual_agy_tool_with_synthetic_gemini_api` failed: the tool
command never wrote its sentinel. Podman rejects `ptmxmode` as a `devpts`
mount option. Antigravity therefore leaves `/dev` to the engine, whose
`devpts` has `ptmxmode=666,mode=620`, and keeps only the `/dev/shm` mask. The
new runtime test `test_pseudo_terminals_and_device_masks` fails on the
previous layout and passes now.

The same defect exists in the Claude, Codex, OpenCode and Pi launchers. It is
latent there, because their tested tools do not open a PTY, and is fixed in
follow-up changes. Trade-off: on Podman 5, `/dev` is the engine's writable
tmpfs without the extra `noexec`. On Podman 4.9 it stays read-only.

| Check | Result |
| --- | --- |
| `python3 -m unittest discover -s tests` (disposable container, private executable tmpfs) | Passed: 350 tests, 72 skipped |
| `python3 -m unittest discover -s tests -p test_wrapper.py` | Passed: 69 tests, 1 skipped. New: socket URL and invalid `unix://` values, controller subsets, unverifiable lists, enforced or unenforced inspection, device masks without an explicit `/dev` or `devpts` in every mode, proxy mask and budgets, build secret with and without trust |
| `python3 -m unittest tests.test_image_pins` | Passed: 8 tests (transport, toolchain, workdir and artifact-download checks with mutations) |
| `bash tests/run-runtime.sh --shared` | Passed: 167 tests, 28 skipped |
| `bash tests/run-runtime.sh --setup` | Passed: 71 tests |
| `bash tests/run-runtime.sh --setup-runtime` | Passed: 5 tests |
| `bash tests/run-runtime.sh --qualification` | Passed: 27 tests |
| `bash tests/run-runtime.sh --guard` | Passed: 20 tests, 1 skipped (the 305-second idle check) |
| `bash tests/run-runtime.sh --network` | Passed: 21 tests, including `test_actual_agy_tool_with_synthetic_gemini_api`. It failed with the explicit `devpts` |
| `bash tests/run-runtime.sh` (`test_runtime.py`) | Passed: 17 tests, including `test_pseudo_terminals_and_device_masks` |
| Runtime image `localhost/antigravity-cli:adopt-ref-12` | Built with the wrapper's build arguments (`--no-cache`), image `132d6f14c7c5`. Debian sources `https://`, no bootstrap bundle or `/tmp/agy`, agy `1.5.3`, OpenSpec `1.16.0`. `/workspace` is in the exported layer (build time 17:34), unchanged by a `keep-id` start at 17:35 |
| `bash -n` on the launcher, entrypoint and test scripts; `git diff --check`; `openspec validate adopt-lab-host-fixes --strict` | Passed, clean, valid |
| Operator `--container-setup` and a session on this host, the Rocky Linux 9 lab host (Podman 5: terminal attach with the engine's `/dev`) and the newer WSL host, provider profile | Passed (operator-reported, 2026-11-12): setup completed on all three hosts, and the operator interacted with the model in an attached terminal session on each |

Every restricted installation must rebuild and rerun setup. The project is
not distributed, so the operator may clean existing state instead.

## Adoption of `sandbox-ref-17` and the toolchain library (`adopt-sandbox-ref-17`): 2026-11-14

Copied from `claude-container` tag `sandbox-ref-17` (commit `a23f155`),
adopted directly from `sandbox-ref-12`:
`network/agent_profile.py`, `network/control.py`,
`network/qualification_records.py`, `setup/common.py`,
`tests/test_alignment.py`, `tests/test_qualification.py`,
`setup/toolchains.py`, `tests/test_toolchains.py`.
The `tests/test_reference_copy.py` manifest moved to the tag.

A first apply of this change targeted `sandbox-ref-16` and was paused before
any commit. In the real-engine check, a toolchain that set
`DBUS_SESSION_BUS_ADDRESS` reached the session. On this host's engine
(Podman server 4.9.3), `--unsetenv` does not remove a value given with
`--env`. The reference fixed this in `sandbox-ref-17`:

- the bus variable is protected in every wrapper;
- a variable protected only by another wrapper's profile is left out of the
  session with a warning, instead of stopping every launch.

The uncommitted branch was discarded, and its wrapper-owned work was
reapplied as a patch on the regenerated branch.

Wrapper port of the reference toolchain library (claude-container
`add-toolchain-library`; Codex `adopt-sandbox-ref-14`, OpenCode and Pi
`adopt-sandbox-ref-16`):

- `--container-toolchain add|list|remove|verify`, dispatched before the
  network mode and accepted only as the first argument;
- `ANTIGRAVITY_CONTAINER_TOOLCHAINS`, parsed like the other boolean settings,
  and `ANTIGRAVITY_CONTAINER_TOOLCHAINS_DIR`;
- the library checked against the workspace (or worktree parent) and the one
  writable state directory (the dedicated or isolated home, or the shared
  `~/.gemini` or `ANTIGRAVITY_CONTAINER_CONFIG_DIR`) before any image or
  container operation. It is skipped for the qualification probe;
- the read-only `/toolchains` mount (`ro,nosuid,nodev`), with
  `--mount-target /toolchains` in restricted modes;
- default toolchain `PATH` entries appended after the image `PATH`, read from
  the session image's `.Config.Env`;
- the toolchain environment placed before `AGY_CLI_DISABLE_AUTO_UPDATE=true`,
  so the launcher's value wins.

The README has a "Toolchains" section. Its instruction line names `GEMINI.md`
or `AGENTS.md`: the `agy` binary of the current image contains both names,
and which files it loads was not verified without credentials. The example
recipes are linked in claude-container.

`tests/run-runtime.sh` mounts a private executable tmpfs at
`/sandbox-test-tmp` as `SANDBOX_TEST_TMPDIR`, and `tests/test_wrapper.py`
creates its fixtures there.

Fixture adaptations required by the new mount:

- `tests/test_wrapper.py`:
  - the setup sets a synthetic `HOME` below the base, so the default library
    never lands in the caller's real home;
  - an exposed home (unsafe-workspace override) stops on the library overlap,
    and passes with `ANTIGRAVITY_CONTAINER_TOOLCHAINS=0`;
  - the bare copy without the diagnostics filter has no `setup/`, so it runs
    with `ANTIGRAVITY_CONTAINER_TOOLCHAINS=0`;
  - the host-mount count is three (workspace, state home, library);
  - the restricted fixture installs `setup/common.py` and
    `setup/toolchains.py`;
- `tests/fake_podman.py` answers the image `.Config.Env` inspection;
- `tests/test_runtime.py`: each test gives the wrapper a private home on the
  native state root, because the runner's `HOME=/tmp` is world-writable and
  the library refuses it;
- `tests/test_network_runtime.py`: the installation gains `setup/common.py`
  and `setup/toolchains.py`.

| Check | Result |
| --- | --- |
| New `tests/test_wrapper.py` cases with the launcher of `main` | Failed as intended (dispatch, private creation and mount, unsafe library including the worktree parent and the three state modes, disabled mount, appended `PATH`, `AGY_CLI_DISABLE_AUTO_UPDATE` order, restricted `--mount-target`, home workspace overlap, mount count) |
| `python3 -m unittest tests.test_reference_copy tests.test_toolchains tests.test_alignment` (private tmpfs), including the agent-identifier scans and profile variables | Passed: 38 tests |
| `python3 -m unittest discover -s tests` (disposable container, private executable tmpfs) | Passed: 386 tests, 76 skipped (the runtime tests are opt-in) |
| `bash tests/run-runtime.sh --shared` | Passed: 168 tests, 28 skipped |
| `bash tests/run-runtime.sh --setup` | Passed: 71 tests |
| `bash tests/run-runtime.sh --setup-runtime` | Passed: 5 tests |
| `bash tests/run-runtime.sh --qualification` | Passed: 28 tests |
| `bash tests/run-runtime.sh --guard` | Passed: 20 tests, 1 skipped (the 305-second idle check) |
| `bash tests/run-runtime.sh --network` | Passed: 22 tests, including a toolchain added on the host during an offline session, usable without direct network |
| `bash tests/run-runtime.sh --wrapper` | Passed: 76 tests |
| `bash tests/run-runtime.sh` (`test_runtime.py`) | Passed: 20 tests, including archive and image sources, a failing check, the read-only mount, the image's `node` and `python3` kept first, `AGY_CLI_DISABLE_AUTO_UPDATE=true` kept against a toolchain, and the omitted mount |
| Timing-sensitive checks | `test_lifetime_argument_and_notice` (synthetic) and `test_session_lifetime_limit_and_early_exit` (real engine) each failed once during development: exit status 255 without the lifetime notice. Both are unchanged by this adoption; each passed three isolated reruns and the full runs above |
| Five-wrapper parity table | Identical to claude-container's (`sandbox-ref-17`) |
| Operator `--container-setup` on this host, the Rocky Linux 9 lab host and the newer WSL host, `java -version` with the Temurin 21 toolchain, and `--container-toolchain verify java21` | Passed (operator-reported, 2026-11-14): `main` pushed; setups and both Temurin 21 checks passed |

Runtime image: `localhost/antigravity-cli:setup-cf551a6ade444811a7d732156d5aa0c0`
as `ANTIGRAVITY_CONTAINER_IMAGE`. Qualification digests the launcher and
`setup/toolchains.py`, so restricted installations rerun `--container-setup`.

## Adoption of `sandbox-ref-18`: 2026-11-15

Copied from `claude-container` tag `sandbox-ref-18` (commit `958465b`):
`network/agent_profile.py`, `setup/common.py`, `setup/toolchains.py`,
`tests/test_agent_profile.py`, `tests/test_alignment.py`, `tests/test_setup.py`,
`tests/test_toolchains.py`.
The `tests/test_reference_copy.py` manifest moved to the tag.

`sandbox-ref-18` adds the optional profile field `native.protected_env`, runs
the toolchain check in `/`, refuses an isolated state directory that overlaps
the workspace on managed launches, and makes the alignment test check the
launcher's code and its help text separately. The shared tests passed
without adapting an Antigravity fixture.

Antigravity changes, from the cross-wrapper review of 2026-11-14:

- **Agent variables:** `agent/profile.json` declares `AGY_`, `ANTIGRAVITY_`,
  `GEMINI_` and `GOOGLE_API_KEY`. A default toolchain could previously set
  `GEMINI_BASE_URL` or other `AGY_` controls in Antigravity sessions;
  `launch-env` now leaves them out with a warning, and `add` rejects them.
  `AGY_CLI_DISABLE_AUTO_UPDATE` is now dropped from the toolchain
  environment instead of only being overridden later, so
  `test_antigravity_settings_win_over_toolchain_variables` in
  `tests/test_wrapper.py` expects the toolchain value to be absent with one
  warning, and its `tests/test_runtime.py` counterpart expects `add` to
  reject the recipe and the session to keep `true`.
- **Name collisions (M2):** after a failed create without an ID, an existing
  container with the candidate name is a collision only when its session
  label differs. This session's own container is reported as the creation
  failure and removed in cleanup, instead of being left behind while the
  wrapper tried the next name.
- **Label recovery (M2):** when creation was interrupted or failed without a
  published ID, cleanup looks up the session label (`ps --all --no-trunc
  --filter label=…`), confirms exactly one ID by inspecting its label, and
  removes it. A failed lookup, several IDs or an unconfirmed label keep the
  "creation outcome unresolved" report.
- **Client wait:** `wait_for_client_until` polls `child_running` instead of
  `kill -0`, as Codex and Pi do.

`tests/fake_podman.py` now answers the session-label lookup and label
inspection. The new tests (`test_toolchain_cannot_set_agent_variables`,
`test_owned_name_is_not_a_collision`,
`test_interrupted_creation_is_recovered_by_label`) fail on `main` and pass on
the branch.

| Check | Result |
| --- | --- |
| `shellcheck antigravity-container.sh` | Same warning as on `main` (SC2054) |
| `python3 -m unittest discover -s tests` (disposable container, private executable tmpfs) | Passed: 393 tests, 77 skipped |
| `bash tests/run-runtime.sh --shared` | Passed: 169 tests, 28 skipped |
| `bash tests/run-runtime.sh --setup` | Passed: 72 tests |
| `bash tests/run-runtime.sh --setup-runtime` | Passed: 5 tests |
| `bash tests/run-runtime.sh --qualification` (not in the tool's checklist; shared `setup/` modules are qualified code) | Passed: 28 tests |
| `bash tests/run-runtime.sh --wrapper` | Passed: 79 tests (after adapting the settings test) |
| `bash tests/run-runtime.sh` (`test_runtime.py`) | Passed: 20 tests (after adapting the settings test) |
| Five-wrapper parity table | Identical to claude-container's (`sandbox-ref-18`) |
| Operator `--container-setup` on this host, the Rocky Linux 9 lab host and the newer WSL host | Passed (2026-11-15, reported by the operator after the push) |

Runtime image: setup image `0c215fe6ecee`
(`localhost/antigravity-cli:setup-cf551a6a…`), tagged
`localhost/antigravity-cli:latest` only for the runs and untagged by name
afterwards. Shared qualified code changes, so restricted installations rerun
`--container-setup`.

## Adoption of `sandbox-ref-20`: 2026-11-16

`sandbox-container` is now the reference (it replaced `claude-container`).
Copied from `sandbox-container` tag `sandbox-ref-20` (commit `d4fd4ca`) with
`tools/propagate.py`: `network/README.md`, `network/agent_profile.py`,
`network/policy.py`, `network/qualification_records.py`, `network/qualify.py`,
`network/session.py`, `setup/common.py`, `setup/setup.py`, `setup/toolchains.py`,
`tests/sandbox_profile.py`, `tests/test_agent_profile.py`, `tests/test_alignment.py`,
`tests/test_guard.py`, `tests/test_qualification.py`, `tests/test_session.py`,
`tests/test_setup.py` and the fixture profiles in `tests/fixtures/`. The
`tests/test_reference_copy.py` manifest moved to the tag and names
`sandbox-container` as its sibling. Per-agent: `tests/test_setup_wrapper.py`
(copied from Claude), the lifetime notice measured with a monotonic clock
(`/proc/uptime`) from just before container creation plus a boundary test,
documents pointing at `sandbox-container`, parity table fixed by hand.

The first full run used the `EPOCHREALTIME` launcher: the default mode failed
`test_session_lifetime_limit_and_early_exit` (real 3 s expiry, status 255, no
notice), 2 of 10 isolated reruns failed the same way. WSL2 steps the wall clock
backwards (1.84 s measured), so the launcher now uses `/proc/uptime`; with it the
test passed 10 of 10 isolated runs, and the modes that run the launcher were
rerun.

Runtime image: `localhost/antigravity-cli:setup-9a4baafd86354976a2f08d429d70b0de`;
WSL2 6.6.87.2, Podman 4.9.3.

| Check | Result |
| --- | --- |
| `python3 -m unittest discover -s tests` (disposable container, private executable tmpfs) | Passed: 411 tests, 75 skipped |
| `bash tests/run-runtime.sh --setup` | Passed: 66 tests |
| `bash tests/run-runtime.sh --setup-runtime` | Passed: 5 tests |
| `bash tests/run-runtime.sh --qualification` | Passed: 28 tests |
| `bash tests/run-runtime.sh --guard` | Passed: 20 tests, 1 skipped |
| `bash tests/run-runtime.sh --network` | Passed: 22 tests (rerun with the monotonic launcher) |
| `bash tests/run-runtime.sh --network-policy` | Passed: 15 tests |
| `bash tests/run-runtime.sh --network-feasibility` | Passed: 1 test |
| `bash tests/run-runtime.sh --wrapper` | Passed: 80 tests (rerun with the monotonic launcher) |
| `bash tests/run-runtime.sh` (`test_runtime.py`) | Passed: 20 tests (rerun with the monotonic launcher) |
| `git diff --check`, `bash -n antigravity-container.sh` | Passed |
| Operator `--container-setup` on the three hosts (`sandbox-ref-21`) | Passed (operator, 2026-11-16) |

## Adoption of `sandbox-ref-21`: 2026-11-16

Copied from `sandbox-container` tag `sandbox-ref-21` (commit `4b25eae`) with
`tools/propagate.py`: `tests/sandbox_profile.py`, `tests/test_guard.py`. The
`tests/test_reference_copy.py` manifest moved to the tag; parity table fixed by
hand. The shared guard runtime test now mounts the image's own native home
(`AGENT_HOME`) instead of the fixture profile's home.

Runtime image: `localhost/antigravity-cli:setup-9a4baafd86354976a2f08d429d70b0de`; WSL2 6.6.87.2, Podman 4.9.3.

| Check | Result |
| --- | --- |
| `python3 -m unittest discover -s tests` (disposable container, private executable tmpfs) | Passed: 411 tests, 75 skipped |
| `bash tests/run-runtime.sh --guard` | Passed: 20 tests, 1 skipped |
| `git diff --check` | Passed |
| Operator `--container-setup` on the three hosts (`sandbox-ref-21`) | Passed (operator, 2026-11-16) |

Only shared test files changed: installations need no new setup for this tag.

## Adoption of `sandbox-ref-24`: 2026-11-17

Change `adopt-sandbox-ref-24`. Copied with `tools/propagate.py` from
`sandbox-container` tag `sandbox-ref-24` (commit `dd5d82e`), straight from
`sandbox-ref-21`: `launcher/core.sh`, `tests/fake_podman.py` (replacing
Antigravity's own fake engine), `tests/fixtures/agent/launcher.sh`,
`tests/fixtures/shell-agent/launcher.sh`, `tests/test_launcher.py`,
`network/README.md`, `network/agent_profile.py`, `network/control.py`,
`network/qualification_records.py`, `network/qualify.py`, `setup/common.py`,
`setup/launch.py`, `setup/setup.py`, `tests/fixtures/agent/profile.json`,
`tests/sandbox_profile.py`, `tests/test_agent_profile.py`,
`tests/test_alignment.py`, `tests/test_network_policy.py`,
`tests/test_qualification.py`, `tests/test_setup.py`. The
`tests/test_reference_copy.py` manifest moved to the tag, with `launcher/` as a
closed shared directory; the parity table was fixed by hand.

- **Launcher:** `antigravity-container.sh` is the reference's thin entry script;
  `agent/launcher.sh` holds Antigravity's profile values,
  `AGENT_EXEC=/usr/local/bin/antigravity-entrypoint`, `AGENT_EXEC_TMP=1`,
  `AGENT_INSTALL_FILES=(container-entrypoint.sh)`, `AGENT_CREDENTIALS`
  (`gemini-api` with `GEMINI_API_KEY`, `google-account` without),
  `AGY_CLI_DISABLE_AUTO_UPDATE=true` as a fixed and reserved setting, the removal
  of `DBUS_SESSION_BUS_ADDRESS`, and two hooks: `agent_approval_bypass`
  (`--dangerously-skip-permissions`) and `agent_help`. `agent/profile.json`
  declares `native.exec` and `native.exec_tmp: true`.
- **State (U4):** shared `~/.gemini` is the default; the former default home
  `~/.local/share/antigravity-container/home` is used only when named in
  `ANTIGRAVITY_CONTAINER_STATE_DIR`.
- **Credentials:** offline sessions forward `GEMINI_API_KEY` only when
  `ANTIGRAVITY_CONTAINER_ENV_VARS` lists it, as the contract's reserved-name rule
  (M5, U13) allows; the change's deltas say so.
- **Temporary storage:** `/tmp` and the shared-state home are executable 512 MiB
  tmpfs mounts, `/var/tmp` and `/run` are `noexec`, and `/run` is not writable by
  the session user (L7, as for Codex).

Old tests gate (design decision 4): the `sandbox-ref-21` `tests/test_wrapper.py`
(80 cases) ran with its saved fake engine against the new entry script and core,
with only its harness adapted (the fake answers the `build-inputs-hash` label;
synthetic installations copy the core, the agent part, the relay inputs and the
policy; tmpfs options and removal arguments compare as sets; the old internal
`error` file is optional; the mount helper expects the classified `/run`
change). First run: 29 failing cases; after the harness adaptations: 23 failing
cases, each classified below. No lost behavior: three candidates were classified
as visible changes by the user (2026-11-17).

| Old case | Outcome | Maps to |
| --- | --- | --- |
| `test_application_status_survives_cleanup_failure` (removal failed or stalled) | visible change | wording: "cleanup rm failed or timed out" (U9 cleanup report); status preserved |
| `test_build_location_refresh_and_missing_image` | visible change | U8: an explicit build keeps the layer cache |
| `test_complete_socket_response_required` (`true /`, `true unix:///`) | visible change (user, 2026-11-17) | the core accepts a reported host socket path `/` and mounts the host root read/write at `/run/podman/podman.sock` |
| `test_creation_signal_ownership_races` (intermittent, mode=after) | visible change | U9: immediate shutdown terminates the create client; the CID may not be published |
| `test_explicit_temporary_mount_arguments` | visible change | L7: `/run` without mode 1777 (user, 2026-11-17, Codex) |
| `test_help_documents_hardening` | visible change | help text from the core |
| `test_help_documents_modes_migration_and_provider_limits` | visible change | U1: no migration text; hosts printed from the policy |
| `test_interrupted_creation_is_recovered_by_label` | visible change | wording of the core's cleanup reports |
| `test_key_forwarded_by_name_without_value_in_argv` | visible change | U10: unrestricted sessions forward no key unless listed |
| `test_missing_mode_stops_before_engine` | visible change | U1 provider default and its setup message |
| `test_mode_state_and_delegation_rejections_precede_engine` (provider settings, offline/provider + Podman) | visible change | phase 1-2 union: setup guidance before mode-specific settings |
| `test_mode_state_and_delegation_rejections_precede_engine` (STATE_DIR + CONFIG_DIR) | visible change | U4: the conflict message names both variables |
| `test_mode_state_and_delegation_rejections_precede_engine` (CONFIG_DIR = workspace parent) | visible change (user, 2026-11-17) | the core checks workspace overlap only for STATE_DIR, not for the configuration directory |
| `test_offline_order_arguments_and_forwarding` | visible change | the qualification check follows the name listing |
| `test_private_cid_ownership_and_collision_errors` | visible change | the core requires the create stdout ID to be valid and equal to the CID record; the created container is still removed |
| `test_proxy_image_acquisition_requires_maintenance_and_digest` (`--container-build` alone) | visible change | U16: build-only skips restricted preparation |
| `test_qualification_entry_points` | visible change | U4: no dedicated home default |
| `test_restricted_credentials_match_the_agent_profile` | visible change | source inspection of the old launcher; AGENT_CREDENTIALS (U10) |
| `test_setup_entry_point_is_dedicated_and_help_takes_precedence` | visible change | help text from the core |
| `test_shell_does_not_receive_yolo_or_cli_arguments` | visible change | U14: shell receives its arguments; still no bypass |
| `test_state_choices_and_configuration_directory` | visible change | U4: shared state by default |
| `test_state_preflight_failures_before_images` (pwd failure) | visible change (user, 2026-11-17) | the core exits 23 with no message when the state path cannot be resolved |
| `test_stubborn_sessions_and_control_failures_are_bounded` | visible change | U9 rewrite; wording |
| `test_timeout_prerequisite_without_help_side_effects` | visible change | wording ("GNU timeout is required") |
| `test_unrestricted_keeps_forwarding_without_bus` | visible change | U10 (DBus removal covered by the rewritten wrapper test) |

The other "to verify at adoption" cases passed against the core. The hook
cases `test_four_independent_permission_combinations` and
`test_antigravity_settings_win_over_toolchain_variables` passed and are
rewritten in the reduced `tests/test_wrapper.py`.

Environment: WSL2 6.6.87.2, Podman server 4.9.3 (client 4.3.1); image rebuilt
through the build-only path: `localhost/antigravity-cli:latest` `e263b4d334c2`,
`build-inputs-hash`
`d8e79c17c34f876d57866f6dcffce091f360c33d2009d4a447ef126416a514ea`; guard
toolchain tagged from the setup image of this host.

| Check | Result |
| --- | --- |
| `--container-build` alone (real engine, maintenance) | Passed: built, labeled, no session container |
| `python3 -m unittest tests.test_alignment tests.test_agent_profile tests.test_launcher` (disposable container) | Passed: 144 tests, 1 skipped |
| `python3 -m unittest discover -s tests` (disposable container, private executable tmpfs) | Passed: 457 tests, 77 skipped |
| `bash tests/run-runtime.sh --wrapper` | Passed: 119 tests (`test_launcher.py`, `test_wrapper.py`) |
| `bash tests/run-runtime.sh --shared` | Passed: 295 tests, 29 skipped |
| `bash tests/run-runtime.sh --setup` | Passed: 67 tests |
| `bash tests/run-runtime.sh --setup-runtime` | Passed: 5 tests |
| `bash tests/run-runtime.sh --qualification` | Passed: 29 tests |
| `bash tests/run-runtime.sh --network` | Passed: 22 tests |
| `bash tests/run-runtime.sh --guard` | Passed: 20 tests, 1 skipped |
| `bash tests/run-runtime.sh` (`test_runtime.py`) | Passed: 21 tests |
| `git diff --check`, `bash -n` on the entry script, core and agent part | Passed |
| Operator `--container-setup` on this host, the Rocky Linux 9 lab host and the newer WSL host | Passed (operator, 2026-11-17) |

The installed and qualified code changes (entry script, core, agent part,
profile): installations rerun `--container-setup`.

## Adoption of `sandbox-ref-25`: 2026-11-18

Change `adopt-sandbox-ref-25`. Copied from `sandbox-container` tag `sandbox-ref-25`
(commit `6bed770`): `launcher/core.sh`, `setup/setup.py`, `tests/test_launcher.py`,
`tests/test_setup.py`. The `tests/test_reference_copy.py` manifest moved to the
tag; the parity rows were checked by hand.

With delegation enabled, the launcher and guided setup now refuse a reported host
socket path made only of slashes, and one that exists in the wrapper's namespace
as a non-socket (change `verify-delegated-socket-path` in `sandbox-container`). A
path the wrapper cannot see is still accepted as the remapped socket of a
containerized wrapper. No Antigravity file changed; the Antigravity tests ran
unchanged.

The old case `test_complete_socket_response_required` (`true /`, `true unix:///`),
recorded as a visible change in the `sandbox-ref-24` adoption, is now covered by
the shared case `test_reported_host_socket_must_be_a_socket_when_visible`: a
slash-only reported path fails before image operations and the host root is never
mounted.

Environment: WSL2 6.6.87.2, Podman server 4.9.3; image `localhost/antigravity-cli:latest`
`e263b4d334c2`, rebuilt through the build-only path (`build-inputs-hash`
`d8e79c17c34f876d57866f6dcffce091f360c33d2009d4a447ef126416a514ea`, unchanged).

| Check | Result |
| --- | --- |
| `python3 -m unittest tests.test_reference_copy tests.test_alignment` (host Python, siblings present) | Passed: 22 tests, no skips |
| `python3 -m unittest discover -s tests` (disposable container, private executable tmpfs) | Passed: 458 tests, 77 skipped |
| `bash tests/run-runtime.sh --wrapper` | Passed: 120 tests |
| `bash tests/run-runtime.sh --setup` | Passed: 67 tests |
| `bash tests/run-runtime.sh --setup-runtime` | Passed: 5 tests |
| `bash tests/run-runtime.sh` (`test_runtime.py`) | Passed: 21 tests |
| `git diff --check` | Passed |
| Operator `--container-setup` on this host, the Rocky Linux 9 lab host and the newer WSL host | Passed (operator, 2026-11-18) |

The installed launcher core and setup change: installations rerun `--container-setup`.

## OpenSpec 2.0.0 image pin (2026-11-18)

For `pin-openspec-2-0-0`, OpenSpec 2.0.0 was the newest stable release at least
72 hours old on 2026-11-18. The `agy` pin stays at 1.5.3 because the 1.5.11
release had not met that age threshold. Both architecture-specific artifact
URLs and SHA-512 pins, the tested policy version, and the base digest
`sha256:4b150b48b4116e2a22f2c39cc27025fbf4f153e2078fd3b14d159fdb5c7279da`
remain unchanged. The maintenance build verified the `agy` artifact checksum
and fetched Debian packages over HTTPS.

| Runtime image | Image ID | `agy --version` | `openspec --version` |
| --- | --- | --- | --- |
| Before | `e263b4d334c255b7d5fa046004ce351c92c6109cb645212377ec90603272f6e7` | `1.5.3` | `1.16.0` |
| After | `d7ebc9194ee1e9b2b408f09fa2e168b728050193b49d1b3c5d2fccc984be7801` | `1.5.3` | `2.0.0` |

Validation used WSL2 6.6.87.2 x86_64, Podman client 4.3.1, and the rootless
Podman 4.9.3 server through its same-host Unix socket. The updated runtime
image has build-inputs hash
`e28d7babf30d1121b98f3d49ae1ec14e422b2ae1434af96c05d69746676f4e49`.
The `agy` binary checksum and Debian package inventory matched between the two
images.

The reference ShellCheck runner reported the same 97 findings before and
after the change. The 26 in `agent/launcher.sh` comprise one SC2148 and 25
SC2034 findings. The remaining findings are in the shared
launcher core (14) and the agent and shell fixtures (32 and 25).

On a disposable, locally qualified offline installation, OpenSpec 2.0.0
initialized a temporary project with `--tools none`, created a change, passed
`openspec validate --all --strict --json`, and listed the change. The temporary
change used `skip_specs: true`. `agy --version` returned 1.5.3 under the same
guard (`abi3-seccomp-mux-v1`). The image smoke script passed in unrestricted
shell mode with synthetic state, exercising the image before the offline
launcher mounts its guard.

| Check | Result |
| --- | --- |
| `python3 -m unittest discover -s tests -p test_image_pins.py` | Passed all 8 tests before and after the pin change |
| Host `tests.test_reference_copy` and `tests.test_alignment` | Passed all 22 tests with the reference checkout available |
| Credential-free unit discovery | Passed, 458 cases with 77 skips |
| `bash tests/run-runtime.sh` | Passed all 21 tests |
| `bash tests/run-runtime.sh --wrapper` | Passed all 120 tests |
| `bash tests/run-runtime.sh --shared` | Passed, 296 cases with 29 skips |
| `bash tests/run-runtime.sh --setup` | Passed all 67 tests |
| `bash tests/run-runtime.sh --setup-runtime` | Passed all 5 tests in a serial rerun |
| `bash tests/run-runtime.sh --network-feasibility` | Passed |
| `bash tests/run-runtime.sh --network-policy` | Passed all 15 tests |
| `bash tests/run-runtime.sh --network` | Passed all 22 tests, including the `agy` TUI and the synthetic Gemini tool call |
| `bash tests/run-runtime.sh --mux` | Passed all 26 tests |
| `bash tests/run-runtime.sh --qualification` | Passed all 29 tests |
| `bash tests/run-runtime.sh --guard` | Passed, 20 cases with the idle case run separately |
| `bash tests/run-runtime.sh --guard-idle` | Passed the real 305-second idle and resume case |
| `--container-qualify` after all runner modes | Disposable offline installation returned `locally-qualified` with the new image ID |
| `git diff --check` | Passed |
| `openspec validate pin-openspec-2-0-0 --strict` | Passed |

The first `--setup-runtime` run overlapped other Podman suites. The first
provider setup failed qualification after a race for the container name
`project-0`. The entire setup suite passed when rerun on its own.

## Adoption of `sandbox-ref-28`: 2026-11-22

Change `adopt-sandbox-ref-28`, from `sandbox-ref-25` directly. It takes in
`sandbox-ref-26`, `sandbox-ref-27` and `sandbox-ref-28`:
- the process rlimit fallback and systemd-only cgroup delegation;
- the shared launcher files passing ShellCheck;
- Windows support on a Podman machine;
- the Windows setup guidance for agent wrappers.

Copied from `sandbox-container` tag `sandbox-ref-28` (commit `ba1ef14`):
- updated: `launcher/core.sh`, `network/README.md`, `network/agent_budgets.py`,
  `network/control.py`, `network/guard.c`, `network/proxy_hardening.py`,
  `network/qualification_probe.py`, `network/qualification_records.py`,
  `network/session.py`, `setup/common.py`, `setup/launch.py`, `setup/setup.py`,
  `setup/smoke.py`, `tests/fake_podman.py`, both fixture `launcher.sh`,
  `tests/test_alignment.py`, `tests/test_guard.py`, `tests/test_launcher.py`,
  `tests/test_qualification.py`, `tests/test_session.py` and
  `tests/test_setup.py`;
- added: the five `launcher/windows/` files, `tests/test_windows_bootstrap.py`,
  `tests/test_windows_enter.py` and `tests/windows/shim_tests.ps1`.

The `tests/test_reference_copy.py` manifest moved to the tag. The tool also
rewrote the OpenCode and Pi parity rows, which stay on `sandbox-ref-25`; they
were restored by hand.

By hand, as `docs/propagation.md` says:
- `antigravity-container.ps1` is a byte-for-byte copy of
  `sandbox-container.ps1`;
- `.gitattributes` was copied. The LF rewrite changed nothing: every tracked
  file was already LF in the index and the working tree;
- `agent/launcher.sh` gained the ShellCheck header of the reference agent part,
  which clears its 26 findings (25 `SC2034`, 1 `SC2148`).

Antigravity's own tests changed where the shared behavior did, as in Claude
and Codex:
- `tests/test_setup_wrapper.py` is the Claude and Codex file, byte for byte:
  the files were identical before. It adds a failing `systemctl`, the budget
  plan with the rlimit fallback and `cgroupfs`, and the case for setup without
  a launch service;
- `tests/test_runtime.py`: the budget checks follow the delegated controllers
  and the process mechanism, and the process probe uses a budget of 128 with
  200 children.

`test_build_context_allows_only_required_inputs` also changed, by the
operator's decision. It copied its inputs with `shutil.copyfile`, which drops
the entrypoint's executable bit, then required `test -x` in the image. On this
runner it failed on `main` too, with the old and the rebuilt image, so the tag
did not cause it; it had passed on 2026-11-18 on another host. It now copies
with `shutil.copy2`, which keeps the mode.

The README, `docs/setup.md` and `AGENTS.md` cover:
- the Windows entry for Antigravity, with the sign-in inside an interactive
  `agy` session, `$env:GEMINI_API_KEY` and `modelProvider`;
- the installer;
- host CA trust on Windows;
- the Windows limits, including Bitdefender and `agy`'s internal sandbox, not
  measured in the machine;
- the `cgroupfs` budgets, the rlimit fallback and the guard as init;
- the setup changes.

**This runner.** WSL2 `6.18.58.1-microsoft-standard-WSL2`, Podman server
4.9.3, the `systemd` cgroup manager and controllers `[cpu memory pids]`.
- The engine had no `localhost/antigravity-cli:latest`. Its two `setup-*` tags
  of image `22fa19363fe8` predate the OpenSpec 2.0.0 pin (`build-inputs-hash`
  `d8e79c17...`, inputs `e28d7bab...`). The adoption changes no build input.
- `localhost/antigravity-cli:latest` `c8eafdb59869` was rebuilt with
  `--container-build`, `build-inputs-hash` `e28d7bab...`, `agy` 1.5.3 and
  OpenSpec 2.0.0. The runner's network intercepts TLS, so the build used host
  CA trust with the session's CA bundle as the build secret.
- For the guard toolchain,
  `localhost/antigravity-guard-toolchain:setup-8bb44eb5e9604540bb1b2290d99b688e`
  was also tagged `localhost/antigravity-guard-toolchain:development`, the name
  that `--guard`, `--qualification` and `--network` use.

| Check | Result |
| --- | --- |
| `python3 -m unittest tests.test_reference_copy tests.test_alignment` (host Python, siblings present) | Passed: 26 tests, no skips |
| `bash tools/shellcheck.sh ../antigravity-container`, `bash tools/powershell.sh ../antigravity-container` (from `sandbox-container`) | Passed: no finding, 62 shim cases |
| `python3 -m unittest discover -s tests` (disposable container, private executable tmpfs) | Passed: 513 tests, 85 skipped. A first run, while other Podman work loaded the computer, failed five boundary attempts of the timing-sensitive shared `test_lifetime_notice_preserves_status`, which passed in `--wrapper`; the rerun on its own passed |
| `bash tests/run-runtime.sh --wrapper` | Passed: 124 tests, 1 skipped |
| `bash tests/run-runtime.sh --shared` | Passed: 311 tests, 35 skipped |
| `bash tests/run-runtime.sh --setup` | Passed: 88 tests |
| `bash tests/run-runtime.sh --setup-runtime` | Passed: 5 tests |
| `bash tests/run-runtime.sh --qualification` | Passed: 31 tests |
| `bash tests/run-runtime.sh --guard` | Passed: 25 tests, 1 skipped (`--guard-idle`) |
| `bash tests/run-runtime.sh --network` | Passed: 22 tests, including the `agy` TUI and the synthetic Gemini tool call |
| `bash tests/run-runtime.sh` (`test_runtime.py`) | Passed: 21 tests, including the budget checks above and the build-context test with the fix above |
| `git diff --check` | Passed |

**Windows** (operator, 2026-11-22 and 2026-11-23). Windows WSL 3.0.5.0, kernel
6.18.58.1-1, Landlock ABI 7. The Podman Desktop machine
`podman-machine-default` uses the `cgroupfs` manager, with Ubuntu running. The
checkouts were snapshots of this branch and of `sandbox-container` in
`C:\Work`.

| Step | Result |
| --- | --- |
| Setup from `antigravity-container.ps1`: provider networking with the `account` method, shared state, host CA trust with `/etc/ssl/certs/ca-certificates.crt`, permission bypass on, images refreshed, sign-in postponed | The plan printed `enforced agent budgets: none`, the `cgroupfs` notices and the process rlimit for the agent (512) and the proxy (128). Images prepared in the machine, `Sandbox qualification: locally-qualified`, `Sandbox: ready`. The next step read `Next authentication action: antigravity-container.ps1 (sign in inside the interactive session, or reuse your selected existing account state).`, with no distribution path |
| Sign-in from a project folder | The machine's `~/.gemini` already held a sign-in from an earlier setup. After `/logout`, a new `antigravity-container.ps1` session signed in again through Google's URL and code, with the URL opened in a Windows browser (confirmed by the operator; the TUI screens are not in the copied window text) |
| An `agy` session with tool use | Provider session with `google-account`, `agy` 1.5.3. `agy` ran `find` on the project and read its file, then ended with Ctrl+C; `$LASTEXITCODE` 0. `podman ps -a` then listed no container of the session |
| Token reuse | A second session started signed in and answered `Say hello`; `$LASTEXITCODE` 0 |
| `windows-validate.ps1 -Checkout C:\Work\antigravity-container -Install -StopMachine`, Windows PowerShell 5.1 | 55 passed, 0 failed, 1 skipped (restricted mode without a prepared installation, because setup saved provider). Installer, user `PATH`, uninstall, stopped machine, a distribution started by WSL alone, the restart with Podman, "Offline qualification", "Offline session", "Redirected input" and "One engine for sessions and the machine" passed |
| The same without `-Install -StopMachine`, PowerShell 7.7.0 | 43 passed, 0 failed, 3 skipped |
| `gemini` method with a dummy key | Setup said `Set $env:GEMINI_API_KEY = '...' in PowerShell before antigravity-container.ps1`. The provider session used `gemini-api`; `--container-shell -c 'echo "$GEMINI_API_KEY"'` printed the value. `antigravity-container.ps1 -p 'Say hello' --print-timeout 60s --settings '{"modelProvider":"gemini"}'` reached `generativelanguage.googleapis.com`, which answered `API_KEY_INVALID` (HTTP 400): the JSON argument crossed PowerShell intact, and the proxy and the CA trust worked. A real-key model request is unavailable. Setup then returned to the `account` method |

Notes:

- **Denied hosts in provider sessions.** With `google-account`, `agy` fetches
  the account picture from `lh3.googleusercontent.com`; with `gemini-api` it
  tries `play.googleapis.com`. The proxy refuses both (`policy-denied`), as the
  profiles require. The sessions are unaffected.
- **The `transport-closed` diagnostic.** At session end, the
  `recent protected egress diagnostics` line with `transport-closed` is the
  behavior already recorded on Linux.
- **A leftover qualification probe.** `podman ps -a` in the machine listed a
  container in the `Created` state, `nice_perlman`, from image
  `localhost/antigravity-cli:setup-1d2b933d03744fb88d0bee2f6a0d732c`, running
  `python3 -I -c` with the setup's security probe (`ipv6_state`). It comes
  from an earlier Antigravity setup in the machine, whose candidate tag
  remained, and it was there before the sessions of this run. It is not a
  session container; `podman rm` removes it.
- **A shared setup prompt prints its fallback text letter by letter.** The
  state-mode prompt reads `shared n, o,  , o, t, h, e, r configuration`, as
  recorded for Codex. It is cosmetic and is left to a reference fix.
- **The machine keeps the method of the last setup.** The operator reruns
  setup to return to the `account` method.

The installed launcher core, setup and guard change, so installations rerun
`--container-setup`.


## 2026-12-07 — Update shared `node:22-bookworm-slim` base digest

- **Change:** `update-node-22-bookworm-slim-base` (workspace root OpenSpec change)
- **Base image:** updated `Containerfile` `FROM` from `docker.io/library/node:22-bookworm-slim@sha256:4b150b48b4116e2a22f2c39cc27025fbf4f153e2078fd3b14d159fdb5c7279da` (Node.js 22.23.4) to `docker.io/library/node:22-bookworm-slim@sha256:be979e5523c76fa4d5ca4ebd3099078f220aa47ec39c48ad5b5df9314debd6eb` (Node.js 22.23.5, multi-arch `linux/amd64` + `linux/arm64`, created `2026-11-24`). `AGY_VERSION=1.5.3`, `OPENSPEC_VERSION=2.3.0`, and all shared `hull-core` files remain unchanged.
- **Checks executed:** `python3 -B -m unittest tests.test_image_pins tests.test_alignment tests.test_reference_copy` — **36/36 OK** (0 skipped, 0 failures).
- **Host build & runtime verification:** Operator rebuilt all Hull images on the host with the new base digest; active container runtime verified `node --version` = `v22.23.5` and `openspec --version` = `2.3.0`.


## 2026-12-07 — Upgrade `agy` CLI to `1.5.25`

- **Change:** `upgrade-agy-1-5-25`
- **Artifacts pinned:** `AGY_VERSION=1.5.25` (`1.5.25-4542227695927296`), verified official Linux `amd64` and `arm64` archives and SHA-512 checksums from `manifests/linux_amd64.json` and `manifests/linux_arm64.json` (`antigravity --version` = `1.5.25`, archive member `['antigravity']`).
- **Policy & static inventory:** updated `agent/policies/default.json` to `revision: "antigravity-2026-12-07-v1"`, `source_date: "2026-12-07"`, `tested.cli: "1.5.25 ..."`. Static binary comparison confirmed `AGY_CLI_DISABLE_AUTO_UPDATE` and all 7 `google-account` + `generativelanguage.googleapis.com` (`gemini-api`) endpoints remain unchanged; newly visible Google Workspace/Cloud API strings remain excluded.
- **Tests & docs:** updated `tests/test_network_runtime.py` to parse `AGY_VERSION` from `Containerfile`, updated `docs/network-contract.md` and `CHANGELOG.md`.
- **Checks executed:**
  - `python3 -B -m unittest tests.test_image_pins tests.test_network_policy tests.test_agent_profile tests.test_alignment tests.test_reference_copy` — **78 tests, 0 failures, 0 errors** (76 passed, 2 skipped for native protected ancestors).
  - `python3 -B -m py_compile tests/test_network_runtime.py`, `git grep "1\.5\.3" tests/` (0 matches), `../hull-core/tools/render_docs.py --target . --tag hull-ref-5 --check`, `git diff --check`, `openspec validate upgrade-agy-1-5-25 --strict` — **all PASS**.
- **Host build & live smoke test:** Operator rebuilt `localhost/hull-cobalt:latest` on the host and launched a live authenticated session; in-container runtime verified `agy --version` = `1.5.25`, `node --version` = `v22.23.5`, and `openspec --version` = `2.3.0`.

## Adoption of `hull-ref-6`: 2026-12-08

Copied from `hull-core` tag `hull-ref-6` (commit `77241a2`): `launcher/core.sh`, `launcher/macos/entry.py`, `launcher/windows/core.ps1`, `setup/common.py`, `tests/sandbox_profile.py`, `tests/test_alignment.py`, `tests/test_launcher.py`, `tests/test_macos_launcher.py`, `tests/test_setup.py`, `tests/windows/shim_tests.ps1`, `.github/scripts/package_release.py`, `.github/workflows/ci.yml`, `.github/workflows/release.yml`, `tests/test_release_packaging.py`.
Added `VERSION` (`1.0.0`), consolidated `CHANGELOG.md` (`[1.0.0]`), added `.github` to `CLOSED_DIRECTORIES` in `tests/test_reference_copy.py`, and synchronized `docs/network-contract.md` parity rows. The `tests/test_reference_copy.py` manifest moved to the tag.
Checklist map: `tools/test-areas.json sha256 98170a496ecc4c568f3e1e2a5c36f96191a4026201c12871f3e9c4d0c5cad569`.

| Check | Result |
| --- | --- |
| `HULL_TEST_TMPDIR=<private> PYTHONPATH=tests python3 -B -m unittest tests.test_reference_copy tests.test_alignment tests.test_agent_profile tests.test_image_pins tests.test_release_packaging` | Passed (65 ran, 1 skipped `test_protected_path_and_writable_overlap`) |
| `python3 -I ../hull-core/tools/legacy-names.py .` | Passed |
| `git diff --check` | Passed |
| `bash ./hull-cobalt.sh --hull-version` | Passed (`hull-cobalt 1.0.0`) |
| `python3 -I -B .github/scripts/package_release.py --tag v1.0.0` + `sha256sum -c SHA256SUMS` | Passed |
| `bash tests/run-runtime.sh --setup-runtime`, `--qualification`, `--wrapper`, default, `--network` | Unavailable offline in session (no local runtime/toolchain images or network) |

Follow-up after closure:
- on WSL or the native Linux host, from `hull-core`: `bash tools/adoption-run.sh ../hull-cobalt hull-ref-5 hull-ref-6`: pending
- copy the Darwin dispatch from the reference Bash entry into the wrapper Bash entry, then verify setup and launch on Apple Silicon with rootless `libkrun` using the `docs/macos.md` checklist: pending
- on a Windows host, from `hull-core`: `.\tools\windows-validate.ps1 -Checkout <the Windows checkout>`, on Windows PowerShell 5.1: pending

## Adoption of hull-ref-13 (2026-12-09)

Copied from `hull-core` tag `hull-ref-13` (commit `48971b7`): `launcher/core.sh`, `launcher/macos/entry.py`, `launcher/windows/core.ps1`, `network/control.py`, `network/mirror.py`, `network/mirror_policy.py`, `network/proxy.py`, `network/qualification_records.py`, `network/session.py`, `setup/common.py`, `setup/launch.py`, `setup/mirrors.py`, `setup/toolchains.py`, `tests/fake_podman.py`, `tests/fixtures/agent/launcher.sh`, `tests/fixtures/agent/profile.json`, `tests/fixtures/shell-agent/launcher.sh`, `tests/fixtures/shell-agent/profile.json`, `tests/sandbox_profile.py`, `tests/test_alignment.py`, `tests/test_dependency_mirror.py`, `tests/test_launcher.py`, `tests/test_macos_launcher.py`, `tests/test_mirror_profiles.py`, `tests/test_network_policy.py`, `tests/test_release_packaging.py`, `tests/test_session.py`, `tests/test_setup.py`, `tests/test_tls_proxy.py`, `tests/test_toolchains.py`, `tests/windows/shim_tests.ps1`, `network/hull-fetch`, `setup/acl.py`, `setup/family-paths.json`, `setup/netlog.py`, `tests/fixtures/agent/help.txt`, `tests/fixtures/agent/help/acl.txt`, `tests/fixtures/agent/help/main.txt`, `tests/fixtures/agent/help/mirror.txt`, `tests/fixtures/agent/help/netlog.txt`, `tests/fixtures/agent/help/toolchain.txt`, `tests/fixtures/shell-agent/help.txt`, `tests/fixtures/shell-agent/help/acl.txt`, `tests/fixtures/shell-agent/help/main.txt`, `tests/fixtures/shell-agent/help/mirror.txt`, `tests/fixtures/shell-agent/help/netlog.txt`, `tests/fixtures/shell-agent/help/toolchain.txt`, `tests/test_acl.py`, `tests/test_netlog.py`. The `tests/test_reference_copy.py` manifest moved to the tag. Wrapper-owned changes moved the `agent_help` text verbatim to `agent/help.txt` and re-rendered `help/`, removed OpenSpec from `Containerfile` and its tests, and refreshed the hand-written family-paths literal-scan exclusion, the pinned-image rule in `AGENTS.md` and the help heading in `tests/test_setup_wrapper.py`. Checklist map: `tools/test-areas.json sha256 1eb6b04bd0d60a1f72a7dbbddc6e905662c040f3b5a92f2ec66002c7365dbbd4`. The local OpenSpec change was validated strictly, then archived as `openspec/changes/archive/2026-12-09-adopt-hull-ref-13`, which synchronized the seven applicable capability specs.

Reference evidence: the `hull-core` validation record for `hull-ref-13` reports `tests/test_alignment.py` 30/30, `tests/test_render_docs.py` 14/14, `tests/test_propagate.py` 42/42 and passing `git diff --check`, render and legacy-name checks; it records the same absent-image and `localhost` registry reason for its runner modes. No shared-fixture failure was attributed to the release.

| Check | Result |
| --- | --- |
| `HULL_TEST_TMPDIR=<private directory> python3 -m unittest tests.test_reference_copy tests.test_alignment tests.test_agent_profile` | Passed: 61 ran, 1 skipped (protected ancestor), 0 failures, 0 errors |
| `python3 -I ../hull-core/tools/legacy-names.py .` | Passed (exit 0) |
| Offline schema 3 recipe check (`python3 <workspace>/.release-ref13-logs/schema3-check.py`) | Passed: a schema 3 recipe with clean state is accepted, and a `.config/acli/cache` state path is refused naming the Rovo Dev owner; 17 family reserved paths loaded from the adopted `setup/family-paths.json`. |
| `python3 -I ../hull-core/tools/render_docs.py --target . --tag hull-ref-13 --check` | Passed (exit 0) after re-rendering the guides and help from the tag |
| `git diff --check` | Passed (exit 0) |
| `bash -n hull-cobalt.sh container-entrypoint.sh agent/launcher.sh tests/run-runtime.sh tests/image-smoke.sh launcher/core.sh` | Passed (exit 0) |
| `openspec validate adopt-hull-ref-13 --strict` | Passed (exit 0); archived as `2026-12-09-adopt-hull-ref-13` |
| `openspec validate --specs --strict` | Pre-existing long-requirement warnings only: 1 passed, 15 failed (16 items), the same failing spec set as `main`; warnings fell from 38 to 37. No new finding from the delta merge. |
| `python3 -m unittest tests.test_image_pins` | Passed: 10/10, including mutations that reintroduce OpenSpec, an npm package, untrusted transport and an unpinned base |
| `HULL_TEST_TMPDIR=<private directory> python3 -m unittest tests.test_wrapper` | 13 ran, 15 subtest failures, 0 errors: all restricted-platform cases stop with `ineligible restricted platform` (no usable Landlock ABI/rootless engine here); the same failure set as `main` |
| `HULL_TEST_TMPDIR=<private directory> python3 -m unittest tests.test_setup_wrapper` | 15 ran, 0 failures, 1 error: `test_mirror_questionnaire_requires_acknowledgement_and_skips_authentication` cannot create an `AF_UNIX` socket (`Operation not permitted`); identical to `main` |
| `bash tests/run-runtime.sh --setup-runtime` | Unavailable: `localhost/hull-cobalt:latest` is absent and `podman pull localhost/hull-cobalt:latest` fails with `dial tcp [::1]:443: connect: connection refused`; not a change-caused failure |
| `bash tests/run-runtime.sh --qualification` | Unavailable for the same absent-image and `localhost` pull reason |
| `bash tests/run-runtime.sh --wrapper` | Unavailable for the same absent-image and `localhost` pull reason |
| `bash tests/run-runtime.sh` | Unavailable for the same absent-image and `localhost` pull reason |
| `bash tests/run-runtime.sh --network` | Unavailable for the same absent-image and `localhost` pull reason |

Follow-up after closure:

- on WSL or the native Linux host, from hull-core: bash tools/adoption-run.sh ../hull-cobalt hull-ref-12 hull-ref-13: pending
- copy the Darwin dispatch from the reference Bash entry into the wrapper Bash entry, then verify setup and launch on Apple Silicon with rootless libkrun using the docs/macos.md checklist: pending
- on a Windows host, from hull-core: .\tools\windows-validate.ps1 -Checkout <the Windows checkout>, on Windows PowerShell 5.1: pending
