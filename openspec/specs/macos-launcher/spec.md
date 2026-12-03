# macos-launcher Specification

## Purpose

Launch Antigravity through a protected installation inside a local Apple Silicon Podman Machine, with a managed command on macOS and the shared Linux sandbox in the guest.

## Requirements

### Requirement: Local machine selection
The macOS entry SHALL target Podman Machine's default machine or an explicitly named local machine. Setup and session entry SHALL require a running Linux aarch64 guest and verify rootless operation. Help SHALL work without a running machine.

#### Scenario: Explicit machine
- **WHEN** the default Podman connection points elsewhere and the operator selects a different running local Podman Machine
- **THEN** setup and launch stay bound to the selected machine and its non-root user

#### Scenario: Machine is unavailable or ineligible
- **WHEN** the machine is absent, stopped, rootful or the host or guest architecture is unsupported
- **THEN** the entry reports the failed prerequisite before changing installation state, preparing images or starting a session
- **AND** it does not start, reconfigure or substitute a machine

#### Scenario: Help on a fresh Mac
- **WHEN** the operator invokes help without Podman, a running machine or installed release
- **THEN** the entry describes requirements and both setup commands without querying a machine or creating state

### Requirement: Protected managed installation in the guest
The macOS entry SHALL run both setup commands and every subsequent managed launch as the guest's non-root user. The active release, managed preferences, private state, credentials and egress control assets SHALL reside on protected native guest storage. The Linux launcher SHALL operate on the guest-local verified Podman engine. Setup guidance that the Linux launcher gives for a launch from the macOS entry SHALL name the macOS entry's setup, not a path inside the guest.

#### Scenario: First setup and ordinary launch
- **WHEN** an eligible machine has no managed release and the operator runs `--container-setup` from the antigravity-container checkout
- **THEN** the entry reaches guided setup and the accepted release is installed in guest storage
- **AND** ordinary invocation uses that release from other projects and reports setup guidance if the release is missing

#### Scenario: Advanced setup from a checkout
- **WHEN** the operator invokes `--container-advanced-setup` alone in an interactive terminal
- **THEN** the selected guest runs the advanced questionnaire using the same staged setup inputs as basic setup
- **AND** the prompts distinguish guest paths from Mac paths

#### Scenario: Setup option combined with another argument
- **WHEN** either setup option is combined with another setup or session argument without a help request
- **THEN** the entry rejects the invocation before contacting the machine

#### Scenario: Interrupted update or declined setup
- **WHEN** a refresh fails, is cancelled or is declined before activation
- **THEN** a previously working release stays selectable and the launcher reports the result

#### Scenario: Guest service unavailable
- **WHEN** the saved restricted mode cannot use a verified guest-local rootless Unix service
- **THEN** ordinary launch fails with setup guidance and starts no session
- **AND** no host Podman socket or forwarded engine endpoint reaches the session

#### Scenario: Setup guidance names the macOS entry
- **WHEN** a launch from the macOS entry stops with setup guidance, for example because a restricted mode has no protected installation or a state directory has no container label on an SELinux guest
- **THEN** the guidance names the wrapper's `--container-setup` from its checkout on the Mac
- **AND** it names neither the release path in the guest nor the guest's managed launcher
- **AND** a label refusal says to run its `chcon` command inside the machine

### Requirement: Workspace mapping and entry protection
The macOS entry SHALL forward the canonical current project directory through an existing filesystem share at the same absolute path in the guest. The selected workspace scope SHALL apply in the guest, including its parent in worktree mode. Session-writable binds SHALL exclude protected guest assets and macOS launch and machine control files.

#### Scenario: Shared project and Git worktree
- **WHEN** setup or launch runs from a shared project path containing spaces or Unicode and the required worktree parent is also shared
- **THEN** the guest receives the corresponding directory and the session retains the requested Git worktree access
- **AND** ordinary writes in the project are visible on the Mac and keep caller ownership

#### Scenario: Unsupported or ambiguous workspace
- **WHEN** the requested workspace or its worktree parent is outside a mapped share, resolves ambiguously or is read-only
- **THEN** launch fails with workspace guidance before session creation

#### Scenario: Writable mount reaches the entry or control files
- **WHEN** any effective writable bind would expose the host entry, an entry alias or its writable ancestor, machine connection state, or protected guest assets
- **THEN** the entry refuses the launch, including when overlap is reached through a path alias or case-folded spelling

### Requirement: Transparent terminal and argument transfer
The macOS entry SHALL preserve the managed launcher's arguments, stdin, stdout, stderr, terminal selection, signals and exit status across the guest transport.

#### Scenario: Pipeline with literal arguments
- **WHEN** the operator pipes input and supplies empty arguments, quotes, whitespace, Unicode or shell metacharacters
- **THEN** the guest sees the exact arguments and stdin bytes, with separate stdout and stderr and no allocated pseudo-terminal
- **AND** the wrapper returns the session exit status

#### Scenario: Interactive setup or session
- **WHEN** stdin and stdout are terminals
- **THEN** the operator can interact with prompts and the running session and receives terminal resize and interrupt behavior

#### Scenario: Interrupted or disconnected transport
- **WHEN** the operator interrupts launch or the transport disconnects
- **THEN** owned launch resources are cleaned up under the shared lifecycle contract

### Requirement: Bounded environment forwarding
The macOS entry SHALL forward only wrapper settings and environment names permitted by the launcher contract. Guest runtime and transport controls SHALL come from the selected machine and protected installation. Credentials SHALL travel through a private channel without appearing in remote command arguments, a workspace file or diagnostics.

#### Scenario: Approved variables and reserved names
- **WHEN** the operator configures a supported credential or explicitly lists a permitted variable alongside guest transport variables
- **THEN** the guest wrapper receives only eligible overrides and continues to apply the selected mode's credential rules
- **AND** the session receives no SSH agent forwarding, connection identity material or host Podman control socket

### Requirement: macOS validation instructions
`README.md` (Quick Start) and the linked `docs/macos.md` guide SHALL describe Apple Silicon rootless Podman Machine (`libkrun`) prerequisites, Homebrew installation, pre-`init` `containers.conf` volume mapping, preliminary `~/.local/bin` PATH setup in `~/.zshrc`, protected guest installation, the managed Mac command, network modes, and validation checks, stating that mount root directories must deny group write.

#### Scenario: Working session has no Apple Silicon machine
- **WHEN** synthetic launcher tests and Linux or Windows regressions run without the target macOS host
- **THEN** the validation record distinguishes that evidence from pending real terminal, shared filesystem, restricted mode, mirror and nested systemd checks

#### Scenario: Homebrew installation and default machine volumes
- **WHEN** an operator follows the macOS Quick Start in `README.md` or `docs/macos.md`
- **THEN** the instructions recommend installing Podman with `brew update && brew install podman` rather than the desktop/app installer
- **AND** they show configuring `~/.config/containers/containers.conf` with `[machine]` `volumes = ["/Users:/Users", "/Volumes:/Volumes"]` before `podman machine init` and `podman machine start`, plus adding `~/.local/bin` to `~/.zshrc` before running `--container-setup`

#### Scenario: Workspace on an external Mac volume
- **WHEN** an operator prepares a Podman Machine for a checkout or projects on an external volume or narrower mount set
- **THEN** `docs/macos.md` shows both the default `containers.conf` volume list and narrower `containers.conf` or `podman machine init --volume` shares with matching absolute host and guest paths
- **AND** it distinguishes a read/write share for the operator from group write permissions on the Mac
- **AND** it explains that machine control paths and their ancestors are rejected if writable by the group or by others

#### Scenario: Operator reads how to start sessions on the Mac
- **WHEN** an operator reads the macOS Quick Start in `README.md` and `docs/macos.md`
- **THEN** they show sessions started with the managed command from a shared project, how to add `~/.local/bin` to `~/.zshrc`, where the installed copy lives, and how to remove the command and copy by hand

### Requirement: Managed command on the Mac
After setup from the macOS entry activates the guest release, the entry SHALL install a private copy of the setup inputs on the Mac and a managed command `~/.local/bin/<name>` that runs it. The setup plan SHALL list the command before applying in either workflow. An unrelated file at that path SHALL stop setup before the guest is contacted. Shell startup files SHALL stay unchanged, and a failed setup SHALL keep the previous command and copy.

#### Scenario: First setup on a Mac
- **WHEN** the operator runs `--container-setup` from a checkout and the guest setup completes
- **THEN** the Mac has `~/.local/lib/<name>/current` pointing at a private copy of the setup inputs, and an executable `~/.local/bin/<name>` marked as managed by setup
- **AND** the setup plan listed the command before applying, and the last step names it
- **AND** running the command from a shared project starts a session through the installed copy, also after the checkout is moved or removed

#### Scenario: Command directory not on PATH
- **WHEN** setup completes and `~/.local/bin` is not on the Mac `PATH`
- **THEN** the entry prints the `export PATH="$HOME/.local/bin:$PATH"` line and says to add it to `~/.zshrc`
- **AND** it changes no shell startup file

#### Scenario: Unrelated file at the command path
- **WHEN** `~/.local/bin/<name>` exists, or is a symlink, and is not the managed command
- **THEN** setup stops before contacting the guest, names the path and changes nothing

#### Scenario: Setup fails, is declined or is interrupted
- **WHEN** the guest setup exits with a failure, the operator declines consent or interrupts setup
- **THEN** no copy, `current` link or command changes on the Mac

#### Scenario: Update from a newer checkout
- **WHEN** setup runs again from a newer checkout and completes
- **THEN** a new private copy is installed and `current` moves to it atomically, while the command stays the same
- **AND** setup run from the installed copy keeps the current copy

#### Scenario: Mac installation fails after guest activation
- **WHEN** the guest release was activated but the Mac copy or command cannot be written
- **THEN** the entry exits non-zero, says that the guest is updated but the macOS command is not, and keeps the previous command and copy

#### Scenario: Installed copy and command are protected
- **WHEN** a launch would make the installed copy, its `current` link or the command reachable through a writable bind
- **THEN** the entry refuses the launch, as for the checkout entry
