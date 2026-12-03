# Spec Delta

## ADDED Requirements

### Requirement: Shared launcher tests grouped by contract phase
Each test class in `tests/test_launcher.py` SHALL hold the cases of one phase of the launcher contract in `docs/launcher-contract.md`: arguments, host and state checks, mounts and image, the session container engine, creation, or shutdown. The class name SHALL name that phase, so a `-k` pattern selects one phase. The agent-profile cases and the fake engine's own checks SHALL keep separate classes.

#### Scenario: Change to shutdown handling
- **WHEN** a maintainer runs `tests/test_launcher.py` with the shutdown phase's `-k` pattern
- **THEN** every shared case of the signal, shutdown and recovery phase runs, and no case of another phase runs

#### Scenario: New shared case
- **WHEN** a change adds a shared launcher case
- **THEN** the case belongs to the class of the phase it verifies

### Requirement: Launcher tests do not wait out production bounds
A shared launcher test that stalls an engine call bounded by `timeout(1)` SHALL shorten that bound inside the test and assert the nominal bound that the core requested. It SHALL NOT wait for the production duration. A test that proves an engine call is unbounded SHALL show that no `timeout(1)` wraps the call. It SHALL NOT rely on wall time alone.

#### Scenario: Stalled read-only query
- **WHEN** a test stalls the engine's `info` query
- **THEN** the launch stops with the query diagnostic, the test log shows the nominal 10 s bound and its 1 s kill delay, and the test takes a fraction of 10 s

#### Scenario: Healthy build and session
- **WHEN** a test runs a build and a session that last longer than every launcher bound
- **THEN** the test log shows no `timeout(1)` around `build`, `create` or `start`, and the session outlives the 20 s shutdown budget

#### Scenario: Grace periods measured by the core
- **WHEN** a bound is measured by the core itself, such as the 5 s grace after a forwarded signal
- **THEN** the test keeps the real duration and runs it for one representative signal

### Requirement: Shared rules compared as tables
A rule that `launcher/core.sh` defines as a function and shares with `network/agent_budgets.py` SHALL be compared with the Python rule over its whole value table in one shell, with no wrapper launch per value. A shared rule written inline in the core SHALL be checked with one launch per outcome. Full launches SHALL show how each outcome of a rule appears in the created command and in the launch messages.

#### Scenario: Kernel table of the process budget
- **WHEN** the shared tests compare the process-budget mechanism for every listed kernel version, with and without the `pids` controller
- **THEN** the core's rule and the Python rule agree on each pair, and one launch for each of `cgroup`, `rlimit` and `none` checks the created command

#### Scenario: Regression in the core's copy of the rule
- **WHEN** the core's rule accepts a kernel version that the Python rule refuses
- **THEN** the table comparison fails and names the kernel version

### Requirement: Launch matrices cover each choice
A shared launcher test that varies launch options SHALL run each value of each option at least once. It SHALL run the full product only of options whose combination changes the result, for example the network mode and the process-budget mechanism. A test of accepted values of one variable SHALL include a rejected value of the same variable, so the test proves that the variable was checked.

#### Scenario: Hardening across modes
- **WHEN** the hardening test runs the offline and unrestricted modes
- **THEN** shared and isolated state, the default entry and the shell option each appear in at least one launch, and the full product of the four options does not run

#### Scenario: Accepted values stopped before the engine
- **WHEN** a test checks accepted values of a variable through launches that a later validation stops before any engine query
- **THEN** a rejected value of the same variable, in the same kind of launch, stops with that variable's own message

### Requirement: Agent-neutral macOS launcher
The shared launcher SHALL include a macOS entry path and guest bootstrap sourced from the reference. Wrapper identity and forwarding rules SHALL come from the agent profile and shared contracts. Setup SHALL package every guest-side file required by the bootstrap in the protected release.

#### Scenario: Comparing reference and wrapper launchers
- **WHEN** a sibling adopts the macOS launcher from a reference tag
- **THEN** the shared files match the tag byte for byte and contain no agent identifiers
- **AND** the adoption checklist names the thin entry update and the macOS validation steps

#### Scenario: Subsequent launch from another project
- **WHEN** a managed macOS session launches from a different project after setup
- **THEN** the guest bootstrap and Linux launcher are loaded from the protected release

### Requirement: Shared macOS entry tests
Shared tests SHALL exercise macOS dispatch and the guest bootstrap with synthetic machine metadata and a fake transport on Linux. Tests SHALL distinguish transport behavior they simulate from observations on a real macOS host.

#### Scenario: Transport regression
- **WHEN** the macOS entry drops an empty argument, accepts an ineligible machine, forwards a reserved variable, alters piped data or accepts a writable overlap
- **THEN** a shared test detects the regression without access to a Mac

#### Scenario: Linux and Windows invocation
- **WHEN** the existing Linux or Windows entry launches a session
- **THEN** its invocation continues through the corresponding launcher path

## MODIFIED Requirements

### Requirement: Launcher runs on the shared core
`antigravity-container.sh` SHALL be the thin entry script of the reference. It SHALL be identical to the reference's `sandbox-container.sh` after the wrapper name is replaced, and SHALL dispatch macOS to `launcher/macos/entry.py` and source `launcher/core.sh` with `agent/launcher.sh` and its arguments on Linux. `launcher/core.sh` SHALL be a byte-identical copy from the adopted reference tag, recorded in the reference-copy manifest. Shared lifecycle and security logic SHALL live in the shared launcher.

#### Scenario: Core edited in this wrapper
- **WHEN** `launcher/core.sh` differs from the adopted reference tag
- **THEN** the reference-copy test fails naming the file

#### Scenario: Entry script compared with the reference
- **WHEN** `antigravity-container.sh` is compared with the reference entry script after replacing the wrapper name
- **THEN** they are identical

### Requirement: Antigravity launcher tests cover only Antigravity's part

Antigravity's launcher behavior SHALL be tested by the shared `tests/test_launcher.py` and `tests/fake_podman.py`, copied unchanged from the reference tag. `tests/test_wrapper.py` SHALL test only Antigravity's hooks, agent data, credential rules per policy profile and shipped policy inventories. An Antigravity launcher case that the shared tests do not cover SHALL be added to the reference first, not kept as a wrapper copy.

#### Scenario: Wrapper runtime tests

- **WHEN** `bash tests/run-runtime.sh --wrapper` runs
- **THEN** it runs `tests/test_wrapper.py` against this checkout, using the reference release results for the shared launcher tests

#### Scenario: Approval bypass combinations

- **WHEN** tests/test_wrapper.py exercises enabled and disabled ANTIGRAVITY_YOLO in shared and isolated sessions
- **THEN** the agy bypass arguments follow ANTIGRAVITY_YOLO and the existing mount and hardening assertions continue to hold

#### Scenario: Retired host-service opt-in

- **WHEN** the shared launcher fixture checks the old Podman opt-in across network modes
- **THEN** the shared suite covers the early refusal and its migration diagnostic
