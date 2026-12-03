<!-- Generated from sandbox-container docs/templates/macos.md.tmpl. Put wrapper-specific notes in agent/readme-notes.md. -->
# macOS Guide (Apple Silicon)

`antigravity-container` on macOS runs the qualified Linux launcher inside a rootless Apple Silicon Podman Machine (validated with the **libkrun** provider). For a quick start, see [README.md](../README.md).

## Prerequisites

- **Apple Silicon Mac** with OpenSSH (`/usr/bin/ssh`) and Python 3.9+.
- **Podman CLI installed via Homebrew** — we strongly recommend Homebrew rather than the desktop/app installer, which has shown machine and volume issues in testing:

```bash
brew update && brew install podman
```

- **Guest requirements** (provided by the standard rootless Podman Machine image): native Linux `aarch64`, rootless Podman with a user runtime directory, a verified guest-local Unix Podman service for basic setup, Python 3.9+, Bash, and GNU coreutils.

## Configure Machine Volumes Before `init`

Podman Machine reads default machine mounts from `~/.config/containers/containers.conf` when creating a machine. Configure `/Users` and `/Volumes` before running `podman machine init` so project directories, Git worktrees, standalone toolchain recipes, and mirror profiles map to identical absolute paths inside Linux:

```bash
mkdir -p ~/.config/containers
cat << 'EOF' > ~/.config/containers/containers.conf
[machine]
volumes = [
  "/Users:/Users",
  "/Volumes:/Volumes"
]
EOF

podman machine init
podman machine start
```

### Narrower volume scopes & mount permissions

- **VM vs container visibility:** `containers.conf` shares the listed directories with the Podman Machine VM so the launcher can reach any project under them; each sandbox **container** still mounts **only** the current project directory (or its immediate parent with `--container-git-worktree`).
- **Narrower shares:** if you prefer to expose only specific folders to the VM (for example a single workspace directory or external SSD), restrict `volumes` in `containers.conf` or pass `--volume` directly to `podman machine init` with matching absolute host and guest paths:

```bash
podman machine init --volume /Volumes/SSD1:/Volumes/SSD1
```

- **Group-write prohibition:** the operator needs read/write access through each workspace share, **but the Mac directories used as mount roots must have group write disabled**. The launcher also rejects group or other write access on the machine SSH identity, machine configuration, local trust state, and their parent directories.
- **Checkout & worktree layout:** keep the `antigravity-container` checkout outside the entire writable project scope (and outside the project parent when using `--container-git-worktree`). Share the parent directory containing both a Git worktree and its shared Git metadata in the same machine mount.

## Add `~/.local/bin` to `~/.zshrc`

Guided setup installs the managed Mac command at `~/.local/bin/antigravity-container` and never edits shell startup files. Add `~/.local/bin` to `~/.zshrc` (the default macOS shell) before running setup so the command works immediately afterwards:

```bash
echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.zshrc
export PATH="$HOME/.local/bin:$PATH"
```

## Setup, Updates & Managed Mac Command

Run setup from a shared checkout on the Mac while the machine is running:

```bash
cd /path/to/antigravity-container
./antigravity-container.sh --container-setup
```

Basic setup resolves the Linux installation paths automatically. If you enable
host CA trust, use a bundle readable inside the Podman Machine. To choose
networking, state or other settings, run `./antigravity-container.sh --container-advanced-setup`
from the same checkout.

When guest setup succeeds, the macOS entry installs:
- a private copy of the setup inputs at `~/.local/lib/antigravity-container/releases/<id>`, selected by `~/.local/lib/antigravity-container/current`;
- the managed command `~/.local/bin/antigravity-container`, which runs that copy.

A declined or failed setup leaves the Mac unchanged, and an unrelated file at `~/.local/bin/antigravity-container` stops setup until you move it away.

Start sessions from any shared project directory:

```bash
cd /path/to/my-project
antigravity-container
antigravity-container --container-shell -c 'git status'
```

- **Checkout independence:** `~/.local/bin/antigravity-container` keeps working even if the checkout moves or is deleted. You can also invoke a checkout's `./antigravity-container.sh` by absolute path.
- **Reconfiguring:** run `antigravity-container --container-advanced-setup` to choose settings from the installed copy.
- **Updating:** pull a newer checkout and run `./antigravity-container.sh --container-setup` from it to update both the guest release and the Mac copy.
- **Removing the Mac command:** delete `~/.local/bin/antigravity-container` and `~/.local/lib/antigravity-container`. The installation inside the guest stays until the machine is reset.

## Machine Selection & Recreating a Machine

| Variable | Meaning |
| --- | --- |
| `ANTIGRAVITY_CONTAINER_MACOS_MACHINE` | Local Podman Machine name (default: `podman-machine-default`) |
| `ANTIGRAVITY_CONTAINER_MACOS_INSTALL_DIR` | Absolute native guest installation path (default: `~/.local/lib/antigravity-container`) |

Initial setup enrolls the selected machine's SSH host key in `~/.local/state/antigravity-container/macos/known_hosts`, and every subsequent launch verifies it. After recreating a machine, verify the new machine's identity and remove the old entry from `~/.local/state/antigravity-container/macos/known_hosts` before rerunning `--container-setup`.

## Verification Checklist

When validating a macOS `libkrun` host, verify:

1. `--container-setup` (including managed command creation at `~/.local/bin/antigravity-container`) and ordinary session launch from a moved or separate project directory.
2. Piped stdin/stdout commands, interactive terminal resize, and Ctrl+C interrupt handling.
3. `--container-git-worktree` writes and clean shutdown.
4. `offline` and `mirror` qualification, an approved mirror read, and a denied write/traversal request.
5. ARM64 toolchains and nested `systemd` checks (see [docs/toolchains.md](toolchains.md), [docs/setup.md](setup.md), and [docs/validation.md](validation.md)).
