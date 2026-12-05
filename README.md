<!-- Generated from sandbox-container docs/templates/README.md.tmpl. Put wrapper-specific notes in agent/readme-notes.md. -->
# Antigravity in Podman

`antigravity-container` runs `agy` (Antigravity) inside a read-only, rootless Podman container with restricted networking (Landlock + seccomp), local qualification, resource budgets, a shared host toolchain library, optional dependency mirroring, and a private container engine for container-based tests.

## Quick Start

Clone this repository **outside** your project directories, then follow your platform below. Managed restricted launches qualify automatically when needed, so the first launch after a reboot can take longer.

### Linux / WSL

Prerequisites: rootless Podman, Python 3.9+, Bash, and GNU coreutils (see [docs/linux.md](docs/linux.md)).

```bash
# Make sure ~/.local/bin is on PATH (add this line to ~/.bashrc or ~/.zshrc)
export PATH="$HOME/.local/bin:$PATH"

# Run guided setup once from the checkout
cd /path/to/antigravity-container
./antigravity-container.sh --container-setup

# Start a session from any project directory
cd /path/to/my-project
antigravity-container
```

### macOS (Apple Silicon)

Install Podman via **Homebrew** rather than the desktop/app installer and ensure `~/.local/bin` is on your `PATH`. Stop `podman-machine-default` if it is running; `--container-setup` automatically initializes and manages a dedicated rootless `sandboxes` Podman Machine (4 CPUs, 8 GiB memory, 100 GiB disk, `/Users` and `/Volumes` mounted) and persists wrapper state, shared directories, mirror profiles, preferences, and toolchain recipes on the Mac under `~/.config/sandboxes/` (see [docs/macos.md](docs/macos.md)):

```bash
brew update && brew install podman

# Add ~/.local/bin to ~/.zshrc (open a new terminal or export it now)
export PATH="$HOME/.local/bin:$PATH"

# Run guided setup once from a shared checkout on the Mac
cd /path/to/antigravity-container
./antigravity-container.sh --container-setup

# Start a session from any shared project directory (starts/stops the machine automatically)
cd /path/to/my-project
antigravity-container
```

Both setup modes ask for the Podman Machine's CPU count and memory. To change
either value on an existing machine, follow setup's manual removal guidance
and rerun setup. Removing the machine deletes its guest-resident data.

### Windows (PowerShell 5.1 / 7)

Prerequisites: `podman.exe` (Podman 6.0+ recommended for host CA import), WSL, and PowerShell script execution enabled (`RemoteSigned`). Stop `podman-machine-default` if it is running; `--container-install` initializes and manages the shared dedicated `sandboxes` Podman Machine automatically and persists wrapper state, shared directories, mirror profiles, preferences, and toolchain recipes on Windows under `%USERPROFILE%\.config\sandboxes\` with user-only NTFS permissions (see [docs/windows.md](docs/windows.md)):

```powershell
# Install the managed command into %LOCALAPPDATA%\Programs\antigravity-container and run setup
cd C:\Work\antigravity-container
.\antigravity-container.ps1 --container-install

# Open a new PowerShell window, then start a session from any project folder
cd C:\Work\my-project
antigravity-container
```

## Everyday Usage

| Task | Command |
| --- | --- |
| Start an interactive session in the current project | `antigravity-container` |
| Run a command in the container shell | `antigravity-container --container-shell -c 'git status'` |
| Work inside a Git worktree (mounts parent directory) | `antigravity-container --container-git-worktree` |
| Add or list host toolchains | `antigravity-container --container-toolchain add <recipe.json>` / `list` |
| Add or list dependency mirror profiles | `antigravity-container --container-mirror add <profile.json>` / `list` |
| Run basic setup or refresh after an update | `antigravity-container --container-setup` (Windows: `.\antigravity-container.ps1 --container-install`) |
| Choose networking, paths and other setup options | `antigravity-container --container-advanced-setup` |
| Show all options and environment variables | `antigravity-container --container-help` |

## Network Modes

| `ANTIGRAVITY_CONTAINER_NETWORK` | Behavior |
| --- | --- |
| `provider` *(setup default)* | Restricted CONNECT proxy to the selected auth profile hosts + optional `/mirror/` |
| `offline` | No external network (`--network=none` + Landlock/seccomp guard); loopback only |
| `mirror` | Restricted read-only access to operator-approved dependency mirrors without provider access |
| `unrestricted` | Explicit ordinary runtime networking (same capability drop and resource budgets) |

Restricted modes never fall back to `unrestricted` automatically.

### Authentication & allowed provider hosts

| Method | How to authenticate | Allowed hosts |
| --- | --- | --- |
| `account` | interactive sign-in inside the session | `oauth2.googleapis.com`, `cloudcode-pa.googleapis.com`, `daily-cloudcode-pa.googleapis.com`, `www.googleapis.com`, `aicode.googleapis.com`, `www.gstatic.com`, `play.googleapis.com` |
| `gemini` | export `GEMINI_API_KEY` (Windows: `$env:GEMINI_API_KEY`) | `generativelanguage.googleapis.com` |

> **Provider mode limit (residual exfiltration):** destination and TLS SNI binding cannot distinguish your credentials from attacker-supplied ones, so any allowed host listed above can receive workspace data sent with a foreign API key or account. Neither this disclosure nor reducing allowed hosts removes that channel; only `offline` mode starts without any external channel.

## Antigravity Notes

### Authentication and persistent state

In shared mode, the configuration directory is mounted at
`/antigravity-home/.gemini` below an ephemeral 512 MiB home. On native Linux
it defaults to `~/.gemini`. On macOS it defaults to
`${HOME}/.config/sandboxes/antigravity-container/config`, and on Windows to
`%USERPROFILE%\.config\sandboxes\antigravity-container\config`.
`ANTIGRAVITY_CONTAINER_CONFIG_DIR` can select another directory accessible
to the launcher, using an absolute path without colon, CR or LF. Settings are
in `antigravity-cli/settings.json` under the selected configuration directory.

| `ANTIGRAVITY_CONTAINER_STATE_DIR` | State |
| --- | --- |
| unset or empty | Shared configuration below an ephemeral home |
| a path | That private isolated home, mounted at `/antigravity-home` |

A nonempty `ANTIGRAVITY_CONTAINER_STATE_DIR` conflicts with
`ANTIGRAVITY_CONTAINER_CONFIG_DIR`, must be absolute and must not overlap the
workspace; `.gemini` and the CA parent inside it must stay inside the home and
be private. Earlier versions defaulted to a separate home at
`~/.local/share/antigravity-container/home`. On desktop the setup default for
an isolated home is `antigravity-container/state` under the same host sandbox
root. To use an existing isolated home, set `ANTIGRAVITY_CONTAINER_STATE_DIR`
to its path. `ANTIGRAVITY_CONTAINER_READONLY_STATE` (`1`, `true` or `yes`) mounts
the existing configuration read-only instead; it must exist, nothing is created,
and `agy` cannot save sign-ins or sessions in such a launch.

With shared state only `.gemini` persists; `agy` files under `~/.config`
(plugin secrets, user scope) last only for the session. With the native Linux
shared default, other tools using `~/.gemini` share their files with the
container. Select isolated state to give Antigravity a separate home.

For account sign-in, launch from an interactive terminal and choose Google
OAuth. The container has no D-Bus session or keyring, so `agy` uses its file
token storage (`~/.gemini/antigravity-cli/antigravity-oauth-token`). A
process-local SSH environment marker requests Google's remote sign-in flow, so
authorization uses an external browser and a code entered in the terminal. No
host SSH client, SSH agent, display, D-Bus, or keyring is mounted, and no port
is published. Google account login, token reuse, and `/logout` must be verified
with an actual account; see the validation record for current coverage.

Account tokens and other state persist in the selected home. Directory
permissions protect them, including the user-only NTFS ACL on the verified
Windows sandbox data root. Keep the directory and its backups private. State creation,
physical path resolution, ownership, access, and permission checks complete
after engine verification and before image inspection or build, including
explicit rebuilds. A new state directory can therefore remain after a later
image failure. The wrapper scopes its private creation umask to state directory
creation; this does not set the container process umask. Newly created
directories use user-only permissions; existing directory permissions are not
changed recursively. The state directory must belong to the caller and deny
group/other access. Startup fails if it is not private; run `chmod 700` on an
existing directory on a POSIX filesystem. On Windows, use the verified host
sandbox root or native Linux storage. `/logout` uses
the CLI's native account logout behavior. Removing a container does not remove
its persistent state.

For automation without a terminal, select the native API key provider. Open
the settings file in the selected state and merge this setting into its JSON object:

```json
{
  "modelProvider": "gemini"
}
```

Export `GEMINI_API_KEY` in the calling shell, then run:

```bash
antigravity-container -p "Describe this repository" --print-timeout 60s
```

The wrapper forwards an existing key by name in unrestricted mode when the
forwarding list includes it, or in provider mode with the
`gemini-api` profile, without printing it or reading host credential files. A
key alone does not select the provider. Missing keys produce native CLI
diagnostics. Session-only `--settings` provider selection also works. Removing
`modelProvider` restores account sign-in. ADC, Vertex AI and enterprise setup
are outside this version's scope.

On Windows, set `$env:GEMINI_API_KEY` before starting the wrapper.
Use a path inside the Podman Machine distribution for
`ANTIGRAVITY_CONTAINER_CONFIG_DIR` and `ANTIGRAVITY_CONTAINER_STATE_DIR`.
The default managed command keeps account tokens in the host-backed
configuration directory above. See [desktop setup and recovery](docs/setup.md#macos-and-windows-with-podman-machine).

#### Keyring migration

- The private D-Bus session and GNOME keyring were removed: `agy` now keeps
  account tokens in files. Accounts signed in through the keyring sign in again
  once. The old keyring files stay in the state home
  (`.local/share/keyrings/`); delete them after the new sign-in if you no
  longer need them.

### Permissions

`ANTIGRAVITY_YOLO` accepts `1`, `true` or `yes`, and `0`, `false` or `no`,
ignoring case. An unset or empty value leaves native approvals enabled.
Unsupported values stop before image operations. Shell mode validates the
setting and starts Bash without agy arguments.

```bash
antigravity-container -p 'Check the project'
ANTIGRAVITY_YOLO=1 antigravity-container -p 'Check the project'
```

YOLO adds Google's `--dangerously-skip-permissions` without modifying saved
settings. Disabling this variable does not override permission flags supplied
directly to `agy` or existing settings. Google's internal terminal sandbox
(`--sandbox`) is separate from approvals and from container isolation. Its
availability depends on the host kernel and namespace policy.

#### Known internal sandbox incompatibility

Antigravity CLI 1.4.12 failed to execute sandboxed terminal commands in the
tested Linux amd64 / WSL2 environment with rootless Podman 4.9.3 and its
standard seccomp profile. The CLI reported a sandbox server connection reset;
its log identified the underlying failure:

```text
sbox: sethostname: operation not permitted
```

The default profile blocks `sethostname` without `CAP_SYS_ADMIN`, including
when the CLI attempts it inside a nested user namespace. Basic namespace and
Bubblewrap checks succeeded, so those checks alone do not establish that
Google's internal sandbox is usable. The CLI returned exit code 0 despite
the failed tool call; verify the actual operation and its output.

The project retains Podman's standard seccomp policy and does not provide a
custom-profile override or add capabilities to work around this issue. On
the tested setup, omit `--sandbox` and keep the native
`enableTerminalSandbox` setting disabled. Normal approval checks remain
available, and the outer container still enforces its existing mount,
identity, and read-only root filesystem boundaries. YOLO remains a separate
choice about native approvals.

In restricted modes the guard's filter and the dropped capabilities also stop
Bubblewrap from creating namespaces (`Failed to make / slave: Operation not
permitted`). Commands still run inside the guarded container, which is the
boundary; the guard is never relaxed for the internal sandbox.

This finding applies to the tested versions and environment. Recheck internal
sandbox compatibility after relevant CLI or engine updates; see the evidence
and accepted limitation in [docs/validation.md](docs/validation.md).

### Telling the agent

The wrapper never edits `GEMINI.md`, `AGENTS.md` or other instruction files.
The library contains a generated `/toolchains/toolchains.md` with the usage
rules and every installed toolchain, plus a machine-readable
`/toolchains/index.json`. Add one line to the project's `GEMINI.md` or
`AGENTS.md`, or to `GEMINI.md` in the selected configuration directory
(`/antigravity-home/.gemini/GEMINI.md` in the session). The `agy` binary names
both files. Which ones it loads was
not verified without credentials.

```markdown
Read /toolchains/toolchains.md before using or looking for build tools.
```

The agent then runs a toolchain in one command with
`. /toolchains/<name>/env.sh && <command>`. This form also works for
toolchains added after the session started.

### Updates and rollback

`agy` automatic updates are disabled with `AGY_CLI_DISABLE_AUTO_UPDATE=true`.
The binary belongs to the read-only image. To update, preserve the current
image and explicitly rebuild:

```bash
podman tag localhost/antigravity-cli:latest localhost/antigravity-cli:previous
ANTIGRAVITY_CONTAINER_MAINTENANCE=1 antigravity-container --container-build
# Roll back the executable and toolchain:
ANTIGRAVITY_CONTAINER_IMAGE=localhost/antigravity-cli:previous antigravity-container --version
```

An absent image is built only with `ANTIGRAVITY_CONTAINER_MAINTENANCE=1`.
Explicit builds keep the layer cache; a changed recorded version or checksum in
`Containerfile` invalidates the download layers, so the build downloads the
recorded artifacts again and verifies their checksums. The build prints CLI and OpenSpec versions and binary architecture. It installs the
recorded `agy` release, not the latest published one; Debian packages are not
pinned, so builds are not bit-for-bit reproducible.

#### Updating pinned image inputs

1. Read `https://antigravity-cli-auto-updater-974169037036.us-central1.run.app/manifests/linux_amd64.json`
   and `linux_arm64.json` for the new release.
2. Record `AGY_VERSION`, both `AGY_URL_*` values and both `AGY_SHA512_*` values,
   and any new `OPENSPEC_VERSION` or base digest (from
   `podman image inspect --format '{{.Digest}}'` after pulling
   `docker.io/library/node:22-bookworm-slim`) in `Containerfile`.
3. Rebuild with `--container-build` and check `agy --version` and
   `openspec --version`.
4. Update `tested.cli` in `agent/policies/default.json` to the same version
   (`tests/test_image_pins.py` checks it), remeasure the Google hosts, rerun
   the credential-free wrapper and image-pin suites and the applicable runtime
   checks, and requalify. Verify account login manually.
5. Record the tested versions and results with the date in `docs/validation.md`.
State persists across image updates; back it up separately if you need to
restore application data as well as the executable.

### Engine verification records

The launch service must be a same-host Unix endpoint such as `unix:///run/user/1000/podman/podman.sock`, with an absolute socket path beyond the root directory. The launcher accepts one Podman verification record with an optional final LF and rejects malformed or additional records.

## Guides

| Guide | What it covers |
| --- | --- |
| [Linux & WSL](docs/linux.md) | Rootless Podman prerequisites, `podman.socket` (with/without systemd), direct launches, troubleshooting |
| [macOS (Apple Silicon)](docs/macos.md) | Homebrew Podman, dedicated `sandboxes` machine & auto start/stop, managed Mac command, verification |
| [Windows (PowerShell)](docs/windows.md) | Dedicated `sandboxes` WSL machine & auto start/stop, `--container-install` / uninstall, Host CA, toolchains, limits |
| [Toolchains & Container Tests](docs/toolchains.md) | Shared `/toolchains` library, the 9 standalone toolchain kits, custom recipes, session container engine & nested systemd |
| [Dependency Mirrors & Host CA](docs/mirrors.md) | `--container-mirror` profiles, `.sandbox-mirrors.json`, LAN/public registries, corporate TLS proxy CA trust |
| [Security, Mounts & Budgets](docs/security.md) | Workspace & Git worktree mounts, shared vs isolated state, capability drop, memory/CPU/process budgets, SELinux/AppArmor |

**Contracts & maintainers:** [Setup reference](docs/setup.md) · [Network contract](docs/network-contract.md) · [Validation record](docs/validation.md)

Shared components and user guides adopted from `sandbox-container` `sandbox-ref-58`.
