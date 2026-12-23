# Interactive sandbox setup

The durable contract is [container-setup](../openspec/specs/container-setup/spec.md).
The shared setup code (`setup/`) comes from `hull-core` at tag
`hull-ref-22`. Antigravity values come from `agent/profile.json`. The archived change
`openspec/changes/archive/<date>-add-container-setup/` retains the design, tasks
and delta specifications.

Rerun `--hull-setup` after upgrading: basic setup refreshes the matching
runtime, proxy, guard and session engine and renews qualification without a
separate question. `--hull-advanced-setup` reviews every choice and asks
before refreshing. The macOS and Windows entries run both setup commands
inside the dedicated Podman Machine. The operator manages file and image
toolchains with `--hull-toolchain`.
Setup re-verifies installed toolchains
whose recorded base differs from the prepared runtime image. A failed
recheck is reported and leaves that toolchain's default environment disabled.
See [Toolchains](toolchains.md).

Setup is the mandatory first step for new users. Run
`bash ./hull-cobalt.sh --hull-setup` from a reviewed checkout,
as the non-root Linux/WSL user who will use the sandbox, or use the
[macOS and Windows setup commands](#macos-and-windows-with-podman-machine).
The Linux environment needs rootless Podman, Python 3, Bash and GNU coreutils.
`--hull-advanced-setup` has the same requirements.
Both setup commands need terminal stdin/stdout; redirected answers and
combinations with the other setup command, launch flags or `agy` arguments are
rejected. Help is always available through `--hull-help` without loading
preferences or using Podman.

## Choices and preparation

Use `--hull-setup` for routine installation. Press Enter to accept a
default.

| Question | Default |
| --- | --- |
| Agent memory limit | `6g` |
| Agent CPU limit | `4` |
| Agent process limit | `1024` |
| Trust a host CA bundle? | `no` |
| CA bundle file, if trust is enabled | `/etc/ssl/certs/ca-certificates.crt` |

The resource and CA defaults are the same on every run. On Windows and macOS,
the entry asks about importing host CAs before guest setup. Basic setup reuses
that answer and selects the imported Linux bundle automatically when enabled.
Advanced setup can select a custom bundle readable inside the Podman Machine.
Setup checks the selected bundle before it prepares images.

Basic setup makes the other choices for you:

- **Network:** `provider`, Antigravity's default for remote inference.
- **Authentication:** a saved `gemini` method is kept; otherwise `account`,
  which selects the protected `google-account` profile. `gemini` selects
  `gemini-api`. Setup never asks for a key, password or token.
- **Permission bypass:** on. Basic setup saves `HULL_COBALT_YOLO=1`, which adds
  `agy --dangerously-skip-permissions` to every managed `agy` launch. To keep
  `agy`'s approvals, use `--hull-advanced-setup` and answer no.
- **State:** on a fresh installation, shared configuration from `~/.gemini`
  on native Linux or the verified host sandbox root on macOS and Windows.
  A rerun uses the saved shared or isolated choice.
- **Other settings:** the current workspace only on a fresh installation, then
  the saved worktree scope, installation, command and runtime paths and session
  lifetime (`0` on a fresh installation).
- **Service and maintenance:** a verified same-host Podman service (below).
  Basic setup shows the plan and applies it, refreshing prepared images and
  recompiling the guard, without refresh or apply questions.
- **Sign-in:** not offered. See
  [Readiness and authentication](#readiness-and-authentication).

A basic rerun over an installation saved in offline, mirror or unrestricted
mode switches it to `provider`. Use `--hull-advanced-setup` to keep another
mode.

Run `--hull-advanced-setup` to choose everything yourself. Its prompts
cover network access, the authentication method when applicable, shared or
fresh isolated state, permission bypass, worktree scope, host CA trust, session
lifetime, installation/command paths, the Podman endpoint and maintenance. On
Windows and macOS the path prompts say which paths are inside the Linux machine.
First-run advanced setup defaults to provider mode with the `account` method,
shared state, permission bypass off, current workspace only and CA trust off.

The shared mode mounts the selected configuration at
`/hull-home/.gemini` below an ephemeral home. Files under
`~/.config/antigravity` inside the container last only for the session.
Native Linux defaults to `~/.gemini`, which also shares files with Gemini
CLI if it uses that directory. Use `HULL_COBALT_CONFIG_DIR` to
choose another shared directory or select isolated state for a separate home.
Native Linux proposes `~/.local/share/hull-cobalt/home` for isolated
state. Desktop paths are listed in [macOS and Windows setup](#macos-and-windows-with-podman-machine).

The advanced permission-bypass question saves `HULL_COBALT_YOLO=0` or `1`; `1` adds
`agy --dangerously-skip-permissions` to every managed `agy` launch. It proposes
the saved choice, which is `1` after a basic setup.
Accept defaults with Enter; invalid choices are requested again. Advanced
setup offers existing saved choices for review on rerun, including a previously
selected offline or mirror mode. The managed launcher applies the saved network choice. A direct
invocation with `HULL_COBALT_NETWORK` unset or empty selects `provider`;
without a protected installation or the saved provider settings it stops with
setup guidance before engine queries or state creation. Setup is never started
automatically. An explicit empty network override on a managed invocation also
selects `provider`, never the saved mode; remove the override to use the saved
choice. Offline mode cannot reach any model provider.

Offline, mirror and provider networking need a same-host Unix
Podman service. Basic setup checks, without changing anything, whether a
service answers at `CONTAINER_HOST`, at the saved endpoint or at the default
endpoint, and uses the first one that passes rootless verification. When none
does, it stops with `No verified same-host Podman launch service is available
for basic setup` and names `--hull-advanced-setup`. It never enables a
service, never falls back to unrestricted and leaves the installation
unchanged.

Before the network question, advanced setup makes the same check. It also
checks whether a usable systemd user manager
(`systemctl --user show-environment`) could start the user `podman.socket`.

In a Podman machine distribution on WSL both checks succeed only inside the
PID and mount namespaces of the machine's systemd, where the Windows entry runs
setup ([Windows setup and install](#windows-setup-and-install)). In a plain
`wsl.exe` shell of that distribution neither succeeds. When neither check
succeeds, advanced setup offers only unrestricted networking:

- it explains why, and asks `Continue with unrestricted networking?`, which
  defaults to no;
- it saves the local engine as the launch endpoint;
- it skips the endpoint question.

Advanced setup explains why the saved restricted mode is unavailable and asks for
the same confirmation before changing it. Declining ends setup
without changes. To keep a restricted mode, make a service available first,
then rerun setup:

- start a foreground `podman system service` with a private runtime directory;
- or set `CONTAINER_HOST` to the `unix://` endpoint of an existing same-host
  service.

Both setup commands ask for the agent budgets: `Agent memory limit`,
`Agent CPU limit` and `Agent process limit`. Basic setup proposes `6g`, `4` and
`1024` on every run and keeps the saved session lifetime without asking.
Advanced setup asks after the worktree question, proposes the saved values
(the same defaults on a first run) and also asks `Session lifetime in seconds, 0
disables` (default `0`). Invalid answers are explained and asked again; `0`,
`-1`, `max` and unitless memory are rejected, so a budget cannot be disabled.
The setup plan lists all four values. They are saved in schema 3 preferences and
supplied by the managed launcher as `HULL_COBALT_MEMORY_LIMIT`,
`HULL_COBALT_CPU_LIMIT`, `HULL_COBALT_PIDS_LIMIT` and
`HULL_COBALT_RUN_TIMEOUT` unless those are exported. Smoke and
qualification use the saved values. To change a budget, rerun setup. Basic
setup proposes `6g`, `4` and `1024` again on every run, so enter a custom value
again or use `--hull-advanced-setup`, which proposes the saved values.
An exported value overrides the saved value for that invocation. A managed
restricted launch qualifies the effective settings when it needs fresh
evidence. Preferences saved by an
earlier release without budgets are read with the default budgets proposed.
Setup accepts schema 1 and 2 preferences and removes saved host Podman
delegation and its socket override on rerun. A managed launch with active
saved delegation asks for setup before any engine query.

Setup smoke, qualification and the optional advanced sign-in run in a private temporary
workspace, never in the directory from which setup was started. Ordinary
launches refuse sensitive workspace roots such as `/`, your home, system
directories and WSL drive roots unless exact
`HULL_COBALT_ALLOW_UNSAFE_WORKSPACE=1` is set.

Operators can invoke a manually prepared wrapper with explicit `offline`,
`mirror`, `provider` or `unrestricted` mode. All prerequisites, protected paths,
qualification and authority checks apply. Image maintenance additionally
requires exact `HULL_COBALT_MAINTENANCE=1`; that consent alone does not select
a mode. Help and standalone setup/qualification retain their own dispatch checks.
Standalone `--hull-qualify` qualifies the same default mode when no mode
is set and can run only fixed controls, never a supplied application command.

An unset or empty `HULL_COBALT_NETWORK` selects `provider`,
Antigravity's default. Without a protected installation or the saved provider
settings, the launch stops with setup guidance; managed launchers supply the
saved mode and settings. Install the updated protected wrapper through setup,
or update and requalify a manual restricted installation: changing the entry
script, the shared launcher core `launcher/core.sh` or the agent part
`agent/launcher.sh` invalidates the old qualification identity. Setup prepares
runtime images through the wrapper's build-only `--hull-build`, so every
image carries the `build-inputs-hash` label that launches check. Activation and
last-working-release rollback are unchanged.

Provider mode authorizes CONNECT hostname/address and requires matching SNI in
the initial TLS ClientHello, and in the retried ClientHello after a TLS 1.3
HelloRetryRequest, before forwarding client bytes. TLS 1.2 renegotiation is
encrypted and not inspected. It preserves
end-to-end certificate verification. ECH (including GREASE), missing/malformed or
different names and inspection timeout/overflow fail closed. Encrypted HTTP
Host/authority, shared-service routing and provider forwarding remain opaque;
this does not guarantee exclusive access to your provider account. Allowed
services can still receive session data.

The setup plan names the provider profile used for remote inference.
For the destinations allowed by each profile, see the README. Scripts that drive
the setup prompts should omit the former provider acknowledgement answer.

When you select mirror mode in advanced setup, setup asks you to acknowledge
that approved upstreams can observe the requested paths and timing. Declining
returns to the network choice before preparation. Mirror mode needs a private
egress runtime directory and skips provider policy and authentication
questions. Provider mode can use active mirror profiles alongside CONNECT.

Both setup commands reuse the first mirror acknowledgement in the protected
installation. Approved dependency upstreams can observe request paths and timing.

The candidate image and protected release must both implement
`tls-clienthello-sni-v2`; missing/old enforcement identity fails readiness before
agent startup and candidate activation. Deploy matching code and image together.
Unsupported clients require a supported non-ECH configuration; failures never
trigger unchecked tunneling. A rollback to a historical release also removes
this guarantee; use offline mode if the stronger boundary is required until a
compatible candidate passes. Existing maintenance consent and rollback remain
in force.

Restricted modes admit native Linux and WSL2 x86_64 and Linux aarch64 guests on
Apple Silicon Podman Machine with usable Landlock ABI >= 3,
rootless same-host Unix Netavark/Podman >= 4.9 and standard OCI seccomp, followed
by mandatory local qualification. There are no exact kernel pins or server upper
bounds. Enabled SELinux/AppArmor is permitted without guaranteeing compatibility;
denials stop preparation while policies stay active. Setup diagnoses missing
Podman, UID/GID mappings/helpers, runtime directories and unsupported engines.
Fix those host prerequisites separately. Setup never installs host packages,
uses sudo, edits subordinate-ID mappings, enables lingering, changes WSL init,
disables security policy or silently selects unrestricted networking.

When the verified engine reports SELinux enabled
(`podman info --format '{{.Host.Security.SELinuxEnabled}}'`), the plan lists each
planned state directory, the toolchain library, existing toolchain state
subdirectories under `<shared_dirs_base>/.config/hull-toolchain-state`, and any
existing guest cache roots (`${XDG_CACHE_HOME:-$HOME/.cache}/hull/projects` and
`${XDG_CACHE_HOME:-$HOME/.cache}/hull/mirror`)
that confined containers cannot use yet:
`label for container use (SELinux, container_file_t:s0, recursive): <path>`.
A directory needs no label when it already has the shared container label or
lies on a filesystem mounted with a fixed `context=` option, such as the Podman
machine's host share on a Mac. Applying the basic plan or approving the advanced plan covers the listed labels. After preparing the state directories, setup creates a missing
library, labels each listed directory with `chcon -R -t container_file_t -l s0`
and reports `Labeled for container use (SELinux): <path>` among the persistent
preparation effects. Per-session guest scratch mounts (`/hull-scratch`, ephemeral
home, profile `scratch_dirs`, and `READONLY_STATE=1` scratch caches) use private
`:Z` labels at launch without touching host state, while shared project caches
and the trusted proxy-only mirror cache use `container_file_t:s0`. A failing `chcon` stops setup with its error. Setup also
labels its disposable smoke workspace, which it removes afterwards, and stages
any opted-in host CA bundle as a private `0400` copy in a labeled temporary
directory for `build-ca` image build secrets without relabeling the operator's
CA file. It never lists or labels an operator workspace, and host-sandbox control
directories (`machine.json`, `preferences.json`, `shared/mirrors/`, `shared/acl/`,
`shared/toolchains/`, and `shared/.agents`) remain excluded from writable state
mounts. `container_file_t` is a customizable
type in the targeted policy, so a plain `restorecon` keeps the labels. Rerun
setup after `restorecon -F` or a forced relabel of the operating system has
reset them; launches stop with that guidance until then.
For macOS installation and validation, see the [Apple Silicon guide](macos.md).

Every agent container, in every mode, and every mirror or provider proxy drops all
capabilities and enables no-new-privileges. Setup smoke verifies zero capability
sets, no-new-privileges and the effective agent `memory.max`, `pids.max` and
`cpu.max` in every mode. Egress proxies additionally receive 256 MiB and 128
processes.
Setup adapts to the cgroup v2 controllers the rootless engine delegates
(`podman info --format '{{.Host.CgroupControllers}}'`). Reported controllers
count as delegated only with the `systemd` cgroup manager
(`{{.Host.CgroupManager}}`): a rootless `cgroupfs` engine, such as a Podman
machine on WSL, reports every controller and applies none, so the plan prints
`enforced agent budgets: none` and names the `cgroupfs` manager. A budget whose
controller is not delegated is not enforced: the setup plan, the smoke and every
launch name it, and setup continues without asking. Without `pids`, the process
budget falls back to a per-session process rlimit at the saved value when the
engine kernel (`podman info --format '{{.Host.Kernel}}'`) is Linux 5.14 or
later. The plan then prints
`agent process budget enforced through the process rlimit (1024 tasks of the session user, threads included)`,
and the smoke compares the effective `Max processes` with the saved budget. On
older or unrecognized kernels the plan line names the reason the fallback was
not applied. Enforced budgets are still verified exactly, unenforced ones must
be absent, and the enforced set and the process-budget mechanism are bound into
restricted qualification. Without memory or process budgets an agent can
exhaust host memory or processes for your user; without a CPU budget it can
saturate every CPU. Egress proxy process budgets use the same fallback.
The installed wrapper verifies the effective limits and proxy hardening before
its smoke agent starts. An ignored delegated limit or an incompatible image
makes setup incomplete and preserves the previous working release. Setup never
adds privileges, changes host security policy or removes limits to proceed.

Before activation, setup runs `--hull-qualify` against its protected
candidate using fixed disposable IP/IPC/TLS controls and no real credentials.
Only a complete passing result is published atomically under the release's
private `qualification/` directory. A failed or interrupted candidate keeps the
previous release selected. Authentication remains a separate status.

Rerun setup to install the updated managed launcher and its assets. After
installation, managed restricted launches run the fixed gate when the current
boot or effective inputs need a new report. Launch waits for the gate to pass.
Use standalone `--hull-qualify` with the same mode and environment for
manual installations or diagnostics. Help and unrestricted launches do not
require a report.

For the provider idle-channel fix, rerun `--hull-setup` from the updated
reviewed checkout, which refreshes the images, or approve maintenance and image
refresh in `--hull-advanced-setup`, so both the runtime and proxy images
contain the same updated multiplex receiver. Install the matching
protected release and let normal qualification regenerate reports for its changed
code and immutable image identities; an old report must not be copied or reused.
That earlier fix retained the guard ABI and mux wire version. Relaunch a
session if its preconnected channel has closed. The optional
`bash tests/run-runtime.sh --guard-idle` check documented in `network/README.md`
verifies reuse after a real 305-second pause without authentication. Rollback
uses the retained last-working release and its normal qualification checks;
the previous receiver still has the five-minute inactivity defect.

`hull-ref-22` uses mux protocol 2 and guard revision `abi3-seccomp-mux-v2`.
Refresh the images and guard together using the new checkout's setup and let
setup renew qualification before activation.

Reports bind kernel/boot, ABI, engine/backend/security artifacts, protected code,
immutable images, selected policy/profile, CA trust and hardening. Relevant changes
require requalification. Unobservable active LSM policy state forces a new gate
each ordinary launch rather than unsafe reuse. Missing/stale/unsafe reports and
unavailable required controls block launch; permissions are not repaired.
Setup distinguishes `locally-qualified` from an exact `release-measured` record.
Local success is not a claim about every native distribution, LSM or auth flow.

With host CA trust enabled on SELinux, the confined identity probe reads a
private, labeled, read-only copy of the selected CA bundle and binds the digest
of those bytes into the qualification report. Qualification removes the copy
after the probe, including on failure, and leaves the original bundle untouched.

For restricted launch, setup verifies the selected
same-host rootless Unix service. `default` derives the socket from the current
`XDG_RUNTIME_DIR` (or `/run/user/<uid>`) on every invocation; an explicit
`unix:///absolute/socket` is retained literally. `local` is available for
unrestricted launch. When a restricted mode is chosen and
the saved endpoint is `local`, advanced setup proposes `default` instead. TCP/SSH, named
contexts and implicitly
remote engines remain unsupported. Bind/build paths must exist at their real
absolute paths on that same Linux host, including when running from a container.

When available, advanced setup can run `systemctl --user enable --now podman.socket`
after separate confirmation. The socket is used for host-side launch
operations. Without a working user manager, advanced setup
prints foreground `podman system service --time=0` instructions and stays
incomplete until an endpoint is verified. Basic setup never starts or enables
a service. Neither leaves a background daemon
or repairs an administrator-owned `/run` directory. A service enabled before
later cancellation is reported and retained, since other clients may use it.

Basic setup displays the plan and then applies it, refreshing prepared images
and recompiling the guard where applicable. In advanced setup, review the
settings and image plan before approving preparation; a separate refresh
question allows rebuilding prepared images/guard. Builds and pulls are
host maintenance: their network traffic, including build-time package downloads,
is outside runtime egress filtering even when the chosen session mode is offline.
Applying the basic plan, or advanced consent, grants exact maintenance
authorization only to these preparation commands. It is not saved or enabled
for subsequent ordinary launches.

The runtime image is built from `Containerfile` (the default `recipe` path)
when no suitable image exists, on every basic setup, or when advanced refresh
is approved. The build downloads the
pinned `agy` release artifact and verifies its SHA-512; this traffic is host
maintenance. `container-entrypoint.sh` is installed with the release because the
profile lists it in `install.files`, and qualification binds it.

Every mode needs a runtime image and restricted modes also need the static
guard and its digest manifest. Mirror and provider both need the immutable
proxy image, protected mirror modules and private egress runtime directory.
Provider also needs the selected policy. Setup reuses inspected
artifacts when suitable and prepares missing ones from the existing recipes.
Compiler tools are installed only in the pinned toolchain image. Compilation
uses that immutable image without networking. Failed recipe/package acquisition
does not change pins automatically; resolve the reported maintenance stage and
rerun. Unrestricted mode skips the guard toolchain and proxy. Offline mode
skips the proxy and provider authentication.

Setup also prepares the private session engine image in every mode and
records its immutable ID. It builds from the digest-pinned base in
`launcher/engine/Containerfile` and reuses a matching prepared image.
It derives the engine's seccomp profile from the host's default profile.
The selected engine image and its seccomp profile are bound into restricted
qualification when the session uses the engine. Register library images with
`--hull-toolchain add`. Every new session receives the private engine
unless `HULL_COBALT_ENGINE=0`. See
[Container tests](toolchains.md#container-tests--session-container-engine) for the workspace and
image-store boundaries and systemd prerequisites.

### Dependency mirror profiles

The host command `--hull-mirror` accepts `list`,
`add <profile.json>`, `remove <name>` and `verify [<name>]`.
Verification probes the configured repositories with their trusted HTTPS
and address policies and reports each upstream's result. The private library
is shared across wrappers at `${XDG_DATA_HOME:-$HOME/.local/share}/hull-mirrors`
on native Linux or under `shared/mirrors` in the verified desktop host sandbox
root. Register a reviewed
profile file from the relevant [standalone toolchain repository](toolchains.md#standalone-toolchain-repositories)
or supply a profile matching your repositories and trust policy. Verify it with
`--hull-mirror verify <name>`. `--hull-toolchain add` prints each
recipe's requested profile names and notes after installation.

A custom profile uses JSON with `schema: 1`, `name`, `revision`, a Boolean
`default` and an `upstreams` array. Each upstream declares an `id`, an
`ecosystem` and an HTTPS directory prefix in `base_url`. LAN repositories
also declare approved IP `addresses`. Split repositories can supply multiple
`artifact_bases`, each with its own HTTPS `base_url` and optional LAN address
scope. Go upstreams declare `module_prefixes` and can declare a separate
checksum database origin in `sumdb`: an HTTPS `base_url` with optional LAN
`addresses`, checked under the same rules. Other ecosystems cannot declare
`sumdb`. The profile carries routing information and requires credential-free
upstream access.

On Linux or WSL, keep operator profiles on protected native storage outside
the workspace and state mounts, including the parent workspace selected by
worktree scope. The PowerShell entry also accepts regular profile files on a
local Windows drive, outside writable workspace, worktree, state and entry
directories. The installed library stays on native storage in the machine.

Mirror and provider sessions activate installed default profiles. Projects can
name additional installed profiles in `.hull-mirrors.json` at the workspace
root, using one array such as `{"profiles":["rocky9","al2023"]}`. Eligible
default toolchains can append installed profiles through `registries` in a
schema 2 recipe, including image-only recipes. The launcher deduplicates names,
warns about uninstalled names requested by `.hull-mirrors.json`, silently
omits uninstalled names declared only by toolchain `registries` and displays
the active revisions. Changes apply to subsequent sessions. Reinstall an
updated recipe with `--hull-toolchain add <recipe.json>` to refresh its
`registries` and notes.

The mirror serves bodyless reads at `http://127.0.0.1:18081/mirror/` and
uses verified HTTPS for the upstream hop. Approved repositories can observe
the permitted request paths and timing.

- **DNF** uses an approved mirror URL as `baseurl`, for example
  `http://127.0.0.1:18081/mirror/rocky9/baseos/`. Keep `gpgcheck=1` and the
  target's trusted signing key. Use `repo_gpgcheck=1` for a repository that
  publishes signed metadata. Use the paths and signing keys documented by the
  reviewed distribution profile. A nested container or build step
  uses `--network=host` to reach the session's listener and can use already
  registered images with `--pull=never`.
- **Maven** (`maven-central`) uses the generated Maven 3.9 settings via
  `MAVEN_ARGS` or `mvn --settings /opt/hull-egress/client/maven-settings.xml`.
- **PyPI** (`pypi`) uses the generated `PIP_INDEX_URL` for the local simple
  index. Approve any separate distribution URLs in `artifact_bases`.
- **npm** (`npm`) uses `npm_config_registry` with automatic audits disabled.
  Approve separate tarball prefixes in `artifact_bases` and use a lockfile
  with resolved URLs that match the approved mirror routes.
- **Cargo** (`crates-io`) uses
  `cargo --config /opt/hull-egress/client/cargo.toml fetch` with the
  approved sparse index and crate download prefix.
- **Go** uses the configured `GOPROXY`, approved module prefixes and active
  checksum verification (`GOSUMDB=sum.golang.org`). Choose approved
  `module_prefixes` for the operator's trust policy.
  Public `https://proxy.golang.org/` does not serve
  `/sumdb/sum.golang.org/supported`, so declare `sumdb` with
  `https://sum.golang.org/`. The mirror then answers that path locally with
  `200` and forwards the checksum `latest`, `lookup` and `tile` requests for
  approved modules over verified HTTPS. A Go proxy that serves
  `/sumdb/sum.golang.org/` itself can omit `sumdb`. A `@v/list` or `@latest`
  discovery probe for a strict path-segment ancestor of an approved prefix,
  such as `golang.org/@v/list` when `golang.org/x/text` is approved, receives
  a local `404` without an upstream request. Set `probe_path` on upstreams
  that need an explicit approved index for verification. `verify` also probes
  the `sumdb` `latest` tree head.

A public Go profile, for example, looks like this:

```json
{
  "schema": 1,
  "name": "go",
  "revision": "1",
  "default": false,
  "upstreams": [
    {
      "id": "goproxy",
      "ecosystem": "go",
      "base_url": "https://proxy.golang.org/",
      "probe_path": "golang.org/x/text/@v/list",
      "module_prefixes": ["golang.org/x/text", "github.com/google/uuid"],
      "sumdb": {
        "base_url": "https://sum.golang.org/"
      }
    }
  ]
}
```

## Managed installation and launch

Default paths:

- Installation: `$HOME/.local/lib/hull-cobalt` on native Linux storage.
- Command: `$HOME/.local/bin/hull-cobalt`.
- Egress state: `$HOME/.local/state/hull-cobalt-egress`.
- Optional fresh isolated home: `$HOME/.local/share/hull-cobalt/home`.

Source may be on a Windows mount. Installation and executable guard output
need permission-enforcing native storage with protected ancestors. On the
desktop, default application state uses the verified host sandbox root.
Setup copies an explicit input manifest, never a whole checkout or credentials.
Every manifest input must have LF line endings. Bash cannot run a script with
CRLF line endings. Setup refuses an input that contains a carriage return,
names the file, and creates no release. The repository's `.gitattributes`
keeps scripts LF even when Git for Windows has `core.autocrlf=true`. However, a
clone made before that file existed keeps its CRLF working files. In such a
checkout without local changes, rewrite the files with LF:

```bash
git rm -r -q --cached . && git reset --hard
```

Cloning the repository again works too. `git add --renormalize .` does not
help: it fixes the index, not the working files.
Group/other-writable ancestors, unsafe existing modes and paths overlapping the
writable workspace/worktree/state are rejected without recursive repairs.
An existing safe flat manual installation can coexist with managed releases.
An absent installation directory is created with mode `0700`. An existing
caller-owned `0755` installation root is accepted without changing its mode:
installation code requires write protection, while credential/state directories
and managed releases retain their private permission checks. Invalid ownership
or inaccessible existing roots are diagnosed before maintenance confirmation.

Each `releases/<id>/` contains its runtime/setup/build inputs and private
versioned `setup.json`. `current` selects the active release. Setup holds
`.setup.lock` during preparation/activation and publishes the pointer only after
the candidate smoke check passes. A failed candidate is removed; the last
working release and credential state are preserved. Concurrent setup fails with
a busy message. Remove a stale empty `.setup.lock` only after confirming that
no setup process is active. An unrelated command file or reserved-path symlink
is never overwritten.

Use the absolute completion command, or add its directory to PATH yourself:

```bash
cd /path/to/my-project
"$HOME/.local/bin/hull-cobalt"
"$HOME/.local/bin/hull-cobalt" --hull-shell
"$HOME/.local/bin/hull-cobalt" --hull-setup
"$HOME/.local/bin/hull-cobalt" --hull-advanced-setup
```

Setup does not edit shell startup files. If the command directory is absent from
PATH, the plan and completion output
show a shell-quoted `export PATH=/absolute/command/directory:"$PATH"` command and
suggest adding that line to the appropriate shell startup file for persistence.
The managed command loads validated
non-secret JSON and execs the installed wrapper; preferences are never sourced
as shell code. It preserves current directory, stdin, arguments, terminal and
exit/signal handling. Settings provide defaults only for variables absent from
the environment. Explicit values, including empty values, take precedence and
must pass normal validation. A nonempty `HULL_COBALT_CONFIG_DIR` conflicts with an
isolated home; unset it deliberately rather than expecting setup to discard it.

The installation and command remain outside writable mounts on every managed
launch, including unrestricted mode. A future worktree parent containing them
is rejected with relocation guidance. Rerun `--hull-advanced-setup` to change saved workspace
scope, or invoke the installed wrapper directly for per-invocation choices.
The invoked command's own path is checked as well as the configured path,
including relative invocation, copied dispatchers and symlink aliases. A command
or alias inside the effective writable workspace/state is rejected before launch.
When setup changes the managed command path, it retires the previous owned
command after publishing the new one. A retirement/publication failure restores
the previous activation and leaves the previous command intact. The plan names
the command to be retired; unrelated files are never removed.

Existing dispatchers from before this path-check protocol are upgraded
atomically by setup. Such a dispatcher can still request help/setup, but normal
launch against the new helper fails closed until the upgrade. Run setup from the
updated checkout to install both matching components; no image refresh is needed.
Direct `hull-cobalt.sh` retains its existing environment-based behavior and
does not load a global configuration. Managed help bypasses preferences and
Python, including when preferences are corrupt. Setup rerun uses saved choices;
to repair invalid JSON, first review/restore the affected file or use a reviewed
checkout and a different installation root.

Rerunning from the installed command reconfigures that installed source version.
To install updated source, run setup from the reviewed updated checkout and
select the same installation root. Runtime images use distinct candidate tags;
proxy, engine and toolchain references are immutable IDs. An explicitly
authorized ordinary `--hull-build` still operates on the selected named runtime
image and is separate from setup's release transaction.

Shared host stores are not guaranteed backward-compatible across Hull upgrades.
All Hull wrappers on a host share the toolchain library (`hull-toolchains` and
host-saved recipe snapshots on macOS/Windows), dependency mirror profiles
(`hull-mirrors`), and project egress ACLs (`hull-acl`). Before upgrading Hull to
a new version, remove existing entries from each shared store; after upgrading,
reload them:

```bash
# Before upgrading Hull:
hull-cobalt --hull-toolchain list
hull-cobalt --hull-toolchain remove <name>
hull-cobalt --hull-mirror list
hull-cobalt --hull-mirror remove <name>
# In each project directory that defines ACLs:
hull-cobalt --hull-acl list
hull-cobalt --hull-acl remove <id>

# After upgrading Hull (run setup from the reviewed updated checkout):
hull-cobalt --hull-toolchain add <recipe.json>
hull-cobalt --hull-mirror add <profile.json>
# In each project directory that needs ACLs:
hull-cobalt --hull-acl add <rule>
```

On macOS and Windows, `--hull-toolchain remove <name>` also deletes the
matching host-saved recipe snapshot under `~/.config/hull/shared/toolchains/`.
Removing entries from these stores never touches wrapper credentials, project
files, or persistent toolchain state (`~/.config/hull-toolchain-state/` on
Linux/WSL, or `~/.config/hull/shared/.config/hull-toolchain-state/` on macOS and
Windows).

The first release whose session engine runs nested containers on the kernel's
overlay file system needs the toolchain image store rebuilt once. Earlier
releases wrote the store's layers for fuse-overlayfs, which containers/storage
records as `true` in `.images/storage/overlay/.has-mount-program` inside the
library. Before it prepares anything, setup checks that marker:

- With no installed toolchain listing an image, setup lists the deletion of the
  old store in its plan and deletes it after your consent, once no session
  engine uses it. The next image toolchain you add creates the store again.
- On macOS and Windows, with image toolchains installed, setup stops. Close the
  wrapper sessions, remove the dedicated machine (`podman machine stop hull`,
  then `podman machine rm hull` for the default machine name), and rerun setup:
  it recreates the machine and offers to restore the toolchains saved on the
  host. Everything inside the machine can be recreated this way, except local
  images: setup names the toolchains that use one, and the restore reports
  them. Build each of those images again in the new machine, for example with
  the kit that built it, and add the recipe that build writes with
  `--hull-toolchain add <recipe.json>`; then run `--hull-toolchain restore`
  again for the toolchains that require them.
- On native Linux, with image toolchains installed, setup stops and names them.
  Remove them with `--hull-toolchain remove <name>`, which the installed release
  still runs, rerun setup, and add them again with
  `--hull-toolchain add <recipe.json>`.

Until the store is rebuilt, `--hull-toolchain add`, `restore` and `verify`
refuse image toolchains, and sessions start their container engine without
the library's image store and warn. Rolling back to an earlier release keeps
working, because its engine reads the new store; its toolchain command marks
the store `true` again, though, so moving forward afterwards needs the rebuild
once more.

The previous release is retained. For rollback, stop setup updates, take the
same installation lock, inspect the previous release and its `setup.json`, then
atomically replace `current` with a symlink to that release. Alternatively run
the prior manual wrapper with its explicit environment. Never delete state to
roll back. Automatic pruning is not provided. A setup that does not activate
its candidate, because it failed, was cancelled or was interrupted, removes the
`setup-<release>` tags it created for that candidate (runtime, engine, proxy,
toolchain), including the tags it added to images it reused. It keeps every
other name of those images, and reports an image left without a name with
`podman image rm <id>`. Enabled user sockets and other
persistent effects remain and are reported; setup does not remove shared
engine resources or undo service enablement automatically.

Each wrapper owns its setup image IDs. Setup labels the proxy, engine and
guard toolchain images it builds with `io.hull.product=<wrapper>`, so different
wrappers on the same Podman engine get distinct immutable image IDs while
Podman still shares their underlying filesystem layers on disk. Multiple
releases of the same wrapper can still share an image ID when build inputs are
unchanged, and pre-migration installations built before this label existed may
still share an unlabeled image ID across wrappers until setup reruns (causing
`podman ps` to display another wrapper's tag for those older containers). Setup
records these images by immutable ID, so a launch always uses the image its
release recorded. To inspect the immutable image ID of each running container
and every tag naming an image:

```bash
podman ps --format '{{.Names}}  {{.ImageID}}'
podman image inspect --format '{{.RepoTags}}' <id>
```

Tags of older releases, of earlier runs that ended before the cleanup rule
above, or of killed runs can remain. Setup does not remove them on its own,
because an image may be in use by any installation root of any wrapper on the
same Podman engine. A `setup-*` tag can be removed by hand only when no release
names it and no release records its image ID, in every installation root of
every wrapper that uses that engine. Run the commands below where the
installations and their images are: on Linux and WSL as the user who ran setup,
and on macOS and Windows inside the machine (`podman machine ssh hull`). The
glob covers the default installation roots, `~/.local/lib/<wrapper>`; add
`<root>/releases/*/setup.json` for every other root, which the `installation=`
line of its managed command names. The commands change nothing: they print the
tags that can be removed, and stop when they find no release.

```bash
(
  files=(~/.local/lib/hull-*/releases/*/setup.json)   # add the other roots here
  [[ -f ${files[0]} ]] || { echo 'No setup.json found: run this where setup installed the wrappers.' >&2; exit 1; }
  keep=$(grep -hoE '"(image|image_id|proxy_image|engine_image|toolchain_image)": "[^"]+"' "${files[@]}" \
      | cut -d'"' -f4 | sed 's/^sha256://')
  podman images --format '{{.Repository}}:{{.Tag}}' | grep ':setup-' | while read -r tag; do
      id=$(podman image inspect --format '{{.Id}}' "$tag") && [[ -n $id ]] || continue
      grep -qxF -e "$tag" -e "${id#sha256:}" <<<"$keep" || printf '%s\n' "$tag"
  done
)
```

Remove each printed tag with `podman untag <tag> <tag>`. Untagging removes only
that name: an image left without names stays until `podman image rm <id>` or a
prune deletes it. Do not remove an image by ID with `podman image rm --force`,
which deletes it for every release or pre-migration installation that records it.

If rolling back across a command-path or dispatcher-protocol change, restore
the matching command/configuration as well; changing only `current` does not
recreate a retired command or adapt an older launch helper's interface.

## macOS and Windows with Podman Machine

The desktop launchers use the dedicated rootless `hull` Podman Machine
by default. Setup creates it if missing. The first wrapper starts the stopped
machine, concurrent wrappers share it, and the last session stops it. If
another Podman Machine is running, stop it before using the dedicated one.

| Host | Setup command from the checkout | Host sandbox data root |
| --- | --- | --- |
| macOS | `./hull-cobalt.sh --hull-setup` | `~/.config/hull` |
| Windows | `.\hull-cobalt.ps1 --hull-setup` | `%USERPROFILE%\.config\hull` |

Shared mode mounts `hull-cobalt/config/` under that root at
`/hull-home/.gemini`. Isolated mode defaults to
`hull-cobalt/state/` and mounts it at `/hull-home`.
macOS shares the data through `virtiofs` at the same path. Windows verifies
the user-only NTFS ACL and path before mapping the directory through `drvfs`.

The root also holds `machine.json`, portable non-secret settings in
`hull-cobalt/preferences.json`, library profiles in
`shared/mirrors/`, and saved toolchain recipes in `shared/toolchains/`.
The protected release, qualification reports, images, extracted toolchains and
toolchain OCI store live in the machine. After recreating it, rerun setup to
prepare those assets and load the saved preferences. Setup offers to restore
missing toolchains from the saved recipes after activation. To restore them
later, use the managed command with `--hull-toolchain restore`.

On macOS, run the installed command from a project directory after setup.
Use `HULL_COBALT_MACOS_MACHINE` to select another machine.
See the [macOS guide](macos.md) for Apple Silicon requirements, PATH setup,
resources and volume sharing.

### Windows setup and install

Use an LF checkout on a Windows drive and run setup in an interactive
PowerShell terminal. The Windows entry discovers the machine's WSL distribution
and non-root user through Podman. Set `HULL_COBALT_WINDOWS_MACHINE`
to select another machine, `HULL_COBALT_WSL_DISTRO` or
`HULL_COBALT_WSL_USER` for an explicit guest selection, and
`HULL_COBALT_WSL_INSTALLATION` for a custom native installation path.
WSL manages VM resources and drives.

Setup and launch run inside the machine's systemd namespaces with its rootless
Podman service. If a distribution started through `wsl.exe` lacks its user
runtime directory, terminate it with `wsl --terminate <distro>` and retry
through the wrapper. The guest user needs passwordless `sudo` to enter those
namespaces.

`.\hull-cobalt.ps1 --hull-install` copies the setup inputs and
Windows scripts to `%LOCALAPPDATA%\Programs\hull-cobalt`, adds that
folder to the user `PATH`, and runs basic setup from that copy. The installed
command also accepts `--hull-advanced-setup`.

Start Antigravity from a Windows project directory. For the `account` method,
choose Google sign-in in interactive `agy`, open the printed URL in a browser,
and enter the code in the terminal. Advanced setup can offer to start that
session. For the saved `gemini` method, set `$env:GEMINI_API_KEY` before
launch and select the Gemini model provider as described in
[Antigravity authentication](antigravity.md#authentication-and-persistent-state).

See the [Windows guide](windows.md) for host CA import, path and ACL
diagnostics, and drive-letter paths for toolchain recipes and mirror profiles.

## Readiness and authentication

Setup smoke-checks the actual installed wrapper with the selected state, network
and CA settings, without credentials in its environment or a model request. It
checks the `agy` executable and that `HULL_COBALT_CONFIG_DIR` names a writable
configuration directory (`/hull-home/.gemini`) in the session; restricted smoke also exercises enforced Unix
socket denial, direct egress denial, own-loopback/pair compatibility and, for
mirror and provider modes, the confined egress controls. ABI query success alone is not
accepted. Failure prevents activation and returns nonzero.

Completion distinguishes:

| Result | Meaning |
| --- | --- |
| `Sandbox: ready`, authentication pending | Installation/smoke passed; login/key configuration still needs user action. Setup returns zero. |
| `Sandbox: ready`, authentication not applicable | An offline or mirror sandbox is usable without provider authentication. |
| setup incomplete | A prerequisite/preparation/smoke step failed. Setup returns nonzero and leaves the last activated release selected. |

For the `account` method, `agy` has no login command: Google sign-in happens in
its own interactive session. The profile therefore declares empty `login_args`.

Basic setup never asks to sign in and starts no `agy` session. It reports
`Authentication: pending`, says that existing shared account credentials may
already be usable, and prints `Next authentication action: <command> (sign in
inside the interactive session, or reuse your selected existing account
state).` The command is the managed command on Linux, the Mac command on macOS
or `hull-cobalt.ps1` on Windows. Start it from a project directory
and complete the URL and code flow below in `agy`. If the selected state
already holds a sign-in, `agy` reuses it.

Advanced setup asks `Run Antigravity account sign-in now? It opens Antigravity
interactively; exit it when signed in.` Accepting starts the installed wrapper
with no `agy` arguments, in a private scratch workspace, with the saved mode,
state and CA settings. Choose Google OAuth, open the printed URL in a host
browser and enter the code in the terminal; then exit `agy`. Setup reports
`verified (... interactive sign-in session exited successfully; no model
request tested)`: it cannot observe whether sign-in succeeded, only that the
session ended normally. When you decline or the session fails, setup reports
authentication as pending and prints the managed command to start for sign-in.
Tokens are stored as files in the selected state (no keyring), protected by
Unix permissions only. No port is published and no host-network exception is
added.

For the `gemini` method setup finishes with `Authentication pending. Supply
GEMINI_API_KEY`. It does not collect or save the key and makes no model request.
Provider launches forward the key only with the `gemini-api` profile, by name;
select `modelProvider: gemini` in the Antigravity settings (see the README).
Offline, mirror and unrestricted sessions forward no key unless
`HULL_COBALT_ENV_VARS=GEMINI_API_KEY` lists it.

The wrapper reclassifies Podman 4.3's successful `Should restart: false` message
as informational (`INFO[...]` or `level=info`), preserving its timestamp and
message. All other stderr bytes, including actual restart-check errors, remain
unchanged; interactive prompts do not wait for a newline. The host-side adapter
is installed by setup and its owned process shares the wrapper shutdown budget.
Legacy direct unrestricted installations lacking host Python or the adapter keep
their original Podman diagnostics instead of gaining a Python prerequisite.

## Verification

Synthetic tests use fake engines, PTYs and disposable native state:

```bash
python3 -m unittest discover -s tests -p test_setup.py -v
python3 -m unittest discover -s tests -p test_setup_wrapper.py -v  # Antigravity's profile through its wrapper
bash tests/run-runtime.sh --setup       # container-provided Python/native storage
bash tests/run-runtime.sh --setup-runtime  # opt-in real rootless setup acceptance
bash tests/run-runtime.sh --qualification  # installed-path gate and report checks
```

Runtime checks use existing prepared images, disposable installation/state and
an existing same-host service; they do not enable user services or access real
credentials. Real systemd activation and optional real login require a user to
accept their respective advanced setup prompts. Record unexercised variants as unavailable
in `docs/validation.md` and retain the optional status of a real API-key request.

The `container-setup` requirement coverage is:

| Requirement | Verification |
| --- | --- |
| Dedicated interactive setup invocation | PTY early-dispatch, mixed-argument/pipeline rejection and help precedence tests for both setup commands and their combination |
| Basic setup questions and defaults | Basic prompt-sequence unit tests with fixed resource and CA defaults and the machine CA label; Antigravity basic PTY plan (`provider`, `account`, `google-account`, `yolo: True`, shared `.gemini`) with no advanced question |
| Workflow questionnaire with explicit defaults | Default/retry/conflict advanced PTY checks and saved-choice rerun; basic rerun over saved unrestricted preferences and over a saved `gemini` method |
| Setup without a launch service offers only unrestricted networking | Probe order and user-manager unit tests; confirmed, declined and saved-offline advanced questionnaires; real-wrapper PTY run with a failing `systemctl`; basic refusal without a verified service, prompt or mutation |
| Optional authority requires deliberate selection | Questionnaire, separate service confirmation and saved worktree and TTY checks; basic `HULL_COBALT_YOLO` plan |
| Provider setup summary | The setup plan names the effective provider profile. |
| Mirror upstream visibility acknowledgement | Advanced PTY decline, recorded acceptance, rerun without the notice and provider setup without an extra question |
| Saved delegation preferences are migrated | Old schema migration and managed-launch refusal tests |
| Installed host prerequisites only | Missing command, unsupported context/platform and strict failed/malformed engine-response tests |
| User-scoped Podman service preparation | Synthetic accepted/declined/unavailable systemd and exact-endpoint tests; basic endpoint selection without socket activation; real existing-service reuse |
| Reviewed setup mutations and maintenance | Declined advanced plan has no filesystem/image mutation; basic forced refresh keeps `current` after an injected failure; scoped maintenance/environment tests |
| Protected complete installation | Native manifest copy from Windows checkout; path/ancestor/overlap/state/privacy checks |
| Installation inputs with carriage returns are refused | CRLF manifest input refused before a release exists, with the LF re-checkout command |
| Mode-specific image and guard preparation | Inspection, recipe pin, build failure and guard preflight tests, with live smoke checks for the selected mode |
| Persistent non-secret managed launch preferences | Schema/privacy/secret rejection, empty overrides, argv/stdin/cwd/TTY/status/signal and future-mount tests |
| Credential-preserving authentication assistance | Synthetic empty-`login_args` session success/failure/cancellation, declined offer and absent-key cases; basic pending `account` action without a prompt on Linux and Windows; real advanced setup transcripts with the offer declined and accepted (TUI quit without signing in); real sign-in operator-run |
| Verified readiness with separate authentication status | Actual installed guard, proxy deny path, CA off/on, version/shell and explicit pending/not-applicable results |
| Repeatable setup with owned recovery | Lock/publication/interruption/container cleanup tests; real rerun and failed-candidate rollback |

Adversarial regression checks additionally cover managed-command relocation,
retirement failure/rollback, legacy dispatcher upgrade and writable aliases.
Timeout checks include an already-exited group leader and a descendant that
closes pipes on TERM while continuing to run. Tests use a separate Linux
subreaper to collect their own orphaned descendants without leaving zombies.
