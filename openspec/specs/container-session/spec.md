# container-session Specification

## Purpose

Admit Antigravity sessions only with an explicit network mode, and require a current local qualification bound to the host, engine, enforcement inputs and hardening settings before restricted launches.

## Requirements

### Requirement: Explicit network mode admission

Ordinary `agy` and shell launches SHALL use the effective `HULL_COBALT_NETWORK`, explicit or from the managed launcher. An unset or empty mode SHALL select `provider`. A provider launch without its protected installation or provider settings SHALL exit with status 1 and a `setup required:` message. The message SHALL name `--hull-setup` and the explicit-mode alternative. The refusal SHALL come before engine queries, state creation or image operations. It SHALL NOT prompt, run setup or start an application. Help, setup and `--hull-qualify` keep their own checks.

#### Scenario: Existing invocation without a mode

- **WHEN** a user runs `hull-cobalt.sh` with no `HULL_COBALT_NETWORK` and no provider settings, interactively or with redirected input
- **THEN** it exits with status 1 and the setup-required message before any engine call, without application output, state or runtime resources
- **AND** the message names `bash <wrapper> --hull-setup` and states that an operator can set `HULL_COBALT_NETWORK` explicitly

#### Scenario: Empty mode with provider settings

- **WHEN** `HULL_COBALT_NETWORK` is empty and the provider settings select a protected installation
- **THEN** the launch runs in provider mode

#### Scenario: Help without a mode

- **WHEN** `--hull-help` runs with no mode
- **THEN** help succeeds without engine calls or state side effects

#### Scenario: Options and other settings do not imply setup

- **WHEN** an unconfigured launch uses shell, build, worktree or YOLO, `HULL_COBALT_MAINTENANCE=1`, or state, image, endpoint or policy settings
- **THEN** it receives the same setup-required refusal
- **AND** files in the current directory never admit the launch

### Requirement: Session environment is fixed by the launcher
Every `agy` and shell session SHALL receive `TERM`, `COLORTERM`, `LANG` and `LC_ALL` when the host sets them, and SHALL set `USER` to the caller's name and `EDITOR` and `VISUAL` to `nano`. Unrestricted sessions SHALL also forward the host proxy variables in both cases. Restricted sessions SHALL NOT forward proxy variables. No session SHALL receive a credential except as the network-egress credential rules allow.

#### Scenario: Unrestricted environment
- **WHEN** an unrestricted session starts with `TERM`, `LANG` and `HTTPS_PROXY` set on the host
- **THEN** the session receives `TERM`, `LANG` and `HTTPS_PROXY`, `USER` with the caller's name, and `EDITOR=nano`

#### Scenario: Restricted environment
- **WHEN** an offline or provider session starts with `HTTPS_PROXY` set on the host
- **THEN** the session receives `TERM` when set, `USER` and `EDITOR=nano`, but not the host `HTTPS_PROXY`

### Requirement: Shell mode passes its arguments
`--hull-shell` SHALL start `/bin/bash` with the remaining arguments in every network mode. It SHALL never add `agy` arguments or the approval bypass.

#### Scenario: Shell command
- **WHEN** `--hull-shell -c "echo ok"` runs in offline, provider or unrestricted mode
- **THEN** Bash runs `-c` and `echo ok` as two arguments and prints `ok`

### Requirement: Session name and init process
Each create attempt SHALL set `CONTAINER_NAME` to the reserved container name and run with stdin from `/dev/null`. Unrestricted sessions SHALL run with `--init`. A failed create whose name holds this session's own container SHALL never count as a collision: that container SHALL be removed, or reported as unresolved.

#### Scenario: Session name inside the container
- **WHEN** an unrestricted session starts as `<prefix>-3`
- **THEN** it runs with `--init` and `CONTAINER_NAME=<prefix>-3`

#### Scenario: Own container behind a failed create
- **WHEN** create fails without publishing an ID and the engine reports this session's ownership label for the name
- **THEN** the wrapper returns the create status without retrying and removes that container

### Requirement: Read-only engine queries are bounded

Every read-only engine query (`info`, `version`, `ps`, image and container existence and inspection, the session container engine's readiness query) SHALL be bounded by a timeout. A response with a carriage return or extra records SHALL be refused. `create`, `start`, `build` and `pull` SHALL NOT be bounded.

#### Scenario: Stalled engine query

- **WHEN** a read-only engine query does not answer
- **THEN** the wrapper stops after the query timeout with the query's diagnostic and creates no container

### Requirement: First-user setup guidance
README, wrapper help and setup guidance SHALL name `--hull-setup` as the first step for new users. They SHALL explain the managed launcher and the explicit operator alternative. They SHALL state that provider is the default mode, and that offline sessions cannot reach any model provider.

#### Scenario: User follows first-run guidance
- **WHEN** a new user reads the help or the README
- **THEN** they find how to run setup and then use its managed launcher
- **AND** they learn that offline cannot reach any model provider and that no unrestricted fallback is automatic

#### Scenario: Operator chooses a mode explicitly
- **WHEN** an operator reads the guidance
- **THEN** it explains that `HULL_COBALT_NETWORK` selects offline, mirror, provider or unrestricted, that builds need `HULL_COBALT_MAINTENANCE=1`, and that selecting a mode does not prove restricted readiness

### Requirement: Preserve Podman verification response boundaries

The wrapper SHALL validate complete successful Podman verification responses, allowing zero or one final LF terminator. After removing at most one terminator, the launch response SHALL have exactly one record. Additional blank or nonblank records and CR characters SHALL be rejected before image operations or startup. Failed queries SHALL remain failures even when their output looks valid.

#### Scenario: Normal response termination

- **WHEN** a successful launch response contains one valid record, with no final LF or exactly one final LF
- **THEN** record-boundary validation accepts the response and the existing field checks still apply

#### Scenario: Extra blank records

- **WHEN** the verification response contains leading, interior, or additional trailing blank records beyond its required format
- **THEN** startup fails before image inspection, building, or session creation
- **AND** trailing newlines are not silently discarded to make the response valid

#### Scenario: Extra nonblank records or CR

- **WHEN** a response includes an additional nonblank record or a CR character
- **THEN** the wrapper rejects it as an invalid verification response

#### Scenario: Failed query with valid-looking output

- **WHEN** a verification query exits nonzero after writing otherwise valid records
- **THEN** startup fails and no image operation or session creation occurs

### Requirement: Document verification input boundaries

Help and `docs/linux.md` SHALL explain that Unix launch endpoints require an absolute socket path beyond the root directory and that malformed or additional Podman verification records stop startup. Runtime guidance SHALL document the one-record launch format and its optional final LF.

#### Scenario: Diagnose rejected verification

- **WHEN** a user reads the connection and verification guidance
- **THEN** they find the endpoint constraint, the record format, normal terminator policy, and rejection of additional records

### Requirement: Case-insensitive YOLO environment values

The wrapper SHALL parse `HULL_COBALT_YOLO` case-insensitively. Values `1`, `true`, and `yes` SHALL enable wrapper-added YOLO. Unset, empty, `0`, `false`, and `no` SHALL disable it. Other values SHALL fail before image operations or startup. Shell mode SHALL validate the value without adding agy arguments. Help and README SHALL document the accepted values, their effect on agy and the separate session isolation boundary.

#### Scenario: Mixed-case enabled values

- **WHEN** an agy invocation sets `HULL_COBALT_YOLO` to `TrUe`, `YeS`, or another capitalization of an enabled word
- **THEN** the wrapper adds `--dangerously-skip-permissions` before the unchanged user arguments, retaining their order and boundaries

#### Scenario: Mixed-case disabled values

- **WHEN** `HULL_COBALT_YOLO` is unset, empty, `0`, or any capitalization of `false` or `no`
- **THEN** the wrapper does not add `--dangerously-skip-permissions`
- **AND** explicit native arguments and saved settings retain their existing behavior

#### Scenario: Invalid values

- **WHEN** `HULL_COBALT_YOLO` is an unsupported value such as `enabled`, `2`, or a boolean word surrounded by spaces
- **THEN** the wrapper fails with accepted-value guidance before image inspection, building, or session creation

#### Scenario: Shell-mode compatibility

- **WHEN** shell mode receives any valid case-insensitive YOLO value
- **THEN** Bash starts without wrapper-added agy arguments
- **AND** invalid values remain errors in shell mode

#### Scenario: Exact Podman opt-in remains independent

- **WHEN** a valid mixed-case YOLO value is combined with `HULL_COBALT_PODMAN` equal to `1`, `TrUe`, or `YeS`
- **THEN** only exactly `1` stops the launch as a leftover delegation opt-in, independently of the YOLO value, and the other values are ignored
- **AND** YOLO normalization does not change workspace mounts or the read-only image filesystem

#### Scenario: Native permission arguments

- **WHEN** the caller supplies a native permission flag with wrapper-added YOLO disabled
- **THEN** agy receives that flag unchanged and persistent settings retain their existing behavior

### Requirement: Official CLI and compatible Linux runtime
The image SHALL distribute the official Google `agy` CLI for Linux amd64 and arm64 on a base compatible with Google requirements. Each architecture SHALL be installed from a recorded immutable release artifact URL. The artifact SHALL be verified against its recorded SHA-512 before installation. The image SHALL record the installed version.

#### Scenario: Build for a supported architecture
- **WHEN** the image is built for amd64 or arm64
- **THEN** the binary comes from that architecture's recorded artifact, matches its recorded SHA-512, matches the architecture, and `agy --version` reports the recorded version as a non-root user

#### Scenario: Checksum mismatch
- **WHEN** the downloaded artifact does not match its recorded SHA-512
- **THEN** the build fails without installing the binary

#### Scenario: Unsupported architecture
- **WHEN** an architecture without a recorded artifact is requested
- **THEN** the build fails with an explicit diagnosis without installing an incompatible binary

### Requirement: Complete documented toolset
The image SHALL include Google installation and runtime dependencies applicable to the CLI, Bash, Git, Python 3, OpenSSL, Bubblewrap, the Podman client, and documented search, editing, archive, and diagnostic tools. It SHALL NOT include OpenSpec, a D-Bus daemon, GNOME keyring or libsecret tools.

#### Scenario: Dependency inventory
- **WHEN** image verification runs under a non-root identity
- **THEN** the declared tools are available, required dynamic libraries are resolvable, `dbus-daemon` and `gnome-keyring-daemon` are absent, and the README distinguishes Google requirements from additional project tools

### Requirement: Image managed upgrades
The image SHALL disable automatic `agy` updates during sessions. Updates SHALL happen only by changing the recorded inputs and rebuilding the image explicitly. A rebuild after an input change SHALL download the changed artifacts again and verify their checksums; an explicit rebuild without input changes MAY reuse cached layers.

#### Scenario: Session on a read only root filesystem
- **WHEN** an ordinary session starts
- **THEN** `agy` uses the image binary without attempting to replace it and writes state or caches only to the designated paths

#### Scenario: Refresh requested
- **WHEN** `--hull-build` is requested after the recorded version or checksum changed
- **THEN** the build downloads the recorded artifacts again, verifies their checksums and labels the image with the new build-inputs hash
- **AND** the installed version equals the recorded version rather than the latest published release

### Requirement: Release artifact download honors the opt-in host CA
The recipe's download of the recorded agy release artifact SHALL verify TLS against the image's CA certificates plus the operator's selected CA bundle only when host CA trust is enabled, supplied as the same optional `build-ca` build secret. The artifact SHALL still be verified against its recorded SHA-512. Neither bundle SHALL remain in the image.

#### Scenario: TLS-intercepting network with host CA trust
- **WHEN** the runtime image is built with host CA trust enabled and a bundle that includes the network's interception CA
- **THEN** the artifact download verifies against that bundle, the SHA-512 check passes and the build completes

#### Scenario: Host CA trust disabled
- **WHEN** the runtime image is built without host CA trust
- **THEN** the download verifies only against the image's CA certificates

#### Scenario: Tampered artifact
- **WHEN** the downloaded artifact does not match the recorded SHA-512
- **THEN** the build fails, whatever CA bundle was used
