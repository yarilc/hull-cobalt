# Interactive sandbox setup

The durable contract is [container-setup](../openspec/specs/container-setup/spec.md).
It is copied unchanged from `sandbox-container` at tag `sandbox-ref-55`
(`setup/`); Antigravity values come from `agent/profile.json`. The archived change
`openspec/changes/archive/<date>-add-container-setup/` retains the design, tasks
and delta specifications.

Rerun `--container-setup` after upgrading: basic setup refreshes the matching
runtime, proxy, guard and session engine and renews qualification without a
separate question. `--container-advanced-setup` reviews every choice and asks
before refreshing. The Windows entry runs both setup commands inside the Podman
machine. The operator
manages file and image toolchains on the host with `--container-toolchain`.
Setup re-verifies installed toolchains
whose recorded base differs from the prepared runtime image. A failed
recheck is reported and leaves that toolchain's default environment disabled.
See [Toolchains](toolchains.md).

Setup is the mandatory first step for new users. Run
`bash ./antigravity-container.sh --container-setup` from a reviewed checkout,
as the non-root Linux/WSL user who will use the sandbox. Podman and its rootless
dependencies must already be installed. Host Python 3, Bash and GNU coreutils
are also required. `--container-advanced-setup` has the same requirements.
Both setup commands need terminal stdin/stdout; redirected answers and
combinations with the other setup command, launch flags or `agy` arguments are
rejected. Help is always available through `--container-help` without loading
preferences or using Podman.

## Choices and preparation

Use `--container-setup` for routine installation. Press Enter to accept a
default.

| Question | Default |
| --- | --- |
| Agent memory limit | `4g` |
| Agent CPU limit | `2` |
| Agent process limit | `512` |
| Trust a host CA bundle? | `no` |
| CA bundle file, if trust is enabled | `/etc/ssl/certs/ca-certificates.crt` |

The resource and CA defaults are the same on every run. On Windows and macOS,
the CA file must be readable inside the Linux Podman Machine, and the prompt
says so. Setup checks that the file is readable before it prepares images.

Basic setup makes the other choices for you:

- **Network:** `provider`, Antigravity's default. On first use in an
  installation it asks for the provider acknowledgement described below.
- **Authentication:** a saved `gemini` method is kept; otherwise `account`,
  which selects the protected `google-account` profile. `gemini` selects
  `gemini-api`. Setup never asks for a key, password or token.
- **Permission bypass:** on. Basic setup saves `ANTIGRAVITY_YOLO=1`, which adds
  `agy --dangerously-skip-permissions` to every managed `agy` launch. To keep
  `agy`'s approvals, use `--container-advanced-setup` and answer no.
- **State:** on a fresh installation, the shared host `~/.gemini`; on rerun,
  the saved shared or isolated state.
- **Other settings:** the current workspace only on a fresh installation, then
  the saved worktree scope, installation, command and runtime paths and session
  lifetime (`0` on a fresh installation).
- **Service and maintenance:** a verified same-host Podman service (below).
  Basic setup shows the plan and applies it, refreshing prepared images and
  recompiling the guard, without refresh or apply questions.
- **Sign-in:** not offered. See
  [Readiness and authentication](#readiness-and-authentication).

A basic rerun over an installation saved in offline, mirror or unrestricted
mode switches it to `provider`. Use `--container-advanced-setup` to keep another
mode.

Run `--container-advanced-setup` to choose everything yourself. Its prompts
cover network access, the authentication method when applicable, shared or
fresh isolated state, permission bypass, worktree scope, host CA trust, session
lifetime, installation/command paths, the Podman endpoint and maintenance. On
Windows and macOS the path prompts say which paths are inside the Linux machine.
First-run advanced setup defaults to provider mode with the `account` method,
shared state, permission bypass off, current workspace only and CA trust off.

The advanced state question follows the reference. `shared` (the first-run default)
mounts the host `~/.gemini` (or the directory you select) below an ephemeral
home: only `.gemini` persists, and `agy` files under `~/.config/antigravity`
(plugin secrets, user scope) last only for the session. Other tools that use
`~/.gemini`, such as Gemini CLI, share their files with the sandbox. **If you
also use Gemini CLI, choose `isolated`**; its default directory is
`~/.local/share/antigravity-container/home`. Direct launches with
`ANTIGRAVITY_CONTAINER_STATE_DIR` unset or empty use the shared `~/.gemini`.

The advanced permission-bypass question saves `ANTIGRAVITY_YOLO=0` or `1`; `1` adds
`agy --dangerously-skip-permissions` to every managed `agy` launch. It proposes
the saved choice, which is `1` after a basic setup.
Accept defaults with Enter; invalid choices are requested again. Advanced
setup offers existing saved choices for review on rerun, including a previously
selected offline or mirror mode. The managed launcher applies the saved network choice. A direct
invocation with `ANTIGRAVITY_CONTAINER_NETWORK` unset or empty selects `provider`;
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
for basic setup` and names `--container-advanced-setup`. It never enables a
service, never falls back to unrestricted and leaves the installation
unchanged.

Before the network question, advanced setup makes the same check. It also
checks whether a usable systemd user manager
(`systemctl --user show-environment`) could start the user `podman.socket`.

In a Podman machine distribution on WSL both checks succeed only inside the
PID and mount namespaces of the machine's systemd, where the Windows entry runs
setup ([Windows with Podman machine](#windows-with-podman-machine)). In a plain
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
`Agent CPU limit` and `Agent process limit`. Basic setup proposes `4g`, `2` and
`512` on every run and keeps the saved session lifetime without asking.
Advanced setup asks after the worktree question, proposes the saved values
(the same defaults on a first run) and also asks `Session lifetime in seconds, 0
disables` (default `0`). Invalid answers are explained and asked again; `0`,
`-1`, `max` and unitless memory are rejected, so a budget cannot be disabled.
The setup plan lists all four values. They are saved in schema 3 preferences and
supplied by the managed launcher as `ANTIGRAVITY_CONTAINER_MEMORY_LIMIT`,
`ANTIGRAVITY_CONTAINER_CPU_LIMIT`, `ANTIGRAVITY_CONTAINER_PIDS_LIMIT` and
`ANTIGRAVITY_CONTAINER_RUN_TIMEOUT` unless those are exported. Smoke and
qualification use the saved values. To change a budget, rerun setup. Basic
setup proposes `4g`, `2` and `512` again on every run, so enter a custom value
again or use `--container-advanced-setup`, which proposes the saved values; an
exported different value makes restricted launches stop until
`--container-qualify` is run with the same environment. Preferences saved by an
earlier release without budgets are read with the default budgets proposed.
Setup accepts schema 1 and 2 preferences and removes saved host Podman
delegation and its socket override on rerun. A managed launch with active
saved delegation asks for setup before any engine query.

Setup smoke, qualification and the optional advanced sign-in run in a private temporary
workspace, never in the directory from which setup was started. Ordinary
launches refuse sensitive workspace roots such as `/`, your home, system
directories and WSL drive roots unless exact
`ANTIGRAVITY_CONTAINER_ALLOW_UNSAFE_WORKSPACE=1` is set.

Operators can still invoke a manually prepared wrapper with explicit `offline`,
`provider` or `unrestricted` mode. All existing prerequisites, protected paths,
qualification and authority checks apply. Image maintenance additionally
requires exact `ANTIGRAVITY_CONTAINER_MAINTENANCE=1`; that consent alone does not select
a mode. Help and standalone setup/qualification retain their own dispatch checks.
Standalone `--container-qualify` qualifies the same default mode when no mode
is set and can run only fixed controls, never a supplied application command.

An unset or empty `ANTIGRAVITY_CONTAINER_NETWORK` selects `provider`,
Antigravity's default. Without a protected installation or the saved provider
settings, the launch stops with setup guidance; managed launchers supply the
saved mode and settings. Install the updated protected wrapper through setup,
or update and requalify a manual restricted installation: changing the entry
script, the shared launcher core `launcher/core.sh` or the agent part
`agent/launcher.sh` invalidates the old qualification identity. Setup prepares
runtime images through the wrapper's build-only `--container-build`, so every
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

Selecting provider mode prints a residual-exfiltration notice listing the hosts
of each method (`account: oauth2.googleapis.com, cloudcode-pa.googleapis.com,
daily-cloudcode-pa.googleapis.com, www.googleapis.com, aicode.googleapis.com,
www.gstatic.com, play.googleapis.com`; `gemini:
generativelanguage.googleapis.com`) and asks `Acknowledge that allowed
provider hosts can receive data sent with foreign credentials? (yes/no)`.
Destination binding cannot tell your credentials from attacker-supplied ones,
so a prompt-injected agent can send workspace data to an allowed host with a
foreign Gemini API key or Google account. Answering `no` returns to the
network-mode question in advanced setup and stops basic setup before any
preparation; no other mode is chosen for you. Only offline mode removes
this channel; see
[Residual exfiltration](network-contract.md#residual-exfiltration-to-allowed-services).

When you select mirror mode in advanced setup, setup asks you to acknowledge
that approved upstreams can observe the requested paths and timing. Declining
returns to the network choice before preparation. Mirror mode needs a private
egress runtime directory and skips provider policy and authentication
questions. Provider mode can use active mirror profiles alongside CONNECT.

Setup asks for each acknowledgement once per installation. After an explicit
yes it records the mode in `<installation>/network-acknowledgements.json`, a
private file in the protected installation root, outside the releases. Both
setup commands read the record and skip the notice for a recorded mode, also
after a failed refresh, a cancelled run or a rollback. Provider and mirror are
recorded independently: accepting one does not cover the other. A saved
provider or mirror preference without the record does not count as acceptance,
so an installation from an earlier release asks once more. The record is setup
state only; launches neither read it nor gain authority from it.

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

On SELinux engines, setup lists any wrapper-owned state directories and
toolchain library that need a container label. When it applies the basic plan,
or after advanced apply consent, it applies
`container_file_t:s0` and reports the changes. It labels its own disposable
smoke workspace, and operator workspaces keep their existing labels. For macOS
installation and validation, see the [Apple Silicon guide](macos.md).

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
`agent process budget enforced through the process rlimit (512 tasks of the session user, threads included)`,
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

Before activation, setup runs `--container-qualify` against its protected
candidate using fixed disposable IP/IPC/TLS controls and no real credentials.
Only a complete passing result is published atomically under the release's
private `qualification/` directory. A failed or interrupted candidate keeps the
previous release selected. Authentication remains a separate status.

Existing managed installations must rerun setup. Manually prepared installations
can invoke `--container-qualify` alone with their existing explicit environment
configuration; this command never starts an ordinary `agy` session or grants
maintenance. Help and unrestricted launches do not require a report.

For the provider idle-channel fix, rerun `--container-setup` from the updated
reviewed checkout, which refreshes the images, or approve maintenance and image
refresh in `--container-advanced-setup`, so both the runtime and proxy images
contain the same updated multiplex receiver. Install the matching
protected release and let normal qualification regenerate reports for its changed
code and immutable image identities; an old report must not be copied or reused.
That earlier fix retained the guard ABI and mux wire version. Relaunch a
session if its preconnected channel has closed. The optional
`bash tests/run-runtime.sh --guard-idle` check documented in `network/README.md`
verifies reuse after a real 305-second pause without authentication. Rollback
uses the retained last-working release and its normal qualification checks;
the previous receiver still has the five-minute inactivity defect.

`sandbox-ref-55` uses mux protocol 2 and guard revision `abi3-seccomp-mux-v2`.
Refresh the images and guard together using the new checkout's setup and let
setup renew qualification before activation.

Reports bind kernel/boot, ABI, engine/backend/security artifacts, protected code,
immutable images, selected policy/profile, CA trust and hardening. Relevant changes
require requalification. Unobservable active LSM policy state forces a new gate
each ordinary launch rather than unsafe reuse. Missing/stale/unsafe reports and
unavailable required controls block launch; permissions are not repaired.
Setup distinguishes `locally-qualified` from an exact `release-measured` record.
Local success is not a claim about every native distribution, LSM or auth flow.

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
`--container-toolchain add`. New sessions receive the private engine when
their enabled library contains images. See
[Container tests](toolchains.md#container-tests--session-container-engine) for the workspace and
image-store boundaries and systemd prerequisites.

### Dependency mirror profiles

The host command `--container-mirror` accepts `list`,
`add <profile.json>`, `remove <name>` and `verify [<name>]`.
Verification probes the configured repositories with their trusted HTTPS
and address policies and reports each upstream's result. The private library
is shared across wrappers at `${XDG_DATA_HOME:-$HOME/.local/share}/sandbox-mirrors`
on native Linux storage, including inside a Podman machine. Register a reviewed
profile file from the relevant [standalone toolchain repository](toolchains.md#standalone-toolchain-repositories)
or supply a profile matching your repositories and trust policy. Verify it with
`--container-mirror verify <name>`. `--container-toolchain add` prints each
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
name additional installed profiles in `.sandbox-mirrors.json` at the workspace
root, using one array such as `{"profiles":["rocky9","al2023"]}`. Eligible
default toolchains can append installed profiles through `registries` in a
schema 2 recipe, including image-only recipes. The launcher deduplicates names,
warns about uninstalled names requested by `.sandbox-mirrors.json`, silently
omits uninstalled names declared only by toolchain `registries` and displays
the active revisions. Changes apply to subsequent sessions. Reinstall an
updated recipe with `--container-toolchain add <recipe.json>` to refresh its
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
  `MAVEN_ARGS` or `mvn --settings /opt/sandbox-egress/client/maven-settings.xml`.
- **PyPI** (`pypi`) uses the generated `PIP_INDEX_URL` for the local simple
  index. Approve any separate distribution URLs in `artifact_bases`.
- **npm** (`npm`) uses `npm_config_registry` with automatic audits disabled.
  Approve separate tarball prefixes in `artifact_bases` and use a lockfile
  with resolved URLs that match the approved mirror routes.
- **Cargo** (`crates-io`) uses
  `cargo --config /opt/sandbox-egress/client/cargo.toml fetch` with the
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

- Installation: `$HOME/.local/lib/antigravity-container` on native Linux storage.
- Command: `$HOME/.local/bin/antigravity-container`.
- Egress state: `$HOME/.local/state/antigravity-egress`.
- Optional fresh isolated home: `$HOME/.local/share/antigravity-container/home`.

Source may be on a Windows mount; installation, private state and executable
guard output need permission-enforcing native storage with protected ancestors.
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
"$HOME/.local/bin/antigravity-container"
"$HOME/.local/bin/antigravity-container" --container-shell
"$HOME/.local/bin/antigravity-container" --container-setup
"$HOME/.local/bin/antigravity-container" --container-advanced-setup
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
must pass normal validation. A nonempty `ANTIGRAVITY_CONTAINER_CONFIG_DIR` conflicts with an
isolated home; unset it deliberately rather than expecting setup to discard it.

The installation and command remain outside writable mounts on every managed
launch, including unrestricted mode. A future worktree parent containing them
is rejected with relocation guidance. Rerun `--container-advanced-setup` to change saved workspace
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
Direct `antigravity-container.sh` retains its existing environment-based behavior and
does not load a global configuration. Managed help bypasses preferences and
Python, including when preferences are corrupt. Setup rerun uses saved choices;
to repair invalid JSON, first review/restore the affected file or use a reviewed
checkout and a different installation root.

Rerunning from the installed command reconfigures that installed source version.
To install updated source, run setup from the reviewed updated checkout and
select the same installation root. Runtime images use distinct candidate tags;
proxy references are immutable IDs. An explicitly authorized ordinary
`--container-build` still operates on the selected named runtime image and is
separate from setup's release transaction.

The previous release is retained. For rollback, stop setup updates, take the
same installation lock, inspect the previous release and its `setup.json`, then
atomically replace `current` with a symlink to that release. Alternatively run
the prior manual wrapper with its explicit environment. Never delete state to
roll back. Automatic pruning is not provided. A setup that does not activate
its candidate, because it failed, was cancelled or was interrupted, removes the
`setup-<release>` tags it created for that candidate (runtime, guard toolchain,
proxy and session engine). It keeps every other name of those images, and reports an image left
without a name with `podman image rm <id>`. Enabled user sockets and other
persistent effects remain and are reported; setup does not remove shared
engine resources or undo service enablement automatically.

Tags of earlier runs that ended before this rule, or that were killed, can
remain. Several installation roots share one image repository, so setup does
not remove them on its own. To remove them by hand:

```bash
podman images --format '{{.Repository}}:{{.Tag}}' | grep ':setup-'
cat <installation>/releases/*/setup.json | grep '"image"'   # for every installation root
podman untag <tag> <tag>   # only for a tag that no setup.json names
```
If rolling back across a command-path or dispatcher-protocol change, restore
the matching command/configuration as well; changing only `current` does not
recreate a retired command or adapt an older launch helper's interface.

## Windows with Podman machine

On Windows, setup runs from the checkout through the PowerShell entry, in an
interactive window. Use basic setup for routine installation, or advanced setup
to review every choice:

```powershell
.\antigravity-container.ps1 --container-setup
.\antigravity-container.ps1 --container-advanced-setup
```

The entry first checks these things, and stops with status 1 when one fails:

- `antigravity-container.sh`, `launcher/core.sh`, `agent/launcher.sh` and
  `launcher/windows/enter.sh` have LF line endings; the message names the
  first file with CRLF and the command above;
- the WSL distribution is registered: `podman-machine-default`, or
  `ANTIGRAVITY_CONTAINER_WSL_DISTRO`;
- the distribution is running: start the machine with Podman Desktop or
  `podman machine start`. The entry never starts it with `wsl.exe`;
- the user's runtime directory `/run/user/<uid>` exists and is writable in the
  distribution. Podman creates it when it starts the machine. A distribution
  that `wsl.exe` alone started lacks it, and no `podman` command works there
  (status 125). Run `wsl --terminate podman-machine-default`, then start the
  machine with Podman.

It then runs the selected command, for example
`bash antigravity-container.sh --container-setup`, inside that
distribution as its user (`user`, or `ANTIGRAVITY_CONTAINER_WSL_USER`), starting in
the checkout's drive mount, for example `/mnt/c/Work/antigravity-container`.

Setup runs through the checkout's `launcher/windows/enter.sh`. The machine runs
systemd, its user manager and the Podman service in PID and mount namespaces
of their own; its login shells enter them with `/usr/local/bin/enterns`.
The helper enters them the same way:

- `sudo -n nsenter --target <systemd> --mount --pid`, then `sudo -n -u <user>`
  back to the user;
- the environment crosses `sudo` in a private file under `/run/user/<uid>`,
  which the inner part reads and removes;
- the working directory, the terminal and the exit status stay;
- `XDG_RUNTIME_DIR` becomes `/run/user/<uid>`.

The machine's user needs `sudo` without a password, which Podman machines
provide; otherwise setup stops with status 1 and says so. Inside those
namespaces setup and the machine's service share one rootless user namespace,
and the service check and the user manager work as on Linux.

No Windows variable is forwarded to setup, except `WRAPPER_WINDOWS_SETUP=1`.
That marker makes setup leave out the Linux `PATH` guidance and the
managed-command lines, and print that the Windows entry starts sessions; the
entry then prints the exact command. The pending authentication steps are for
PowerShell too:

- the `account` sign-in action, printed by basic setup or after a declined or
  failed advanced sign-in, names `antigravity-container.ps1`, with no
  arguments: sign in inside that interactive session;
- the `gemini` method asks to set `$env:GEMINI_API_KEY = '...'` in PowerShell
  before `antigravity-container.ps1`. The entry forwards that variable by name.
  The key alone does not select the provider; see
  [Antigravity authentication](../README.md#authentication-and-persistent-state) for
  `modelProvider`.

Only advanced setup offers the interactive sign-in, which runs `agy` in the
machine. After basic setup, including `--container-install`, start
`antigravity-container.ps1` from a project directory instead. Either way, choose
Google sign-in, open the printed URL in a Windows browser and enter the code in
the PowerShell window; after the setup offer, exit `agy`. The tokens stay in the machine user's
Antigravity state (`~/.gemini` in shared state mode), separate from Antigravity
or Gemini CLI on Windows.

`.\antigravity-container.ps1 --container-install` runs the same checks, copies
the checkout's setup inputs and Windows scripts into
`%LOCALAPPDATA%\Programs\antigravity-container`, adds that folder to the user
`PATH`, and then runs basic setup from that copy. Later, `antigravity-container
--container-setup` and `antigravity-container --container-advanced-setup` also
run from the installed copy, so the checkout can be deleted.

Setup then works as on Linux:

- the checkout on drvfs is only the source; the installation, the command and
  the state go to the distribution's native storage, at the default paths
  above;
- setup finds the machine's own service at
  `/run/user/<uid>/podman/podman.sock`. Basic setup selects provider with the
  `account` method. Advanced setup offers provider, offline, mirror and
  unrestricted networking, with provider and the `account` method as the
  default (see [Choices and preparation](#choices-and-preparation));
- basic setup resolves the machine paths itself. Advanced setup asks for them
  and labels each as a path inside the Linux Podman Machine;
- host CA trust proposes a bundle path inside the machine. On a network that
  intercepts TLS, that bundle contains the interception CA only after
  `podman machine set --import-native-ca` (Podman 6.0 or later), which fails
  while the machine runs: stop it first. Podman then imports the CAs that
  Windows trusts at every machine start and runs `update-ca-trust`. Run it
  before setup, then answer yes to host CA trust and give the imported bundle
  path inside the machine if it differs from the proposed path; otherwise
  pulls, builds and sessions fail certificate verification. The
  guide section
  [Trusting a host CA on Windows](windows.md#trusting-a-host-ca-on-windows)
  gives the commands;
- the engine uses the `cgroupfs` manager: the memory and CPU budgets are not
  enforced, and the process budget uses the process rlimit, as the launch
  notices state;
- the images are built by the machine's engine.

After a successful setup the entry says to start sessions with
`antigravity-container.ps1` from a project directory. A launch looks for the
installation at `~/.local/lib/antigravity-container` in the distribution. When
advanced setup installed it elsewhere, set `ANTIGRAVITY_CONTAINER_WSL_INSTALLATION`
to that absolute path before running basic setup or launching. When the machine is recreated, the installation is gone, and a
launch asks to rerun setup.

On Windows, the operator's toolchain library stays in the machine. Use
`--container-toolchain add` from PowerShell with a drive-letter recipe path.
A local archive path in the recipe can also use a
Windows drive letter. Setup leaves managed state and credentials unchanged
when it migrates the obsolete delegation setting. See
[Toolchains and mirrors on Windows](windows.md#toolchains--mirrors-on-windows).
Manage mirror profiles from the same entry with `--container-mirror`.
See the [mirror guide](mirrors.md).

## Readiness and authentication

Setup smoke-checks the actual installed wrapper with the selected state, network
and CA settings, without credentials in its environment or a model request. It
checks the `agy` executable and that `ANTIGRAVITY_CONTAINER_CONFIG_DIR` names a writable
configuration directory (`/antigravity-home/.gemini`) in the session; restricted smoke also exercises enforced Unix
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
or `antigravity-container.ps1` on Windows. Start it from a project directory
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
`ANTIGRAVITY_CONTAINER_ENV_VARS=GEMINI_API_KEY` lists it.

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
| Optional authority requires deliberate selection | Questionnaire, separate service confirmation and saved worktree and TTY checks; basic `ANTIGRAVITY_YOLO` plan |
| Provider residual exfiltration acknowledgement | Independent, shared and protected record unit tests; basic first-use notice and reuse after an injected refresh failure; real setup record across a failed candidate and a rerun |
| Mirror upstream visibility acknowledgement | Advanced PTY decline, recorded acceptance, rerun without the notice and provider notice still required |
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
