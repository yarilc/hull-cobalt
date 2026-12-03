## MODIFIED Requirements

### Requirement: Self-contained installed copy
`<name>.ps1 --container-install` SHALL copy into `%LOCALAPPDATA%\Programs\<name>` the thin entry, the shared Windows scripts and every input that setup copies into a release, taken from the source the entry runs from. The installed copy SHALL be enough to run both setup commands, help and launches after the source is deleted.

#### Scenario: Install from a checkout
- **WHEN** the user runs `.\<name>.ps1 --container-install` from a checkout
- **THEN** `%LOCALAPPDATA%\Programs\<name>` holds `<name>.ps1`, the shared Windows scripts and every setup input, with the same bytes as the source

#### Scenario: Source deleted after install
- **WHEN** the checkout is deleted after a successful install
- **THEN** `<name> --container-setup`, `<name> --container-advanced-setup`, `<name> --container-help` and launches still work from the installed copy

### Requirement: Setup runs from the installed copy
After copying, the install SHALL run basic setup from the installed copy, in the same terminal and with the same checks as `--container-setup`. When setup fails, the installed copy and the `PATH` entry SHALL stay, and the message SHALL say to rerun `<name> --container-setup`.

#### Scenario: First install
- **WHEN** the user completes the setup questions after the copy
- **THEN** the machine installation is created from the installed copy, and the entry says to open a new PowerShell window and run `<name>` from a project directory

#### Scenario: Setup declined after the copy
- **WHEN** the user declines the first acknowledgement for the selected mode during basic setup
- **THEN** the install exits with status 1, the installed copy and the `PATH` entry remain, and the message names `<name> --container-setup`
