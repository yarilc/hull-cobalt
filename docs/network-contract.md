# Network policy contract

## Remote inference and data confidentiality

Remote inference sends prompts and selected context, which may include workspace data,
to the chosen provider. Hull limits provider connections to the hosts in the selected
profile. The request content and the provider account used within the end-to-end TLS
connection are outside that filter's scope.

Offline and mirror modes cannot reach a hosted model. Keeping inference inputs on
the machine requires a compatible harness and a locally available model.

Status: ported by the `add-network-egress` change.

- The validation record tracks synthetic and rootless runtime evidence for
  each adoption.
- The authenticated Google account and Gemini API-key checks are operator-run
  and recorded separately in [the validation record](validation.md).
- Guided setup and the managed launcher (`add-container-setup`) are described in
  [setup](setup.md).

The durable contract is [network-egress](../openspec/specs/network-egress/spec.md),
with [host-ca-trust](../openspec/specs/host-ca-trust/spec.md),
[container-session](../openspec/specs/container-session/spec.md) and the
authentication, isolation, session engine, launcher, image and mount specifications
in `openspec/specs/`.

## Reference and intentional differences

The shared components are copied unchanged from `hull-core` at tag
`hull-ref-16` (commit `86ad198e8a977bd05f23b7e760fb37a5a2cbcad1`):

- `network/` (except the build output `network/bin/`);
- `setup/`;
- `launcher/` (the launcher core `launcher/core.sh`);
- the shared tests listed in that tag's `tests/test_alignment.py`.

`tests/test_reference_copy.py` holds the SHA-256 of every copied file and fails
on a changed, missing or extra file; the unchanged `tests/test_alignment.py`
fails on a profile identifier (`antigravity`, `agy`, `gemini`) in a shared
file. A defect in a shared file is fixed in
`hull-core` first and then copied; this repository never carries a fork.
[network/README.md](../network/README.md) is part of the copy and describes the
shared mechanism in agent-neutral terms.

Intentional differences are limited to per-agent files:

| File | Antigravity value or behavior |
| --- | --- |
| `agent/profile.json` | Identity: `hull-cobalt`, prefix `HULL_COBALT`, labels `io.hull-cobalt.*`. Images: `localhost/hull-cobalt`, `localhost/hull-cobalt-egress`, `localhost/hull-cobalt-guard-toolchain`. Runtime: home `/hull-home`, command `agy`. State: configuration `.gemini` with override `HULL_COBALT_CONFIG_DIR`, no shared directories. Approval variable `HULL_COBALT_YOLO`. Methods `account` (`google-account`) and `gemini` (`gemini-api`). Installation file `container-entrypoint.sh` (`install.files`). The `account` method declares empty `login_args`: setup offers sign-in inside the interactive `agy` |
| `agent/policies/default.json` | `google-account` and `gemini-api`, revision `antigravity-2026-11-11-v2` |
| `hull-cobalt.sh` | The shared thin entry dispatches macOS to the Podman Machine launcher and Linux to the shared core |
| `agent/launcher.sh` | Antigravity profile values for the core; `HULL_COBALT_YOLO` → `--dangerously-skip-permissions`; restricted application `/usr/local/bin/hull-cobalt-entrypoint` (`native.exec`); executable `/tmp` and home (`native.exec_tmp`); fixed `AGY_CLI_DISABLE_AUTO_UPDATE=true`, reserved for the forwarding list; no D-Bus session; `GEMINI_API_KEY` only with `gemini-api`; `container-entrypoint.sh` as installed file and build input |
| `container-entrypoint.sh` | Help and version shortcut, scoped `SSH_CONNECTION` marker for the remote URL/code sign-in, `exec agy`; no keyring |
| `Containerfile`, `.containerignore` | `agy` 1.5.25 from the pinned release artifact, no keyring packages, and copies of `network/relay.py`, `network/mux.py` and `network/revisions.py` |
| `tests/test_wrapper.py` (Antigravity's agent part), `test_setup_wrapper.py`, `test_runtime.py`, `test_network_runtime.py`, `network_tls_fixture.py`, `test_setup_runtime.py`, `run-runtime.sh`, `test_image_pins.py`, `image-smoke.sh`, `test_reference_copy.py` | Antigravity names, synthetic Gemini `streamGenerateContent` fixture, Google host inventories |

As in the reference, an unset or empty state variable selects shared state.

## Modes

| Mode | Agent access |
| --- | --- |
| unset or empty | `provider` (Antigravity's default); `setup required:` guidance without a protected installation or the saved provider settings |
| `offline` | Own loopback, pipes and connected socket pairs only |
| `mirror` | Approved dependency routes through the confined read-only mirror |
| `provider` | Approved CONNECT destinations and active dependency mirror routes through one preconnected channel |
| `unrestricted` (explicit only) | Ordinary runtime networking |

Unknown modes fail before image operations. Restricted failures never retry
with unrestricted networking. YOLO, writable `settings.json`, session
`--settings` JSON, `modelProvider` and shell mode cannot broaden the outer
policy. Restricted agents have no direct route, external resolver, UDP/QUIC,
host/LAN/metadata access or proxy administration access. Every agent
container, in every mode, drops all capabilities, enables no-new-privileges and
has verified memory, CPU and process budgets.

Restricted launches follow the shared launcher phases in the reference
contract. The launcher admits the mode, rejects the obsolete exact Podman
opt-in and verifies the host engine before image operations. It validates
state and the toolchain library, prepares the restricted path and checks
qualification for the effective identity on the current Linux boot. A
protected managed launch runs the fixed credential-free gate when it needs
fresh evidence and waits for success before starting the application. Direct
manual use of a prepared installation can run `--hull-qualify` with
the same mode and settings. The guard then runs the selected application.
The launcher cleans up only the session resources it owns.

An enabled library with images gives the session a private engine. The
launcher binds qualification to that path when needed. Engine and nested
containers share the session's egress boundary. The host launch socket stays
on the host. See [Container tests](toolchains.md#container-tests--session-container-engine).

The guard replaces the image entrypoint and then runs
`/usr/local/bin/hull-cobalt-entrypoint`.

## Dependency mirror

The trusted service accepts bodyless `GET` and `HEAD` for approved routes
under `http://127.0.0.1:18081/mirror/`. It connects to approved repository
prefixes over verified HTTPS and omits client credentials. Approved upstreams
can see request paths, allowed read headers and timing. Provider sessions keep
their end-to-end CONNECT tunnels alongside the mirror. Offline sessions have
no external channel.

The operator manages and verifies profiles with `--hull-mirror`. On
managed macOS and Windows the profile library lives under `shared/mirrors`
in the verified host sandbox root and survives machine recreation. Workspace
selections and eligible default toolchains activate only installed names.
The launcher snapshots the active profiles for the session. Approved LAN
repositories use an explicit address scope for their exact host, port and prefix.
The [setup guide](setup.md#dependency-mirror-profiles) documents the profile
library, Windows support and client configuration.

Nested containers and builds with `--network=host` join the session engine's
network namespace and can reach the confined listener. With
`--network=none` they cannot reach it. Mirror and provider modes use mux
protocol 2 and guard revision `abi3-seccomp-mux-v2`. Refresh matching images
and qualification through setup when adopting this release.

## Provider profiles

| Profile | Destinations | Credential | Status |
| --- | --- | --- | --- |
| `google-account` | `oauth2.googleapis.com:443`, `cloudcode-pa.googleapis.com:443`, `daily-cloudcode-pa.googleapis.com:443`, `www.googleapis.com:443`, `aicode.googleapis.com:443`, `www.gstatic.com:443`, `play.googleapis.com:443` | Account tokens in `antigravity-cli/antigravity-oauth-token` under the selected configuration directory | Static inventory verified on 1.5.25 (2026-12-07, `antigravity-2026-12-07-v1`), hosts unchanged from 1.5.3 operator authenticated verification (`antigravity-2026-11-11-v2`, 2026-11-11) |
| `gemini-api` | `generativelanguage.googleapis.com:443` | `GEMINI_API_KEY` | Static inventory verified on 1.5.25 (2026-12-07); previously measured on 1.5.3 with a logging proxy; real key unverified |

The browser step of sign-in (`accounts.google.com`, redirect to
`antigravity.google`) runs on the host and has no container rule.
The account hosts beyond the static inventory come from two operator-run
sessions on 2026-11-11. In each, sign-in succeeded and the eligibility check
then failed with `Bad Gateway`. The client reports only one failure at a time:

1. `daily-cloudcode-pa.googleapis.com` (`loadCodeAssist`), the default Cloud
   Code URL embedded in `agy` 1.5.3;
2. `www.googleapis.com` (`oauth2/v2/userinfo`).

Both sessions also logged denials of `aicode.googleapis.com`, `www.gstatic.com`
and `play.googleapis.com`. The operator approved all of them. Two of these
hosts widen the profile beyond the model service:

- `www.googleapis.com` is a general API host that also serves Drive;
- `play.googleapis.com` receives the client's telemetry. See the optional
  traffic section below.

`cloudcode-pa.googleapis.com` stays allowed provisionally: the proxy logs
denials only, so whether `agy` uses it is not yet known.

The sandbox Cloud Code variants `autopush-cloudcode-pa.sandbox.googleapis.com`
and `preprod-daily-cloudcode-pa.sandbox.googleapis.com`, embedded in the
binary, stay denied. The client's Cloud Code URL override is neither set nor
forwarded, and if it is set in writable configuration, the policy still
decides.

Vertex AI, enterprise and custom endpoints, ADC and other providers have no
profile.

In provider mode only `gemini-api` forwards `GEMINI_API_KEY`; offline and
`google-account` forward none. Unrestricted mode keeps forwarding
`GEMINI_API_KEY`.

## Optional traffic and client behavior (measured on 1.5.3)

- `AGY_CLI_DISABLE_AUTO_UPDATE=true` is set after forwarding; `agy` logs that
  auto-update is disabled.
- Telemetry goes to `play.googleapis.com/log` even with the
  `telemetryEnabled: false` setting, and no environment control was found. The
  proxy denies it under `gemini-api`. Under `google-account` it is allowed,
  because the operator sessions of 2026-11-11 required it together with the
  other account hosts. There, the account's telemetry reaches Google.
- `agy` honors `HTTPS_PROXY` for model, OAuth and telemetry requests; no direct
  connection was observed.
- `agy` trusts the host CA bundle through `SSL_CERT_FILE`; `AGY_CA_CERT` alone
  did not establish trust.
- Under the guard, `agy` runs its language server on loopback TCP, which the
  guard permits. Its Bubblewrap terminal sandbox cannot create namespaces
  (`Failed to make / slave: Operation not permitted`); commands still run
  inside the guarded container, which is the boundary.

## Limits

- The proxy binds the initial and retried TLS ClientHello server name
  (`tls-clienthello-sni-v2`) to the CONNECT host; TLS 1.2 renegotiation is
  encrypted and not inspected.
- It does not prove exclusive communication with the operator's Google account
  or project: the HTTP `Host`, shared-service routing and provider-side
  forwarding stay opaque.
- Provider-hosted tools such as web search run outside the local boundary.
- Account tokens are files protected by Unix permissions only, as in the other
  wrappers.
- Image pulls and build `RUN` steps happen outside runtime filtering and need
  separate maintenance authorization.
- Qualification reports are local (`locally-qualified`); the release
  acceptance inventory is empty.

### Approved provider hosts

- `google-account`: `oauth2.googleapis.com`, `cloudcode-pa.googleapis.com`,
  `daily-cloudcode-pa.googleapis.com`, `www.googleapis.com`,
  `aicode.googleapis.com`, `www.gstatic.com` and `play.googleapis.com`;
- `gemini-api`: `generativelanguage.googleapis.com`.

## Five-wrapper parity

The parity workflow copies Antigravity's row to the reference and sibling
wrappers after each adoption is merged.

| Wrapper | Contract adoption | Implementation | Real enforcement | Auth compatibility |
| --- | --- | --- | --- | --- |
| Hull core (reference) | Reference (`hull-ref-16`, shared launcher core) | Guard, qualification, read-only dependency mirror (`mirror` mode) and guided setup integrated; session container engine for image toolchains, with systemd in nested containers, host Podman delegation removed; Windows entry on a Podman machine (WSL provider) with installer, offline, mirror and unrestricted modes; no provider mode (no authentication method); provider mechanics and the shared provider lifecycle covered by the fixture profile, with provider sessions through the fixture agent's own launcher and gate. macOS entry for rootless Podman Machine on Apple Silicon with a native aarch64 guard; bundled toolchain and mirror catalogs removed in favor of standalone toolchain repositories; templated concise README and six focused user guides rendered from `docs/templates/` Agent profiles can opt into choosing the provider during basic setup. | WSL ABI 3: all runner modes passed (2026-11-22); `sandbox-ref-29` to `sandbox-ref-31` runner modes in a nested `cgroupfs` engine passed except the recorded budget and explicit-limit tests, `sandbox-ref-32` and `sandbox-ref-33` modes from a session passed except the nested-engine cases, `sandbox-ref-34` all modes from a session passed except the nested-engine cases and the tests that need cgroup limits, and its engine case passed on the machine's engine (2026-11-24), `sandbox-ref-35` all modes passed natively, the terminal tests included (2026-11-25), `sandbox-ref-36` the unit discovery, default, network, qualification, setup and setup runtime modes passed natively, the terminal tests included, and the engine started without a capability error (2026-11-26), `sandbox-ref-37` working-session unit discovery, host unit suites and Python 3.9.25 host-module sweep passed with runner modes unavailable in the session (2026-11-29, native WSL follow-up pending), `sandbox-ref-38` working-session unit discovery, host unit suites and Python 3.9.25 19-module sweep passed with runner modes unavailable in the session (2026-11-30, native WSL follow-up pending); Podman machine on Windows: validation script passed on both PowerShell editions (2026-11-21) and on 5.1 with the session engine (2026-11-24), nested systemd: runtime and qualification modes passed on the machine's engine (2026-11-26), `sandbox-ref-37` pre-fix (`3d6f264`) mirror setup/verify/live/nested-systemd/DNF/offline checks and PowerShell 7 validation script passed (2026-11-28, PowerShell 5.1 follow-up pending), `sandbox-ref-38` (`c140b41`) `--container-install` refresh in `mirror` mode, `go-public` (`sumdb` `https://sum.golang.org/`, narrow `module_prefixes`) `--container-mirror add`/`verify`, live `go get github.com/google/uuid` (`v1.6.0`) with `GOSUMDB=sum.golang.org` intact and unapproved `go get github.com/pkg/errors` (`403 Forbidden`) passed (2026-11-30, `tools/mirror-validate.ps1` on PowerShell 5.1 and 7 follow-up pending); native Linux (Rocky 9, Podman 5.8.0, `systemd` with `memory` and `pids`, no IPv6): `sandbox-ref-34` engine budgets and offline engine sessions verified, `sandbox-ref-35` every mode passed with the guarded terminal tests unavailable, and a terminal attached in an interactive session (2026-11-25), `sandbox-ref-36` the same modes as on WSL passed with the guarded terminal tests unavailable, and an unrestricted session started its engine without a capability error (2026-11-26), `sandbox-ref-37` pre-fix (`3d6f264`) mirror setup/live/nested-systemd/DNF/offline checks, `--qualification`, `--network`, `--setup-runtime`, `--guard`, default runtime, `shellcheck.sh` and `powershell.sh` passed and post-tag (`be37568`) `shellcheck.sh`, `powershell.sh` and `mirror-validate.sh` (`22/0/0`) passed (2026-11-29 to 2026-11-30, `sandbox-ref-38` runner and validator rerun pending). For `sandbox-ref-39`, working-session launcher, setup, network and toolchain suites passed. For `sandbox-ref-41`, working-session qualification, session, launcher, setup and alignment suites passed with SELinux disabled, and on Apple Silicon with SELinux `Enforcing` offline setup passed peer readiness and the TCP/UDP controls but failed the Unix positive controls (2026-12-01). For `sandbox-ref-42`, working-session qualification, session, launcher, setup and alignment suites and a real Podman Unix fixture smoke passed with SELinux disabled, and on Apple Silicon with SELinux `Enforcing` offline setup passed the Unix positive controls but the guarded probe failed on an x86_64 syscall number (2026-12-01). For `sandbox-ref-43`, working-session qualification, session, launcher, setup and alignment suites passed with SELinux disabled, and on Apple Silicon with SELinux `Enforcing` offline setup passed qualification but the smoke session crashed on a `map` denial for the installed guard (2026-12-01). For `sandbox-ref-44`, working-session qualification, session, launcher, setup, toolchain and alignment suites, ShellCheck and a real Podman smoke with staged `ro,Z` copies passed with SELinux disabled, and on Apple Silicon with SELinux `Enforcing` offline setup with labels, a session writing its configuration and an added `node24` toolchain passed, while the refusal after `restorecon -F` named the guest release path as its setup step (2026-12-01). For `sandbox-ref-45`, working-session launcher, wrapper, macOS launcher and alignment suites and ShellCheck passed, and on Apple Silicon with SELinux `Enforcing` the refusal after `restorecon -F` named the Mac setup step, while mirror setup failed on a proxy `read` denial in the unlabeled session directory (2026-12-01). For `sandbox-ref-46`, working-session launcher, wrapper, macOS launcher, qualification, setup, session, toolchain and alignment suites and ShellCheck passed, and on Apple Silicon with SELinux `Enforcing` mirror setup, an approved npm mirror read with `403` controls and a blocked direct request, and a session with an image toolchain and its container engine passed (2026-12-01). For `sandbox-ref-47`, working-session macOS launcher, setup, launcher, wrapper and alignment suites and ShellCheck passed, and on Apple Silicon with SELinux `Enforcing` the managed macOS command installation, session launch from a moved checkout, refusal of an unrelated command file, and `current` update passed (2026-12-01). For `sandbox-ref-48`, working-session toolchain, launcher, wrapper, setup, engine, session, qualification, macOS launcher, mirror, propagation, image-pin and alignment suites, Rocky 9 Python 3.9.25 checks and ShellCheck passed with SELinux disabled (2026-12-01). For `sandbox-ref-49`, working-session toolchain, mirror, launcher, wrapper, setup, validator, propagation, alignment and full Docgen Python 3.12 / host Python 3.11.2 (with real npm and Git) / Rocky 9 Python 3.9.25 suites and ShellCheck 0.11.0 passed with bundled catalogs removed (2026-12-02). For `sandbox-ref-50`, working-session `test_render_docs` (7/7), `test_propagate` + `test_adoption_run` (40/40), host `test_alignment`/`test_image_pins`/`test_agent_profile` (55 passed, 3 skipped), Docgen Python 3.12 suite (359 passed, 1 skipped), Rocky 9 Python 3.9.25 suite (228/228), and ShellCheck 0.11.0 passed with templated user docs rendered across reference and sibling previews (2026-12-02); `tools/powershell.sh`, native WSL/Linux runner modes, `tools/mirror-validate.{sh,ps1}`, Windows PowerShell 5.1/7 validation and Apple Silicon `libkrun` SELinux `Enforcing` follow-up are pending. For `sandbox-ref-52`, the working-session unit discovery, serially and through the new parallel runner, and the launcher, wrapper, setup and runner suites on Docgen Python 3.12 and Rocky 9 Python 3.9.25 passed with test code changes only, the serial launcher tests taking 374 s instead of 763 s (2026-12-02); native WSL/Linux `--wrapper` and `--setup` follow-up pending. For `sandbox-ref-53`, the working-session `--network` mode, with provider sessions through the fixture agent's launcher and gate and the shared lifecycle cases, passed except the `cgroupfs` budget and resource-exhaustion cases, and `--qualification` passed after the runtime installations gained `launcher/macos/guest.py` (2026-12-02); native WSL/Linux serial runs pending For `sandbox-ref-56`, operator smoke passed on Apple Silicon and Windows 11. For `sandbox-ref-57`, the Apple Silicon operator smoke passed with host CA import enabled, and all three new CA staging regression cases passed in the working session. For `sandbox-ref-58`, the Apple Silicon operator measured an engine limit of 2 CPUs, 4 GiB and 921 tasks. Native Linux and WSL release runs are pending. See [validation](https://github.com/yarilc/sandbox-container/blob/main/docs/validation.md#release-sandbox-ref-58-2026-12-05). For `sandbox-ref-59`, the full working-session unit discovery matched the previous tag on every common test method, and six new provider tests passed. Image-dependent runner modes are pending. See [validation](https://github.com/yarilc/hull-core/blob/2beb1b8dea5d1b20df627b4dae1bd6d223904ce3/docs/validation.md#release-sandbox-ref-59-2026-12-05). `hull-ref-1` (2026-12-05, the family rename): the unit suite matched `main` apart from two updated checklist expectations, and Python 3.9 compilation and the static checks passed in the working session. ShellCheck, PowerShell and every runner mode were unavailable there and are pending on WSL and the native Linux host. See the [validation record](https://github.com/yarilc/hull-core/blob/main/docs/validation.md#release-hull-ref-1-2026-12-05). For `hull-ref-15`, the targeted working-session checks passed and native runner checks are pending. See the [reference validation](https://github.com/yarilc/hull-core/blob/c16ab0d4b013739314ed63e83b72dedc8f7f7211/docs/validation.md#release-hull-ref-15-2026-12-10). | Not applicable |
| Claude | Adopted `hull-ref-16`: shared launcher core | Shared launcher core, mandatory bootstrap, multiplexed proxy (v2), read-only dependency mirror (`mirror` mode and `/mirror/` in `provider` mode) and guided setup integrated; session container engine for image toolchains, with systemd in nested containers, host Podman delegation removed; Windows entry on a Podman machine (WSL provider) with installer and every network mode | WSL ABI 3: all runner modes passed on `sandbox-ref-28` (2026-11-22); `sandbox-ref-34` modes from a Claude session with its engine passed except the nested-engine cases and the tests that need cgroup limits, and the engine and setup runtime cases passed on the machine's engine (2026-11-25), `sandbox-ref-35` unit discovery, guard, network, feasibility and setup runtime modes passed natively, the terminal tests included, with the interrupted-creation case passing alone after timeouts in the full network run (2026-11-25), and `sandbox-ref-36` unit tests of the changed files, setup, setup runtime, qualification and wrapper modes and the engine cases of the runtime and network suites passed natively, the other modes not rerun (2026-11-26); Podman machine on Windows: setup, account login, a Claude session and the validation script on both PowerShell editions passed (2026-11-22), the validation script on 5.1 with the session engine (2026-11-24), and `sandbox-ref-37` (`ec80d88`) targeted PowerShell 7 validation passed including `tools/mirror-validate.ps1` (`24/0/1` with `provider` + `/mirror/` coexistence and nested Rocky 9/AL2023 DNF `gpgcheck=1`) and Claude CONNECT+`/mirror/` and `mirror` env isolation checks (2026-11-30); native Linux (Rocky 9, Podman 5.8.0, `systemd` with `memory` and `pids`, no IPv6): `sandbox-ref-35` unit discovery, guard, network, feasibility and setup runtime modes passed with the guarded terminal tests unavailable, and a terminal attached in an interactive session (2026-11-25); `sandbox-ref-37` working-session suites passed (2026-11-29); `sandbox-ref-38` shared manifest, alignment, build-context checks, host unit suites, full Python 3.12 unit discovery and Python 3.9.25 14-module sweep passed in the working session (2026-11-30), production WSL/Rocky 9 and Windows checks scheduled after closure; `sandbox-ref-54` adoption from a Claude session (2026-12-03): `--wrapper`, `--qualification`, the default mode and `--network` (with Claude Code 2.1.325 against the synthetic Messages API) passed, load failures passing alone; the engine-image cases and setup with the engine qualification unavailable there (no nested engine). For `sandbox-ref-57`, 48 host checks and simulated account and API qualification identities passed. The operator macOS smoke passed. The working-session qualification runner was unavailable because the runtime image was absent. See the [adoption record](https://github.com/yarilc/hull-amber/blob/50a406c41f8af2750abae90c12a596d0f18899fc/docs/validation.md#adoption-of-sandbox-ref-57-2026-12-04). For `sandbox-ref-58`, 47 manifest, alignment and profile tests passed. 11 setup tests passed. The native-architecture synthetic wrapper results matched main. Live runner modes were unavailable in this session. The operator confirmed successful testing. See [validation](https://github.com/yarilc/claude-container/blob/main/docs/validation.md#adoption-of-sandbox-ref-58-2026-12-05). For `hull-ref-1` (2026-12-05, renamed to `hull-amber`), the shared manifest, alignment and profile checks passed and the per-wrapper synthetic suites matched `main` with only the two provider platform failures, also on Rocky Linux 9; live runtime checks were unavailable. See the [validation record](https://github.com/yarilc/hull-amber/blob/main/docs/validation.md#adoption-of-hull-ref-1-2026-12-05). For `hull-ref-15`, the working-session adoption checks passed. Native runner checks are pending. See the [adoption record](https://github.com/yarilc/hull-amber/blob/141efdf73a3ca5e499ab6cff88e146d6c9ff95cf/docs/validation.md#adoption-of-hull-ref-15-2026-12-10). For `hull-ref-16`, the working-session adoption checks and the packaging dry-run passed. Native runner checks are pending. See the [adoption record](https://github.com/yarilc/hull-amber/blob/b3331511e9c81a9204352b629e9642e470ec3184/docs/validation.md#adoption-of-hull-ref-16-2026-12-14). | Account login, reuse and refresh passed; operator session with tool use passed (2026-11-11, `anthropic-account`); real-key API unavailable; Apple Silicon Mac mini (Podman Machine, aarch64 guard): account login and a chat with Opus 5.5 in provider mode passed (2026-12-03, `sandbox-ref-54`); native Rocky 9 (x86_64 guard): a provider session with the account method answered through the proxy (2026-12-03, `sandbox-ref-54`) |
| Codex | Adopted `hull-ref-16`: shared launcher core | Shared launcher core, guard, multiplexed proxy, qualification, read-only dependency mirror (`mirror` mode, `/mirror/` in provider mode) and guided setup integrated; session container engine for image toolchains, with systemd in nested containers, host Podman delegation removed; Windows entry on a Podman machine (WSL provider) with installer and every network mode | WSL ABI 3: all runner modes passed on `sandbox-ref-28` (2026-11-22), and on `sandbox-ref-36` natively, the terminal tests and the engine cases included, with the shared and wrapper modes passing on a rerun after timing failures under load (2026-11-26); Podman machine on Windows: setup, device-code login, a Codex session, Codex's own sandbox in `unrestricted` and the validation script on both PowerShell editions passed (2026-11-22), the `sandbox-ref-36` smoke test pending (release risk); `sandbox-ref-37` (2026-11-30): unit and static checks in the working session passed; `sandbox-ref-38` (2026-11-30): shared manifest, alignment, build-context checks, host unit suites, full Python 3.12 unit discovery and Python 3.9.25 15-module sweep passed in the working session, runner modes, `tools/mirror-validate` and Windows checks pending after closure; `sandbox-ref-54` adoption from a Codex session (2026-12-03): `--wrapper`, `--qualification`, the default mode and `--network` (with Codex 0.169.0 against the synthetic Responses API) passed, load failures passing alone; the engine-image cases and setup with the engine qualification unavailable there (no nested engine); `sandbox-ref-55` adoption in a restricted `aarch64` session (2026-12-03): shared manifest/alignment/profile host unit checklist, Codex `test_setup_wrapper` (11/11), `docgen:1.0.0` Python 3.12.3 and Rocky Linux 9 Python 3.9.25 non-root unit runs (62 ran, 60 ok, 2 runtime skipped), Python 3.9 `py_compile`, render check and strict OpenSpec validation passed; runner modes, `shellcheck.sh` and `powershell.sh` unavailable offline without prepared images (WSL/Rocky 9 `adoption-run.sh`, Apple Silicon and Windows PowerShell 5.1 follow-ups pending); `sandbox-ref-57` adoption (2026-12-04): 48 host manifest/alignment/profile/installation checks, 12 setup wrapper checks, simulated account/API CA qualification, and Python 3.9 compilation passed. Live runner modes and lints were unavailable in the session. Native Linux, macOS and Windows checks are pending. See [validation](https://github.com/yarilc/hull-jade/blob/ca2c25b1ce8c2e492b7e5e06c09529505368fea6/docs/validation.md#adoption-of-sandbox-ref-57-2026-12-04). For `sandbox-ref-58`, 47 manifest, alignment and profile tests passed. 12 setup tests passed. The native-architecture synthetic wrapper results matched main. Live runner modes were unavailable in this session. The operator confirmed successful testing. See [validation](https://github.com/yarilc/codex-container/blob/main/docs/validation.md#adoption-of-sandbox-ref-58-2026-12-05). For `hull-ref-1` (2026-12-05, renamed to `hull-jade`), the shared manifest, alignment and profile checks passed and the per-wrapper synthetic suites matched `main` with the 13 restricted platform failures, also on Rocky Linux 9; live runtime checks were unavailable. See the [validation record](https://github.com/yarilc/hull-jade/blob/main/docs/validation.md#adoption-of-hull-ref-1-2026-12-05). For `hull-ref-15`, the working-session adoption checks passed. Native runner checks are pending. See the [adoption record](https://github.com/yarilc/hull-jade/blob/de1af078b87c6e7652406cf7790f7ceafc6b6158/docs/validation.md#adoption-of-hull-ref-15-2026-12-10). For `hull-ref-16`, the working-session adoption checks and the packaging dry-run passed. Native runner checks are pending. See the [adoption record](https://github.com/yarilc/hull-jade/blob/bbf9103421750d87e1d97b5ffe0b6a3ebf412c04/docs/validation.md#adoption-of-hull-ref-16-2026-12-14). | Operator session with tool use passed (2026-11-11, `openai-account`; 2026-11-22 on Windows); refresh and real-key API checks pending; synthetic Responses API streaming and tool call passed |
| Antigravity | Adopted `hull-ref-16`: shared launcher core | Shared launcher core, native x86_64 and aarch64 guard, qualification, mux v2, operator-managed dependency mirrors alongside provider CONNECT, basic and advanced guided setup, a private engine for image toolchains with nested systemd, and Windows entry. The Apple Silicon entry runs in a Linux Podman Machine guest and requires usable Landlock. The desktop entries manage the dedicated Podman Machine and use host-backed state. Managed restricted launches qualify the current boot when needed. | WSL ABI 3: all runner modes passed on `sandbox-ref-28` (2026-11-23); Podman machine on Windows: setup, Google sign-in, an `agy` session with tool use, token reuse, the Gemini API key method with a dummy key and the validation script on both PowerShell editions passed (2026-11-23); `sandbox-ref-36` shared manifest, migration preflight and local synthetic suites recorded in the validation log, production checks scheduled after closure. `sandbox-ref-37` passed the shared manifest, a real Podman build-context fixture, credential-free wrapper tests and the Python 3.12 and Rocky 9 host-side suites in the working session (2026-11-30). `sandbox-ref-38` passed the shared manifest, alignment and pin suites (36), `test_dependency_mirror` with real npm (27), Python 3.12 unit discovery (644 ran, 551 passed, 91 skipped, 2 git-absent errors) and Rocky 9 Python 3.9.25 host-side suites (365 ran, 357 passed, 8 skipped) in the working session (2026-11-30). Prepared Antigravity runtime and host mirror checks are pending after closure. On `sandbox-ref-54` (2026-12-03), the manifest, alignment, profile, synthetic wrapper, setup wrapper, image pins and fixture inventory passed in the working session. Production runtime and qualification were unavailable because the pinned images could not be prepared. Native WSL/Linux, Windows and Apple Silicon checks are pending. On `sandbox-ref-55` (2026-12-03), the manifest, alignment and profile suites, the Antigravity setup wrapper suite with basic and advanced setup, the adopted setup and macOS launcher suites and the static checks passed in the working session, except checks that fail identically on `main` in that `aarch64` session, where the fake engines report `amd64`. Runner modes, ShellCheck and PSScriptAnalyzer were unavailable. Native WSL/Linux, Windows and Apple Silicon checks, and Google sign-in after basic setup, are pending. On `sandbox-ref-56` (2026-12-04), 62 host checks passed and the existing mirror fixture hit the same Unix socket error on main. Runtime runner modes were unavailable because the images were missing. The macOS operator smoke passed with standard CA trust. Importing the host CAs failed during qualification at `/qualification-ca`. See the [validation report](https://github.com/yarilc/hull-cobalt/blob/5ef63543d91e175a1c01139fa6e93a6d83146a72/docs/validation.md#adoption-of-sandbox-ref-56-2026-12-04). On `sandbox-ref-57` (2026-12-04), 48 host checks and four probe tests passed, along with simulated qualification for both provider profiles. The live qualification runner was unavailable in the session. The macOS rerun with imported host CAs and the native Linux and WSL checks are pending. See [validation](https://github.com/yarilc/hull-cobalt/blob/5ef63543d91e175a1c01139fa6e93a6d83146a72/docs/validation.md#adoption-of-sandbox-ref-57-2026-12-04). For `sandbox-ref-58`, 47 manifest, alignment and profile tests passed. 14 setup tests passed and the mirror case reproduced the Unix socket restriction seen on main. The native-architecture synthetic wrapper results matched main. Live runner modes were unavailable in this session. The operator confirmed successful testing. See [validation](https://github.com/yarilc/antigravity-container/blob/main/docs/validation.md#adoption-of-sandbox-ref-58-2026-12-05). For `hull-ref-1` (2026-12-05, renamed to `hull-cobalt`), the shared manifest, alignment and profile checks passed and the per-wrapper synthetic suites matched `main` with the 15 restricted platform failures and one socket error; on Rocky Linux 9 the setup cases passed apart from the fixture whose fake engine reports `amd64`; live runtime checks were unavailable. See the [validation record](https://github.com/yarilc/hull-cobalt/blob/main/docs/validation.md#adoption-of-hull-ref-1-2026-12-05). For `hull-ref-15`, the working-session adoption checks passed. Native runner checks are pending. See the [adoption record](https://github.com/yarilc/hull-cobalt/blob/0a98749475308d4043269fe658b3e020b999af82/docs/validation.md#adoption-of-hull-ref-15-2026-12-10). For `hull-ref-16`, the working-session adoption checks and the packaging dry-run passed. Native runner checks are pending. See the [adoption record](https://github.com/yarilc/hull-cobalt/blob/57a9661e7676d85886934357f1ce9c21d5627c92/docs/validation.md#adoption-of-hull-ref-16-2026-12-14). | Operator session with tool use passed (2026-11-11, `google-account`, policy `antigravity-2026-11-11-v2`; 2026-11-23 on Windows); refresh and real-key Gemini API checks pending; synthetic Gemini streaming and tool call passed |
| OpenCode | Adopted `hull-ref-16`: shared launcher core | Shared launcher core, guard, qualification, read-only dependency mirrors from explicit profile files, provider CONNECT, basic and advanced setup, and a private session engine with sandbox-derived budgets. The macOS and Windows entries manage the dedicated Podman Machine with host-backed data. | WSL ABI 3: all runner modes passed on `sandbox-ref-28` (2026-11-23); Podman machine on Windows: setup, an OpenCode session with tool use (`openrouter-api`), native variables through `OPENCODE_CONTAINER_ENV_VARS` and the validation script on both PowerShell editions passed (2026-11-23); `sandbox-ref-37` shared manifest, alignment, static checks, build-context checks, host/docgen/Rocky 9 Python 3.9–3.12 synthetic suites passed in the working session (2026-11-30); `sandbox-ref-38` shared manifest, alignment, image pins, real-npm dependency mirror, mirror profiles and toolchains, Rocky 9 Python 3.9.25 mirror probes, proxy build-context probe, launcher, setup and unit discovery suites passed in the working session (2026-11-30), production WSL/Rocky Linux 9 and Windows checks scheduled after closure For `sandbox-ref-59`, tagged manifest and provider setup checks passed in the working session. Restricted fixture socket errors matched the previous wrapper baseline. Live runtime checks were unavailable. See the [validation record](https://github.com/yarilc/opencode-container/blob/main/docs/validation.md#adoption-of-sandbox-ref-59-2026-12-05). For `hull-ref-1` (2026-12-05, renamed to `hull-slate`), the shared manifest, alignment and profile checks passed and the per-wrapper synthetic suites matched `main`, and the restricted wrapper and setup cases passed on Rocky Linux 9; live runtime checks were unavailable. See the [validation record](https://github.com/yarilc/hull-slate/blob/main/docs/validation.md#adoption-of-hull-ref-1-2026-12-05). For `hull-ref-15`, the working-session adoption checks passed. Native runner checks are pending. See the [adoption record](https://github.com/yarilc/hull-slate/blob/2aad42473b047cb3f0a3984e182e1f5f2a20649e/docs/validation.md#adoption-of-hull-ref-15-2026-12-10). For `hull-ref-16`, the working-session adoption checks and the packaging dry-run passed. Native runner checks are pending. See the [adoption record](https://github.com/yarilc/hull-slate/blob/e0eed0bd70aa11f100b15cf7d98ba3ffe33ea0b2/docs/validation.md#adoption-of-hull-ref-16-2026-12-14). | Operator session with tool use passed (2026-11-11, `anthropic-api`; 2026-11-23 on Windows, `openrouter-api`); the `openai-api` and `opencode-zen` profiles pending; synthetic Chat Completions streaming and tool call passed |
| Pi | Adopted `hull-ref-16`: shared launcher core | Shared launcher core with dedicated macOS and Windows machine management, host-backed desktop state, guided setup and managed qualification. Private session container engine for image toolchains, read-only dependency mirrors from explicit profiles, and four Pi provider profiles. Basic setup offers the four API-key methods. The engine derives its budgets from the sandbox limits. | WSL ABI 3: all runner modes passed on `sandbox-ref-28` (2026-11-23); Podman machine on Windows: setup, a Pi session with tool use (`openrouter-api`), `PI_NPM_CACHE_SIZE` through `PI_CONTAINER_ENV_VARS` and the validation script on both PowerShell editions passed (2026-11-23); `sandbox-ref-36` shared manifest, alignment, static checks, OpenSpec merge preview and full non-runtime synthetic suites passed in the working session (2026-11-27), production WSL/Linux and Windows checks scheduled after closure. For `sandbox-ref-37`, reference-copy and alignment, synthetic wrapper and setup, mirror fixtures, and real Podman build-context probes passed in the working session (2026-11-30). Prepared runtime, live mirror and nested systemd/DNF checks are scheduled after closure. `sandbox-ref-38` passed the shared manifest, the mirror suite with a real npm client, the protected-release mirror catalog check, the Python 3.12 unit discovery (except two cases that need `git`, which passed on the host) and the Rocky 9 host-side suites in the working session (2026-11-30); its runner modes, host mirror validation with live `go get` and Windows checks are pending after closure For `sandbox-ref-57` (2026-12-04), 57 host checks passed and simulated qualification covered all four Pi profiles and CA staging. Live runner modes were unavailable in the session. See [validation](https://github.com/yarilc/pi-container/blob/main/docs/validation.md#adoption-of-sandbox-ref-57-2026-12-04). For `sandbox-ref-59`, tagged manifest and provider setup checks passed in the working session, including the provider methods aligned with OpenCode (`opencode-zen` replaces `gemini-api`); the restricted wrapper and setup cases passed on Rocky Linux 9. Restricted fixture socket errors on the host matched the previous wrapper baseline. Live runtime checks and the OpenCode Zen traffic measurement were unavailable. See the [validation record](https://github.com/yarilc/pi-container/blob/main/docs/validation.md#adoption-of-sandbox-ref-59-2026-12-05). For `hull-ref-1` (2026-12-05, renamed to `hull-quartz`), the shared manifest, alignment and profile checks passed and the per-wrapper synthetic suites matched `main`, and the restricted wrapper and setup cases passed on Rocky Linux 9; live runtime checks were unavailable. See the [validation record](https://github.com/yarilc/hull-quartz/blob/main/docs/validation.md#adoption-of-hull-ref-1-2026-12-05). For `hull-ref-15`, the working-session adoption checks passed. Native runner checks are pending. See the [adoption record](https://github.com/yarilc/hull-quartz/blob/c9e5ee35b2ea7656f226ddbf93aba4e1c8c495f0/docs/validation.md#adoption-of-hull-ref-15-2026-12-10). For `hull-ref-16`, the working-session adoption checks and the packaging dry-run passed. Native runner checks are pending. See the [adoption record](https://github.com/yarilc/hull-quartz/blob/5e28befd5df391df24e130479fb99ec3e83b0d00/docs/validation.md#adoption-of-hull-ref-16-2026-12-14). | Operator session with tool use passed (2026-11-11, `anthropic-api`; 2026-11-23 on Windows, `openrouter-api`); the `openai-api` and `opencode-zen` profiles pending; synthetic Chat Completions streaming and tool call passed |
| Rovo Dev | Adopted `hull-ref-16`: verified tagged shared copy | Rovo Dev CLI wrapper with a pinned ACLI image, empty image home, private account and plugin state, read-only opt-in skill mount, exact provider policy and Rovo Dev arguments | The `hull-ref-12` shared copy was verified in the wrapper before the family release; `hull-ref-13` adoption results and host checks remain pending For `hull-ref-15`, the working-session adoption checks passed. Native runner checks are pending. See the [adoption record](https://github.com/yarilc/hull-opal/blob/b75c7d076dd5919af1211b84459887914f6097b3/docs/validation.md#adoption-of-hull-ref-15-2026-12-10). For `hull-ref-16`, the working-session adoption checks and the packaging dry-run passed. Native runner checks are pending. See the [adoption record](https://github.com/yarilc/hull-opal/blob/0d758f0c71f6b13faefe9f3f474d3ed155c0fa6d/docs/validation.md#adoption-of-hull-ref-16-2026-12-14). | Real-account Rovo Dev verification is pending and requires separate operator authorization |

## Port status

| Item | Status |
| --- | --- |
| Shared copy and identifier scan | Done (`tests/test_reference_copy.py`) |
| Shared suites, guard, mux, policy, feasibility, qualification | See [validation](validation.md) |
| Wrapper integration and restricted runtime acceptance | See [validation](validation.md) |
| Authenticated Google account and Gemini API-key checks | Operator-run, pending until all Waves are complete |
| Shared setup suite and alignment | See [validation](validation.md) (`tests/test_setup.py`, `tests/test_alignment.py`) |
| Guided setup acceptance | See [validation](validation.md) |
