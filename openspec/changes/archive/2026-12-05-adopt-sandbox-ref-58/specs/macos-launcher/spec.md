# Spec Delta

## MODIFIED Requirements

### Requirement: macOS validation instructions
`README.md` (Quick Start) and the linked `docs/macos.md` guide SHALL describe Apple Silicon rootless Podman Machine (`libkrun`) prerequisites, Homebrew installation, wrapper-managed provisioning and automatic start/stop of the dedicated `sandboxes` machine (with default 4 CPUs, 8 GiB memory, 100 GiB disk, `/Users` and `/Volumes` mounts, and CPU and memory choices in both setup modes), conflict handling when `podman-machine-default` is running, preliminary `~/.local/bin` PATH setup in `~/.zshrc`, protected guest installation, the `~/.config/sandboxes/` host persistence layout and machine recovery workflow (including `--container-toolchain restore`), the managed Mac command, network modes, and validation checks, stating that mount root directories must deny group write.

#### Scenario: Working session has no Apple Silicon machine
- **WHEN** synthetic launcher tests and Linux or Windows regressions run without the target macOS host
- **THEN** the validation record distinguishes that evidence from pending real terminal, shared filesystem, restricted mode, mirror and nested systemd checks

#### Scenario: Homebrew installation and default machine volumes
- **WHEN** an operator follows the macOS Quick Start in `README.md` or `docs/macos.md`
- **THEN** the instructions recommend installing Podman with `brew update && brew install podman` rather than the desktop/app installer
- **AND** they explain that `--container-setup` initializes and manages the dedicated `sandboxes` machine automatically with `/Users` and `/Volumes` mounted (without editing `~/.config/containers/containers.conf`), plus adding `~/.local/bin` to `~/.zshrc` before running `--container-setup`

#### Scenario: Workspace on an external Mac volume
- **WHEN** an operator prepares a Podman Machine for a checkout or projects on an external volume or custom mount set
- **THEN** `docs/macos.md` explains that `/Users` and `/Volumes` are mounted by default and how `--container-advanced-setup` offers extra machine volumes and disk size
- **AND** it distinguishes a read/write share for the operator from group write permissions on the Mac
- **AND** it explains that machine control paths, `~/.config/sandboxes`, and their ancestors are rejected if writable by the group or by others

#### Scenario: Machine CPU and memory guidance
- **WHEN** an operator reads the machine sizing instructions
- **THEN** the documentation distinguishes the shared VM capacity from the per-sandbox limits and explains how both setup modes ask for CPU and memory
- **AND** it describes manual removal, the loss of guest-resident data, and rerunning setup to choose different CPU or memory

#### Scenario: Operator reads how to start sessions on the Mac
- **WHEN** an operator reads the macOS Quick Start in `README.md` and `docs/macos.md`
- **THEN** they show sessions started with the managed command from a shared project, automatic machine start/stop across concurrent sessions, stopping `podman-machine-default` if it is running, how to add `~/.local/bin` to `~/.zshrc`, where the installed copy and `~/.config/sandboxes/` host data live, and how to remove the command and copy by hand

#### Scenario: Operator reads host persistence and machine recovery guidance
- **WHEN** an operator reads `docs/macos.md`
- **THEN** it documents the `~/.config/sandboxes/` layout (per-wrapper `config/`, `state/`, `preferences.json`, and `shared/` mirrors, toolchains, and shared directories), what stays inside the guest machine, and how recreating the dedicated machine preserves host data and restores toolchains via `--container-toolchain restore` or the post-setup prompt

### Requirement: Dedicated macOS machine provisioning in setup
During `--container-setup` or `--container-advanced-setup`, the macOS entry SHALL initialize the dedicated rootless machine if absent, persist shared settings in `~/.config/sandboxes/machine.json`, and configure `/Users:/Users`, `/Volumes:/Volumes`, and host CA import before guest setup starts. Both modes SHALL ask for CPU and memory, offering inspected values for an existing machine and saved values or first-run defaults for a missing machine. Advanced setup SHALL also offer disk size and extra volumes.

#### Scenario: First basic setup initializes the dedicated machine
- **GIVEN** the dedicated `sandboxes` machine and its saved settings are absent
- **WHEN** the operator runs `--container-setup` in an interactive terminal
- **THEN** the entry asks for CPU and memory with defaults of 4 CPUs and 8 GiB capped for host RAM, and asks whether to import the macOS host CA certificates
- **AND** it initializes the rootless `sandboxes` machine with the selected CPU and memory, 100 GiB disk, the baseline `/Users:/Users` and `/Volumes:/Volumes` mounts, and `--import-native-ca` when opted in
- **AND** it saves the machine configuration in `~/.config/sandboxes/machine.json` before starting the machine and running guest setup

#### Scenario: First advanced setup initializes the dedicated machine
- **GIVEN** the dedicated `sandboxes` machine and its saved settings are absent
- **WHEN** the operator runs `--container-advanced-setup` in an interactive terminal
- **THEN** the entry offers the same CPU and memory defaults as basic setup alongside the advanced machine choices
- **AND** it initializes the rootless machine with the selected settings, saves them, and runs advanced guest setup

#### Scenario: Home directory outside /Users and /Volumes
- **WHEN** the operator's `$HOME` lies outside `/Users` and `/Volumes` during machine initialization
- **THEN** setup also mounts `~/.config/sandboxes` at the same absolute path inside the machine
- **AND** when `$HOME` is already under `/Users`, no overlapping nested mount is added

#### Scenario: Existing machine keeps its sizing
- **WHEN** the operator accepts the inspected CPU and memory values in either setup mode
- **THEN** the entry proceeds with the remaining setup steps using that machine

#### Scenario: Existing machine requires manual replacement to resize
- **WHEN** the operator chooses a CPU or memory value different from the inspected value in either setup mode
- **THEN** the entry reports the change, tells the operator to stop the selected machine if running, remove it manually, and rerun the same setup command
- **AND** it warns that removal deletes guest-resident data and exits with a nonzero status before performing any machine lifecycle action, saving the new settings, or starting guest setup

#### Scenario: Advanced setup updates in-place machine resources
- **WHEN** the operator changes host CA import in advanced setup, the resource choices match the existing machine, and no other sandbox wrapper session is active
- **THEN** the entry applies the CA setting to the stopped dedicated machine, updates `~/.config/sandboxes/machine.json`, starts the machine, and runs the requested guest setup
- **AND** if another sandbox wrapper session is active, the entry stops with an actionable busy message without mutating the machine

#### Scenario: Advanced setup confirms recreation for disk or volume changes
- **WHEN** the operator changes disk size or machine volume mounts in `--container-advanced-setup` on `libkrun` with CPU and memory matching the inspected values
- **THEN** the entry explains that applying those changes recreates the dedicated machine and removes guest-resident installations and state, and requires explicit confirmation while no other wrapper session is active
- **AND** on confirmation it removes and recreates the machine with the new settings, clears stale `known_hosts` for that machine, and saves `~/.config/sandboxes/machine.json`
- **AND** if the operator declines confirmation, the existing machine and configuration stay unchanged

#### Scenario: Recreating a lost dedicated machine from saved configuration
- **WHEN** `~/.config/sandboxes/machine.json` exists, the dedicated machine was removed, and the operator runs `--container-setup`
- **THEN** the entry offers the saved CPU and memory values, recreates the dedicated machine using the answers and remaining saved settings, clears stale `known_hosts` for that machine, and proceeds with guest setup
