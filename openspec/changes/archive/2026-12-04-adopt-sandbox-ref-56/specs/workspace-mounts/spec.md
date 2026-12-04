## MODIFIED Requirements

### Requirement: Shared persistent state by default
With `ANTIGRAVITY_CONTAINER_STATE_DIR` unset or empty, the wrapper SHALL mount the selected configuration read/write at `/antigravity-home/.gemini` below an ephemeral home. The default source SHALL be the host's `~/.gemini` on native Linux and `<host_root>/antigravity-container/config` on managed desktop entries. `ANTIGRAVITY_CONTAINER_CONFIG_DIR` SHALL override that default. A nonempty `ANTIGRAVITY_CONTAINER_STATE_DIR` SHALL select an isolated persistent home mounted at `/antigravity-home`, holding `.gemini`, settings, sessions, caches and account tokens. On managed desktop entries setup SHALL propose `<host_root>/antigravity-container/state` for isolated state. Both paths SHALL be absolute without colon, CR or LF, checked before engine queries, and SHALL conflict when both are nonempty. Selected state SHALL be caller-owned, accessible and private before image operations, and SHALL never be recursively re-permissioned. Every child of an isolated home and the CA mount parent SHALL resolve inside the home and be private. A Windows state path strictly inside the host-verified sandbox root on confirmed `drvfs` or `9p` SHALL use the verified Windows ACL for privacy while still requiring ownership, access, and safe path resolution.

#### Scenario: Shared state by default
- **WHEN** no state variable is set on native Linux
- **THEN** the host `~/.gemini` is mounted at `/antigravity-home/.gemini` after the ownership and privacy checks, and the rest of the home is ephemeral
- **AND** the README states that other tools using `~/.gemini`, such as Gemini CLI, then share their files with the container

#### Scenario: Isolated state reused
- **WHEN** a second session starts with the same `ANTIGRAVITY_CONTAINER_STATE_DIR`
- **THEN** it finds previous settings and sessions without mounting the host home or host `~/.gemini`

#### Scenario: New state
- **WHEN** the selected state does not exist on a filesystem enforcing Unix permissions
- **THEN** it is created privately and validated before any image operation

#### Scenario: Insecure existing state
- **WHEN** the selected state allows group/other access or has incorrect ownership
- **THEN** startup fails before image operations with actionable guidance rather than silently changing existing permissions

#### Scenario: Configuration directory override
- **WHEN** `ANTIGRAVITY_CONTAINER_CONFIG_DIR` names a private absolute directory and `ANTIGRAVITY_CONTAINER_STATE_DIR` is unset or empty
- **THEN** it replaces the default shared configuration directory, and a relative value, or one combined with a nonempty `ANTIGRAVITY_CONTAINER_STATE_DIR`, fails before engine queries
- **AND** every session has `ANTIGRAVITY_CONTAINER_CONFIG_DIR=/antigravity-home/.gemini`, and the host value is never forwarded

#### Scenario: Isolated child escapes the home
- **WHEN** `.gemini` or the CA mount parent in an isolated home is a symbolic link that resolves outside the home, or grants group/other access
- **THEN** startup fails before image operations naming the path

#### Scenario: Isolated state overlaps the workspace
- **WHEN** a nonempty `ANTIGRAVITY_CONTAINER_STATE_DIR` overlaps the workspace or worktree parent
- **THEN** the wrapper exits with status 1 naming the variable before any engine query
- **AND** the shared configuration directory is not checked for overlap

#### Scenario: Host-backed shared state on a Podman Machine
- **WHEN** a managed macOS or Windows launch has a verified host sandbox root and no state overrides
- **THEN** `<host_root>/antigravity-container/config` is mounted at `/antigravity-home/.gemini`
- **AND** files written there remain available after exit and after machine recreation and setup

#### Scenario: Host-backed isolated state on a Podman Machine
- **WHEN** setup on a managed Podman Machine selects isolated state and accepts the default directory
- **THEN** the session uses `<host_root>/antigravity-container/state` for its persistent home
- **AND** the wrapper does not add a separate shared configuration mount

#### Scenario: Windows state privacy on a verified drive mount
- **WHEN** the Windows entry verifies private NTFS ACLs and non-reparse-point safety on `%USERPROFILE%\.config\sandboxes`, and the selected state directory resolves strictly inside it on confirmed `drvfs` or `9p`
- **THEN** the protected launcher uses the verified Windows ACL for privacy and still checks ownership, accessibility and path containment
- **AND** ordinary native and macOS paths and unverified drive paths remain subject to POSIX privacy checks

### Requirement: Read-only state
`ANTIGRAVITY_CONTAINER_READONLY_STATE`, a boolean (`1`, `true`, `yes`; empty, `0`, `false`, `no`), SHALL mount the configuration directory read-only below the ephemeral home, taken from the selected shared state, including the verified host sandbox root when active, or from the isolated home. That directory SHALL already exist and be accessible to the caller; the launcher SHALL NOT create it, check its owner or privacy, or pass it to restricted preparation as writable. The isolated home itself SHALL NOT be mounted.

#### Scenario: Read-only shared state
- **WHEN** `ANTIGRAVITY_CONTAINER_READONLY_STATE=1` is set and `~/.gemini` exists
- **THEN** the session sees it read-only and writes there fail

#### Scenario: Missing state
- **WHEN** read-only state is selected and the configuration directory does not exist
- **THEN** the launch stops before the engine and names the missing directory

#### Scenario: Read-only host-backed state on a Podman Machine
- **WHEN** `ANTIGRAVITY_CONTAINER_READONLY_STATE=1` is set and a managed macOS or Windows session uses the existing default configuration under the verified host sandbox root
- **THEN** the selected `<host_root>/antigravity-container/config` is mounted read-only and writes there fail
- **AND** the wrapper does not create missing state directories for the read-only launch
