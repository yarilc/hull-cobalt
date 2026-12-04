## MODIFIED Requirements

### Requirement: Setup runs from the installed copy
After copying, the install SHALL run basic setup from the installed copy in the running dedicated Podman Machine, in the same terminal and with the same checks as `--container-setup`, reusing the host-captured CA selection. When setup fails, the installed copy and the `PATH` entry SHALL stay, and the message SHALL say to rerun `<name> --container-setup`. On exit, install SHALL release its session lock and stop the dedicated machine when no other wrapper session is active.

#### Scenario: First install
- **WHEN** the user completes the host and guest setup questions during `--container-install`
- **THEN** the dedicated machine is initialized and started if needed, the machine installation is created from the installed copy, the machine stops when no other wrapper session is active, and the entry says to open a new PowerShell window and run `<name>` from a project directory

#### Scenario: Setup declined after the copy
- **WHEN** the user declines the first acknowledgement for the selected mode during basic setup
- **THEN** the install exits with status 1, the installed copy and the `PATH` entry remain, the dedicated machine stops if no other wrapper session is active, and the message names `<name> --container-setup`

### Requirement: Checks before an install
Before changing the install folder or user `PATH`, the install SHALL refuse with status 1: missing `podman.exe` or `wsl.exe`, another Podman Machine already running (such as `podman-machine-default`), a dedicated machine distribution that `wsl.exe` alone started without `/run/user/<uid>`, a source whose installed files contain a carriage return, a source inside the install folder, and an install folder that is a reparse point or not owned by the current user. A missing or stopped dedicated `sandboxes` machine SHALL be initialized and started after local checks pass rather than refused.

#### Scenario: CRLF source
- **WHEN** the source was cloned with `core.autocrlf=true` without the repository's `.gitattributes`
- **THEN** the install exits with status 1 naming the first affected file and the renormalization step, and nothing is copied or started

#### Scenario: Junction as install folder
- **WHEN** `%LOCALAPPDATA%\Programs\<name>` is a junction to another folder
- **THEN** the install exits with status 1 naming it, and writes nothing through it

#### Scenario: Stopped machine
- **WHEN** the dedicated `sandboxes` machine is absent or stopped and no other Podman Machine is running
- **THEN** after local source and target checks pass, the install initializes the dedicated machine if absent, starts it via `podman.exe`, reads the manifest, copies the files, and runs basic setup

#### Scenario: Another Podman Machine is running
- **WHEN** `podman-machine-default` or another Podman Machine is running during `--container-install`
- **THEN** the install exits with status 1 naming the conflicting machine and asking the operator to stop it, before copying anything or modifying any machine

#### Scenario: Missing podman executable
- **WHEN** `podman.exe` is not available on `PATH` during `--container-install`
- **THEN** the install exits with status 1 naming `podman.exe` before copying anything

### Requirement: Uninstall
`<name> --container-uninstall`, given alone, SHALL remove the install folder's `PATH` entry and the installed copy without initializing, starting, modifying, or stopping any Podman Machine, and SHALL state that the shared dedicated machine and the installation inside it stay until reset or removed. When a file or folder is in use, it SHALL report what remains and how to remove it, with status 1.

#### Scenario: Uninstall
- **WHEN** the user runs `<name> --container-uninstall`
- **THEN** the `PATH` no longer lists the install folder, the folder is gone, and the message names the machine installation that remains

#### Scenario: Folder in use
- **WHEN** a WSL process keeps a folder of the installed copy as its current directory
- **THEN** the uninstall removes the `PATH` entry, exits with status 1, and names the folder with `wsl --shutdown` as the way to release it

#### Scenario: Uninstall leaves the dedicated machine untouched
- **WHEN** the dedicated machine is stopped or running and the user runs `<name> --container-uninstall`
- **THEN** uninstall does not start, stop, or remove the dedicated machine or `%USERPROFILE%\.config\sandboxes\machine.json`
