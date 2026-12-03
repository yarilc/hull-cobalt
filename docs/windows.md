<!-- Generated from sandbox-container docs/templates/windows.md.tmpl. Put wrapper-specific notes in agent/readme-notes.md. -->
# Windows Guide (PowerShell)

On Windows, `antigravity-container.ps1` runs `antigravity-container` inside the rootless Podman Machine WSL distribution (`podman-machine-default`, user `user`), entering the machine's `systemd` PID and mount namespaces via `sudo nsenter` without using `podman.exe` or TCP/SSH APIs. Other WSL distributions (such as Ubuntu) can run alongside it untouched. For a quick start, see [README.md](../README.md).

## Prerequisites

- **Windows PowerShell 5.1 or PowerShell 7** with a script policy allowing local scripts (for example `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`). Policies stricter than `RemoteSigned` (such as `AllSigned`) are unsupported.
- **A running rootless Podman Machine (WSL provider)** started via Podman Desktop or `podman machine start`, with the default passwordless `sudo` for `user`.
- **An LF-line-ending checkout** on a Windows drive (`.gitattributes` keeps files LF even with `core.autocrlf=true`; see [docs/setup.md](setup.md) to fix an older CRLF checkout). If you downloaded a ZIP archive, run `Unblock-File` on its files or launch the first install with `powershell -ExecutionPolicy Bypass -File .\antigravity-container.ps1 --container-install`.

## Install as a Managed Command (Recommended)

From an interactive PowerShell window inside the checkout:

```powershell
cd C:\Work\antigravity-container
.\antigravity-container.ps1 --container-install
```

The installer:
1. Copies the entry and setup inputs into `%LOCALAPPDATA%\Programs\antigravity-container`.
2. Adds that folder to your user `PATH` (`HKCU\Environment`, no administrator rights, preserving existing `%VAR%` entries and leaving your PowerShell profile untouched).
3. Runs guided setup inside the Podman Machine (`~/.local/lib/antigravity-container`).

Afterwards you can delete the checkout. Open a **new** PowerShell window or Windows Terminal tab and run from any project folder:

```powershell
cd C:\Work\my-project
antigravity-container
antigravity-container --container-shell -c 'git status'
antigravity-container --container-setup
```

- **Choose installation settings:** run `antigravity-container --container-advanced-setup`. Installation paths, state paths and the Podman endpoint in this questionnaire refer to the Linux distribution inside the selected machine.
- **Finish after a failed setup:** if setup fails after the copy, complete it with `antigravity-container --container-setup`.
- **Update:** rerun `.\antigravity-container.ps1 --container-install` from a newer checkout (never while setup is running from the installed copy; the installed command refuses to install itself).
- **Uninstall:** run `antigravity-container --container-uninstall` to remove the `PATH` entry and `%LOCALAPPDATA%\Programs\antigravity-container`. The installation inside the Podman Machine stays until the machine is reset. If a WSL process still holds the folder open, run `wsl --shutdown` first.

## Running Directly from a Checkout

If you prefer not to install a managed command:

```powershell
cd C:\Work\antigravity-container
.\antigravity-container.ps1 --container-setup

cd C:\Work\my-project
C:\Work\antigravity-container\antigravity-container.ps1
.\antigravity-container.ps1 --container-shell -c 'git status'
```

## Refusal Conditions

Setup and launches stop before any engine query if:
- the Podman Machine is stopped, or its WSL distribution was started directly via `wsl.exe` without `/run/user/<uid>` (fix: `wsl --terminate podman-machine-default`, then `podman machine start`);
- `sudo` prompts for a password inside the machine;
- the current directory is a UNC network share, a path inside a WSL distribution, an unmounted drive, or not a filesystem path;
- the project or worktree parent contains or lies inside the checkout;
- the project is a refused Windows system or profile folder (see [docs/security.md](security.md#sensitive-workspace-roots)).

## Environment Variables

Set variables with `$env:NAME = 'value'`:

| Variable | Meaning |
| --- | --- |
| `ANTIGRAVITY_CONTAINER_NETWORK` | Override saved network mode for one launch |
| `ANTIGRAVITY_CONTAINER_WSL_DISTRO` | WSL distribution name (default: `podman-machine-default`) |
| `ANTIGRAVITY_CONTAINER_WSL_USER` | User inside the distribution (default: `user`) |
| `ANTIGRAVITY_CONTAINER_WSL_INSTALLATION` | Absolute installation path in the distribution (if non-default) |

The entry forwards valid `ANTIGRAVITY_CONTAINER_*` variables, `ANTIGRAVITY_CONTAINER_CONFIG_DIR` when it holds a Linux distribution path starting with `/` (Windows paths are skipped with a notice), and names listed in `ANTIGRAVITY_CONTAINER_ENV_VARS`. It also forwards the declared credential variables (`GEMINI_API_KEY`) when set in PowerShell (for example `$env:GEMINI_API_KEY = '...'`). No other Windows environment variable is forwarded.

## Trusting a Host CA on Windows

Because setup and sessions run inside the Podman Machine, host CA trust reads the machine's certificate bundle rather than the Windows store directly. On a TLS-intercepting corporate network with Podman 6.0+, enable native Windows CA import once:

```powershell
podman machine stop
podman machine set --import-native-ca
podman machine start
```

Podman imports Windows CAs into the machine's system bundle on every start. Then run `--container-setup` and enable host CA trust with the imported bundle path inside the Linux machine (use the displayed path if it exists there) (see [docs/mirrors.md](mirrors.md#trusting-a-host-ca)). Re-enable `--import-native-ca` and rerun setup if you recreate the machine.

## Toolchains & Mirrors on Windows

Run management commands from any directory outside the checkout and projects:

```powershell
antigravity-container --container-toolchain add C:\Users\me\recipes\x.json
antigravity-container --container-toolchain list
antigravity-container --container-mirror add C:\Users\me\mirrors\profile.json
antigravity-container --container-mirror list
```

- **Library location:** both the toolchain library (`~/.local/share/sandbox-toolchains`, override `ANTIGRAVITY_CONTAINER_TOOLCHAINS_DIR` as a Linux distribution path) and mirror library (`~/.local/share/sandbox-mirrors`) live inside the Podman Machine distribution and are shared by every wrapper running in that machine. **Recreating the machine removes both libraries** — rerun setup and add your toolchains and mirror profiles again afterwards.
- **Windows drive paths:** recipe, local archive, and mirror profile paths written as `C:\...` or `C:/...` are translated to their `/mnt/<drive>/...` mounts inside the machine. UNC paths, WSL distribution paths, unmounted drives, symlinks, and files inside writable workspaces are refused.
- **Network:** pulls and downloads run inside the machine (honoring `--import-native-ca` when enabled); Windows HTTP proxy variables are not forwarded automatically.

## Limits on Windows

- **No host Podman delegation:** `ANTIGRAVITY_CONTAINER_PODMAN=1` is refused as on Linux; add container images as toolchains for a private session container engine (see [docs/toolchains.md](toolchains.md#container-tests--session-container-engine)).
- **Budgets (`cgroupfs`):** the WSL Podman Machine uses `cgroupfs`, so memory and CPU budgets are unenforced and the process budget uses the per-session process rlimit fallback (see [docs/security.md](security.md#hardening-budgets--lifetime)).
- **Pipeline input:** PowerShell pipeline input (`'x' | antigravity-container ...`) is refused because PowerShell alters byte streams. Redirect from `cmd.exe` instead: `cmd /c "powershell -File C:\Work\antigravity-container\antigravity-container.ps1 -c cat < input.txt"`.
- **PowerShell argument parsing:** quote `--` (`'--'`), values containing commas (`'a,b'`), numbers with significant formatting (`'007'`), and `-x:y` arguments. Encoded arguments are limited to 32,766 characters, and empty environment variables count as unset.
- **Lifecycle & filesystem:** `podman machine stop` (`wsl --terminate`) terminates running sessions. The first session folder after machine start may remain held by WSL until `wsl --shutdown`. Projects on Windows drives traverse drvfs (slower on large trees; set `core.autocrlf=false` or `.gitattributes` to avoid CRLF diffs).
- **Antivirus false positives:** some endpoint security products (such as Bitdefender Advanced Threat Control `Atc4.Detection`) have blocked `tools/windows-validate.ps1` or quarantined Linux test fixtures extracted with `tar`. Exclude the validation checkout or pause scanning only as your administrator permits, and restore quarantined files if setup reports missing inputs.
