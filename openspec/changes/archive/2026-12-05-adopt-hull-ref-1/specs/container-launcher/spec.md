# Spec Delta

## MODIFIED Requirements

### Requirement: Transparent wrapper interface
`hull-cobalt.sh` SHALL handle `--hull-build`, `--hull-shell`, `--hull-git-worktree`, `--hull-toolchain`, `--hull-setup`, `--hull-advanced-setup`, `--hull-qualify`, the internal `--hull-qualify-probe` and `--hull-help`, forwarding every other argument to `agy` while preserving order, spaces, and empty values. Wrapper help SHALL come from the shared core with Antigravity's agent part and SHALL describe the network contract.

#### Scenario: Normal CLI arguments
- **WHEN** the wrapper receives `--help`, a prompt containing spaces, or empty arguments
- **THEN** it passes them to the CLI without reinterpreting them as container options or shell code

#### Scenario: Wrapper help without runtime
- **WHEN** `--hull-help` is requested, even without Podman installed
- **THEN** the wrapper displays options and variables, including both setup commands, exits successfully, and neither creates directories nor starts builds or containers

#### Scenario: Setup options are not forwarded
- **WHEN** the wrapper receives `--hull-setup` or `--hull-advanced-setup`
- **THEN** it runs the corresponding setup workflow and never passes the option to `agy`

#### Scenario: Shell mode
- **WHEN** `--hull-shell` is requested with further arguments
- **THEN** Bash opens with the same mounts, identity and network mode, receives those arguments, and neither starts `agy` nor applies the YOLO flag

#### Scenario: Help describes the network contract
- **WHEN** wrapper help is requested
- **THEN** it names `HULL_COBALT_NETWORK` with its three values and the provider default, `HULL_COBALT_MAINTENANCE`, the profile, policy, runtime-directory, egress-image, configuration-directory and CA variables, and `--hull-qualify`
- **AND** it states the residual exfiltration limit of provider mode with the hosts of each base profile, and that the container has no keyring

### Requirement: Build and invocation preconditions

The wrapper SHALL use `HULL_COBALT_IMAGE` with default `localhost/hull-cobalt:latest`. It SHALL build the image only when absent (image-existence status 1) or when `--hull-build` is requested, and every build SHALL require the exact `HULL_COBALT_MAINTENANCE=1`. `--hull-build` without `agy` arguments SHALL validate every launch setting, build and exit without a session. With `agy` arguments it SHALL build and then start the session. A present image with a stale label SHALL be refused with the rebuild command. Other image-existence errors SHALL stop startup. It SHALL diagnose missing prerequisites before launch.

#### Scenario: Image absent

- **WHEN** the selected image does not exist and maintenance is authorized
- **THEN** it is built from the Containerfile alongside the wrapper, even when the current directory is an external project, and labeled with the hash of its build inputs

#### Scenario: Build only

- **WHEN** `--hull-build` runs under maintenance without `agy` arguments
- **THEN** the wrapper validates the launch settings, builds the image and exits without creating a session container

#### Scenario: Stale image

- **WHEN** the selected image exists but its `build-inputs-hash` label differs from the current build inputs
- **THEN** startup fails naming the rebuild command, without creating a session

#### Scenario: Build without maintenance authorization

- **WHEN** the image is absent or `--hull-build` is requested and `HULL_COBALT_MAINTENANCE` differs from exactly `1`
- **THEN** the wrapper exits nonzero naming the variable, without building, pulling or creating a session

#### Scenario: Image inspection fails

- **WHEN** image existence returns an error other than 1
- **THEN** startup fails without attempting a build or session creation

#### Scenario: Runtime unavailable

- **WHEN** Podman is absent, uses an unsupported remote context, or is not rootless
- **THEN** the wrapper fails with relevant instructions without starting the container

#### Scenario: Leftover delegation on a build-only invocation

- **WHEN** the operator sets HULL_COBALT_PODMAN=1 and runs --hull-build without agy arguments
- **THEN** the wrapper exits with migration guidance before any engine query or image operation

### Requirement: Private state preflight before image operations
The wrapper SHALL check the selected state lexically before engine queries, then complete private state creation, physical path resolution, ownership, accessibility, and mode validation after engine verification and before image inspection or build. The build-only operation SHALL check state lexically and skip state creation. Invalid state SHALL prevent image operations. Errors SHALL carry the wrapper prefix and name the path; no raw shell error SHALL replace them. Wrapper help SHALL remain free of engine and state side effects.

#### Scenario: Invalid existing state
- **WHEN** state is inaccessible, belongs to another user, allows group/other access, or cannot be resolved
- **THEN** normal startup fails before image inspection or build with `hull-cobalt:` and the path

#### Scenario: State creation fails
- **WHEN** the selected state directory cannot be created
- **THEN** startup fails before image operations naming the directory

#### Scenario: Engine query fails
- **WHEN** a missing state directory is selected and the engine query fails
- **THEN** the wrapper exits without creating the directory

#### Scenario: Later image failure
- **WHEN** state preflight succeeds but image inspection or build fails
- **THEN** the wrapper returns failure and the private state directory may already exist

### Requirement: Optional session lifetime limit
`HULL_COBALT_RUN_TIMEOUT` SHALL set the native engine lifetime of the session container in whole seconds. When it is unset, empty or `0`, no lifetime limit SHALL apply. Any other value that is not a positive decimal integer of at most ten digits SHALL fail with status 1 before engine queries. The limit SHALL be independent of the wrapper's interruption and cleanup deadlines.

#### Scenario: Lifetime disabled by default
- **WHEN** `HULL_COBALT_RUN_TIMEOUT` is unset
- **THEN** the session container is created without a lifetime limit

#### Scenario: Lifetime expires
- **WHEN** `HULL_COBALT_RUN_TIMEOUT=60` is set and the application is still running after 60 seconds
- **THEN** the engine stops the session container
- **AND** the wrapper prints a stderr notice that the session lifetime limit was reached
- **AND** the wrapper exits with the engine client's status and removes only its owned container

#### Scenario: Session ends before the limit
- **WHEN** the application exits before the limit
- **THEN** the wrapper propagates the application exit status unchanged and prints no lifetime notice

#### Scenario: Invalid lifetime value
- **WHEN** `HULL_COBALT_RUN_TIMEOUT` is negative, fractional or non-numeric
- **THEN** the wrapper exits with status 1 and names the variable before any engine query or state creation

### Requirement: Restricted forwarding and secret controls
Secret values SHALL NOT appear in wrapper-generated argv or diagnostics. Offline, mirror and provider modes SHALL forward no host proxy or CA variable. Provider mode SHALL forward only the selected policy profile's credential; offline and mirror modes SHALL forward none unless `HULL_COBALT_ENV_VARS` lists it. Unrestricted mode SHALL forward the host proxy variables but no credential unless `HULL_COBALT_ENV_VARS` lists it.

#### Scenario: Restricted forwarding
- **WHEN** offline, mirror or provider mode runs with `HTTPS_PROXY`, `no_proxy`, `SSL_CERT_FILE` and `GEMINI_API_KEY` set on the host
- **THEN** none of the host proxy or CA values reaches the session, offline and mirror forward no key unless `HULL_COBALT_ENV_VARS` lists it, and provider forwards `GEMINI_API_KEY` only with `gemini-api`

#### Scenario: Unrestricted forwarding
- **WHEN** unrestricted mode runs with `HTTPS_PROXY` and `GEMINI_API_KEY` set on the host
- **THEN** the session receives `HTTPS_PROXY`, and receives `GEMINI_API_KEY` only when `HULL_COBALT_ENV_VARS` names it

#### Scenario: Secret values stay out of argv
- **WHEN** a session forwards a dummy `GEMINI_API_KEY`
- **THEN** recorded engine arguments contain the variable name without its value
