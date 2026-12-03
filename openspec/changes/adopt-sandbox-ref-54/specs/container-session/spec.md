# Spec Delta

## MODIFIED Requirements

### Requirement: First-user setup guidance
README, wrapper help and setup guidance SHALL name `--container-setup` as the first step for new users. They SHALL explain the managed launcher and the explicit operator alternative. They SHALL state that provider is the default mode, and that offline sessions cannot reach any model provider.

#### Scenario: User follows first-run guidance
- **WHEN** a new user reads the help or the README
- **THEN** they find how to run setup and then use its managed launcher
- **AND** they learn that offline cannot reach any model provider and that no unrestricted fallback is automatic

#### Scenario: Operator chooses a mode explicitly
- **WHEN** an operator reads the guidance
- **THEN** it explains that `ANTIGRAVITY_CONTAINER_NETWORK` selects offline, mirror, provider or unrestricted, that builds need `ANTIGRAVITY_CONTAINER_MAINTENANCE=1`, and that selecting a mode does not prove restricted readiness

### Requirement: Leftover delegation opt-in is refused

An exact `ANTIGRAVITY_CONTAINER_PODMAN=1` in the launch environment SHALL stop every session launch and build-only operation, in every network mode, before any engine query or image operation. After network-mode and setup admission, the diagnostic SHALL state that host Podman delegation was removed. It SHALL direct the operator to add needed images as toolchains and to unset the variable. Other values of the variable, and the former socket override, SHALL be ignored.

#### Scenario: Unrestricted launch with the old opt-in

- **WHEN** an operator starts an unrestricted session with `ANTIGRAVITY_CONTAINER_PODMAN=1`
- **THEN** the wrapper exits nonzero before querying an engine, names the variable, and points to image toolchains and `docs/toolchains.md`

#### Scenario: Configured restricted launch

- **WHEN** an offline or provider launch supplies the required configuration and sets `ANTIGRAVITY_CONTAINER_PODMAN=1`
- **THEN** the migration diagnostic appears before any engine query or state creation

#### Scenario: Restricted setup required

- **WHEN** a restricted launch sets the old opt-in and lacks its protected installation
- **THEN** setup guidance appears before any engine query or state creation

#### Scenario: Other values

- **WHEN** `ANTIGRAVITY_CONTAINER_PODMAN` is empty or `0`, or `ANTIGRAVITY_CONTAINER_PODMAN_SOCKET` is set
- **THEN** the launch proceeds as if the variables were unset, and no Podman socket is mounted

#### Scenario: Help and toolchain commands

- **WHEN** `--container-help` or `--container-toolchain list` runs with `ANTIGRAVITY_CONTAINER_PODMAN=1`
- **THEN** the command succeeds unchanged

### Requirement: Document verification input boundaries

Help and `docs/linux.md` SHALL explain that Unix launch endpoints require an absolute socket path beyond the root directory and that malformed or additional Podman verification records stop startup. Runtime guidance SHALL document the one-record launch format and its optional final LF.

#### Scenario: Diagnose rejected verification

- **WHEN** a user reads the connection and verification guidance
- **THEN** they find the endpoint constraint, the record format, normal terminator policy, and rejection of additional records
