## MODIFIED Requirements

### Requirement: Setup from the Windows checkout
The Windows entry SHALL run basic or advanced setup in the selected distribution from the checkout or installed copy it was invoked from. Each setup option SHALL be used alone and SHALL run interactively. Invalid combinations SHALL fail before WSL runs. On success the entry SHALL show how to start sessions from a Windows project directory.

#### Scenario: First setup on Windows
- **WHEN** the user runs `<name>.ps1 --container-setup` in an interactive terminal
- **THEN** it forwards basic setup, which resolves machine paths and installs in the distribution outside the Windows checkout

#### Scenario: Advanced setup on Windows
- **WHEN** the user runs `<name>.ps1 --container-advanced-setup` in an interactive terminal
- **THEN** it forwards advanced setup and identifies configurable machine paths as paths inside the distribution

#### Scenario: Setup with other arguments
- **WHEN** either setup option is combined with the other setup option or a session argument without a help request
- **THEN** the entry exits with status 1 and usage guidance without running WSL

#### Scenario: Setup from the installed copy
- **WHEN** the user runs either setup option through the installed command
- **THEN** setup copies its inputs from `%LOCALAPPDATA%\Programs\<name>`

### Requirement: Windows entry help
`--container-help` SHALL take precedence over every other argument. The entry SHALL print the Windows variables `<P>_WSL_DISTRO`, `<P>_WSL_USER` and `<P>_WSL_INSTALLATION`, the supported modes, both setup options and the install and uninstall options, then the checkout's wrapper help from the distribution. Help SHALL create no state and query no engine. When the distribution cannot run, it SHALL print the Windows part and the machine guidance and exit with status 0.

#### Scenario: Help with a machine
- **WHEN** the user runs `<name>.ps1 --container-help`
- **THEN** the output contains the Windows variables, `--container-install` and `--container-uninstall`, followed by the wrapper help, and the status is 0

#### Scenario: Help without a machine
- **WHEN** the distribution is not registered
- **THEN** the Windows part, both setup options and the machine guidance are printed, and the status is 0

### Requirement: Sessions and setup in the machine's systemd namespaces
Sessions and setup that the entry starts SHALL run as the selected user in the PID and mount namespaces of the machine's systemd, as the machine's login shells do, with the environment, working directory, standard streams and exit status unchanged and `XDG_RUNTIME_DIR=/run/user/<uid>`. When systemd is the distribution's PID 1, they SHALL run directly. When `sudo` needs a password, the entry SHALL exit with status 1 before any Podman command.

#### Scenario: One engine for sessions and the machine
- **WHEN** a session started by the entry runs its container
- **THEN** the machine's launch service can run a command in that container and remove it
- **AND** the session's podman and the service use one rootless user namespace

#### Scenario: Setup probe
- **WHEN** the machine that Podman started serves its rootless API at `/run/user/<uid>/podman/podman.sock` and the user runs either setup option
- **THEN** both workflows find that service, basic setup selects its profile default, and advanced setup offers every mode that the profile allows

#### Scenario: Socket of another distribution
- **WHEN** another WSL distribution serves a Podman socket under `/mnt/wslg/runtime-dir/podman/`
- **THEN** neither setup nor a launch from the entry uses it

#### Scenario: Password required
- **WHEN** `sudo` in the distribution asks the user for a password
- **THEN** setup and the launch exit with status 1 naming passwordless `sudo` as a machine requirement, before any Podman command
- **AND** `<name>.ps1 --container-help`, which queries no engine, still prints the help without `sudo`

#### Scenario: Environment kept
- **WHEN** a launch forwards `<P>_NETWORK`, a configuration directory and a 30000-character argument
- **THEN** the wrapper receives them unchanged inside the namespaces, and no file of the transport remains
