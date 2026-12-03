## MODIFIED Requirements

### Requirement: Transparent wrapper interface
`antigravity-container.sh` SHALL handle `--container-build`, `--container-shell`, `--container-git-worktree`, `--container-toolchain`, `--container-setup`, `--container-advanced-setup`, `--container-qualify`, the internal `--container-qualify-probe` and `--container-help`, forwarding every other argument to `agy` while preserving order, spaces, and empty values. Wrapper help SHALL come from the shared core with Antigravity's agent part and SHALL describe the network contract.

#### Scenario: Normal CLI arguments
- **WHEN** the wrapper receives `--help`, a prompt containing spaces, or empty arguments
- **THEN** it passes them to the CLI without reinterpreting them as container options or shell code

#### Scenario: Wrapper help without runtime
- **WHEN** `--container-help` is requested, even without Podman installed
- **THEN** the wrapper displays options and variables, including both setup commands, exits successfully, and neither creates directories nor starts builds or containers

#### Scenario: Setup options are not forwarded
- **WHEN** the wrapper receives `--container-setup` or `--container-advanced-setup`
- **THEN** it runs the corresponding setup workflow and never passes the option to `agy`

#### Scenario: Shell mode
- **WHEN** `--container-shell` is requested with further arguments
- **THEN** Bash opens with the same mounts, identity and network mode, receives those arguments, and neither starts `agy` nor applies the YOLO flag

#### Scenario: Help describes the network contract
- **WHEN** wrapper help is requested
- **THEN** it names `ANTIGRAVITY_CONTAINER_NETWORK` with its three values and the provider default, `ANTIGRAVITY_CONTAINER_MAINTENANCE`, the profile, policy, runtime-directory, egress-image, configuration-directory and CA variables, and `--container-qualify`
- **AND** it states the residual exfiltration limit of provider mode with the hosts of each base profile, and that the container has no keyring
