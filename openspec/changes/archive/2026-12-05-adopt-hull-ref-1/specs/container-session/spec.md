# Spec Delta

## MODIFIED Requirements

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

### Requirement: Restricted launches require current local qualification
Before `offline`, `mirror` or `provider` application execution, the wrapper SHALL validate a protected successful report matching the effective launch inputs and current Linux boot. A protected managed launch SHALL run the fixed qualification gate if matching evidence is absent. Outside managed bootstrap, absent evidence SHALL require setup or explicit qualification as applicable. Per-launch enforcement checks remain mandatory.

#### Scenario: Changed environment or artifacts
- **WHEN** a managed restricted launch has a different eligible boot, engine, code, image, mode, policy or hardening identity
- **THEN** the bootstrap runs the credential-free gate using the effective identity and starts the application only after it succeeds
- **AND** the current report identifies what actually passed

#### Scenario: No matching report for a direct manual launch
- **WHEN** an operator starts a manually prepared restricted installation with no current report outside the managed bootstrap
- **THEN** startup stops with qualification guidance before application execution

#### Scenario: Missing prerequisites or unsafe evidence
- **WHEN** required prepared assets are missing or ineligible, the qualification report path is unsafe, or an existing report for the current identity is invalid
- **THEN** startup fails before application execution with a diagnostic and no unrestricted fallback
- **AND** bootstrap does not repair permissions or replace unsafe evidence

#### Scenario: Gate fails during bootstrap
- **WHEN** a managed restricted launch cannot complete all mandatory gate checks for its effective identity
- **THEN** startup reports the failed qualification, cleans up owned gate resources, and never starts the application

#### Scenario: No restricted session is requested
- **WHEN** the operator invokes help, a host management command that starts no session, or an unrestricted session
- **THEN** startup does not run restricted qualification

#### Scenario: Concurrent launches require the same evidence
- **WHEN** two managed launches need new reusable evidence for the same identity in the same release
- **THEN** one runs the gate at a time and the other checks for its successful report before running a gate of its own

#### Scenario: Matching evidence
- **WHEN** a trusted complete report matches the effective restricted workflow and all per-launch enforcement checks pass
- **THEN** `agy` or the requested shell can start with its existing argument, stdin, terminal and exit-status semantics
- **AND** a locally qualified combination without recorded full acceptance is visibly identified as not release-measured

#### Scenario: Explicit qualification operation
- **WHEN** the operator invokes the dedicated qualification operation without a current report
- **THEN** only the protected gate fixtures run through normal confinement and resource preparation
- **AND** no supplied application command or writable fixture can execute through the report-check exception

#### Scenario: Default mode is qualified as provider
- **WHEN** a launch leaves `HULL_COBALT_NETWORK` unset
- **THEN** the qualification check and every Python helper use `provider`, the mode the launcher resolved from the profile

#### Scenario: Explicit mirror needs mirror qualification
- **WHEN** a managed launch selects `mirror` and its only current report qualifies another mode
- **THEN** the fixed gate qualifies mirror mode before Antigravity can start
- **AND** the session uses the confined mirror and no provider policy or authentication method

### Requirement: Qualification binds agent hardening settings
The qualification identity of a restricted installation SHALL include:
- the agent capability and no-new-privileges settings.
- the selected memory, CPU and process budgets.
- the set of agent and proxy budgets actually enforced, as determined by the controllers the engine delegates.
- the mechanism enforcing each agent and proxy process budget: cgroup controller, process rlimit, or none.
- the session lifetime setting.

Different effective settings SHALL require new qualification evidence before application execution.

#### Scenario: Budget changed after qualification
- **WHEN** a restricted installation was qualified with default budgets and the operator launches with `HULL_COBALT_PIDS_LIMIT=1024`
- **THEN** the managed bootstrap qualifies the effective 1024-process budget before the application starts

#### Scenario: Matching settings
- **WHEN** the operator qualifies and launches with the same budgets and lifetime
- **THEN** the qualification check accepts the report

#### Scenario: Controller delegation changed after qualification
- **WHEN** an installation was qualified while `cpu` was not delegated and the engine later delegates `cpu`
- **THEN** the previous report does not qualify the new enforcement configuration and startup requires a new successful gate

#### Scenario: Process budget mechanism changed after qualification
- **WHEN** an installation was qualified with the agent process budget on the process rlimit fallback and the engine later delegates `pids`
- **THEN** the previous report does not qualify the new enforcement configuration and startup requires a new successful gate

### Requirement: Extra variables forwarded by name
`HULL_COBALT_ENV_VARS` SHALL list host variable names, separated by whitespace, to forward into the session by name, never by value. An invalid name SHALL stop the launch before any engine or state operation. Unset or empty variables SHALL NOT be forwarded. Reserved names SHALL be skipped with one notice each.

#### Scenario: Listed variable reaches the session
- **WHEN** `HULL_COBALT_ENV_VARS="GH_TOKEN"` is set and `GH_TOKEN` has a value
- **THEN** the session receives `GH_TOKEN` by name and the value is absent from engine arguments

#### Scenario: Names reserved by mode
- **WHEN** the list names a variable the launcher or agent part sets, a proxy or CA setting in a restricted mode, or `GEMINI_API_KEY` in a provider session using the `google-account` profile
- **THEN** that name is skipped with a notice and the session starts

#### Scenario: Invalid name
- **WHEN** the list contains a name such as `1BAD`
- **THEN** the launch stops before any engine query

### Requirement: Shell mode passes its arguments
`--hull-shell` SHALL start `/bin/bash` with the remaining arguments in every network mode. It SHALL never add `agy` arguments or the approval bypass.

#### Scenario: Shell command
- **WHEN** `--hull-shell -c "echo ok"` runs in offline, provider or unrestricted mode
- **THEN** Bash runs `-c` and `echo ok` as two arguments and prints `ok`

### Requirement: First-user setup guidance
README, wrapper help and setup guidance SHALL name `--hull-setup` as the first step for new users. They SHALL explain the managed launcher and the explicit operator alternative. They SHALL state that provider is the default mode, and that offline sessions cannot reach any model provider.

#### Scenario: User follows first-run guidance
- **WHEN** a new user reads the help or the README
- **THEN** they find how to run setup and then use its managed launcher
- **AND** they learn that offline cannot reach any model provider and that no unrestricted fallback is automatic

#### Scenario: Operator chooses a mode explicitly
- **WHEN** an operator reads the guidance
- **THEN** it explains that `HULL_COBALT_NETWORK` selects offline, mirror, provider or unrestricted, that builds need `HULL_COBALT_MAINTENANCE=1`, and that selecting a mode does not prove restricted readiness

### Requirement: Leftover delegation opt-in is refused

An exact `HULL_COBALT_PODMAN=1` in the launch environment SHALL stop every session launch and build-only operation, in every network mode, before any engine query or image operation. After network-mode and setup admission, the diagnostic SHALL state that host Podman delegation was removed. It SHALL direct the operator to add needed images as toolchains and to unset the variable. Other values of the variable, and the former socket override, SHALL be ignored.

#### Scenario: Unrestricted launch with the old opt-in

- **WHEN** an operator starts an unrestricted session with `HULL_COBALT_PODMAN=1`
- **THEN** the wrapper exits nonzero before querying an engine, names the variable, and points to image toolchains and `docs/toolchains.md`

#### Scenario: Configured restricted launch

- **WHEN** an offline or provider launch supplies the required configuration and sets `HULL_COBALT_PODMAN=1`
- **THEN** the migration diagnostic appears before any engine query or state creation

#### Scenario: Restricted setup required

- **WHEN** a restricted launch sets the old opt-in and lacks its protected installation
- **THEN** setup guidance appears before any engine query or state creation

#### Scenario: Other values

- **WHEN** `HULL_COBALT_PODMAN` is empty or `0`, or `HULL_COBALT_PODMAN_SOCKET` is set
- **THEN** the launch proceeds as if the variables were unset, and no Podman socket is mounted

#### Scenario: Help and toolchain commands

- **WHEN** `--hull-help` or `--hull-toolchain list` runs with `HULL_COBALT_PODMAN=1`
- **THEN** the command succeeds unchanged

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
