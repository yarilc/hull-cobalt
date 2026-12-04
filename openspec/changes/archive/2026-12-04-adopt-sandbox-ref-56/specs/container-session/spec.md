## MODIFIED Requirements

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
- **WHEN** a launch leaves `ANTIGRAVITY_CONTAINER_NETWORK` unset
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
- **WHEN** a restricted installation was qualified with default budgets and the operator launches with `ANTIGRAVITY_CONTAINER_PIDS_LIMIT=1024`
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
