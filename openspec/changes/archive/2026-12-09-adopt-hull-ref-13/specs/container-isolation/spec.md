## MODIFIED Requirements

### Requirement: Sessions drop all capabilities and privilege gains
Every agy and shell container SHALL drop all Linux capabilities and enable container-level no-new-privileges, in every network mode, with or without a session container engine and independently of `HULL_COBALT_YOLO`, in account and Gemini API-key modes. The wrapper SHALL NOT add a capability back or disable no-new-privileges to resolve an incompatibility, including one affecting an optional tool from the toolchain library. Such a limitation SHALL be documented.

#### Scenario: agy or shell session starts

- **WHEN** an agy or shell session starts in any network mode, with or without a session container engine
- **THEN** its container has zero inheritable, permitted, effective, bounding and ambient capabilities and no-new-privileges set
- **AND** `agy --version`, Bash and Git run with caller-owned persistence

#### Scenario: Account tokens work without capabilities

- **WHEN** an account-mode session starts, without a private D-Bus session or keyring
- **THEN** `agy` stores and reuses its account tokens in files in the private state, without capabilities and with no-new-privileges set
- **AND** if account sign-in cannot work, the wrapper adds no capability, bus or Unix-socket exception, and the limitation is recorded in the validation record

#### Scenario: Gemini API-key mode works without capabilities

- **WHEN** a session uses `modelProvider: gemini` without a terminal
- **THEN** agy starts and reports its native missing-key diagnostic without capabilities or privilege gains

#### Scenario: Session engine client works without capabilities

- **WHEN** a session runs Podman against its private engine
- **THEN** the client works with zero capabilities and no-new-privileges in the session container

#### Scenario: Incompatible optional tool is documented, not re-privileged

- **WHEN** an optional tool from the toolchain library fails only because capabilities or privilege gains are unavailable
- **THEN** the wrapper adds no capability and does not disable no-new-privileges
- **AND** the limitation is recorded in the validation record

## ADDED Requirements

### Requirement: Ephemeral home disables image copy-up
When a session mounts an ephemeral home tmpfs in shared-state or read-only-state mode, the mount SHALL disable image copy-up (`notmpcopyup`) so the ephemeral home starts empty and never inherits files, caches, or root-owned directories from the image layer below nested state mounts.

#### Scenario: Ephemeral home does not copy image-layer files

- **WHEN** a session starts in shared-state or read-only-state mode with an ephemeral home tmpfs and a nested mount below `/hull-home` (such as `/hull-home/.config/<dir>`)
- **THEN** the ephemeral home tmpfs is mounted with `notmpcopyup` and starts without image-layer content
- **AND** the runtime creates intermediate mount-point directories traversable by the non-root caller so the nested mount remains accessible
