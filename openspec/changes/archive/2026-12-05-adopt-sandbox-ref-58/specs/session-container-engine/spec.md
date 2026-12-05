# Spec Delta

## MODIFIED Requirements

### Requirement: Engine budgets
At launch the private engine SHALL use the effective sandbox CPU limit minus 2 CPUs, memory limit minus 2 GiB, and 90% of the task limit rounded down. CPU and memory SHALL have minima of 1 CPU and 512 MiB respectively, each capped at the corresponding sandbox limit. The task limit SHALL be at least 128. Enforcement, fallback, verification and reporting SHALL follow the agent's rules. Enforced cgroup budgets SHALL bound the engine and its nested containers together.

#### Scenario: Delegated controllers
- **WHEN** the outer rootless Podman uses the systemd cgroup manager and delegates `memory`, `cpu`, and `pids`
- **THEN** the launch applies and verifies the derived limits on the engine container while applying the full selected sandbox limits to the agent container

#### Scenario: Default engine budgets
- **WHEN** a private engine starts with the default sandbox limits and all three controllers are delegated
- **THEN** the engine receives 2 CPUs, 4 GiB, and 921 tasks
- **AND** these limits cover all its nested containers together

#### Scenario: Larger sandbox budgets
- **WHEN** the effective sandbox limits are 8 CPUs, 12 GiB, and 2048 tasks, and all three controllers are delegated
- **THEN** the engine receives 6 CPUs, 10 GiB, and 1843 tasks

#### Scenario: Minimum budgets warn
- **WHEN** a private engine starts with 2.5 CPUs, 2 GiB, and 100 tasks configured for the sandbox
- **THEN** the selected engine budgets are 1 CPU, 512 MiB, and 128 tasks
- **AND** launch emits a `WARNING` for each adjustment that names the engine resource, the sandbox limit, the result of the formula, and the selected engine budget

#### Scenario: CPU and memory minima respect smaller sandbox limits
- **WHEN** the effective sandbox limits are 0.5 CPU and 256 MiB
- **THEN** the selected engine CPU and memory budgets are 0.5 CPU and 256 MiB respectively
- **AND** the launcher warns about both adjustments

#### Scenario: Result equal to a minimum
- **WHEN** the result of a formula already equals that resource's minimum
- **THEN** the launcher issues no adjustment warning for that resource

#### Scenario: Cgroupfs engine
- **WHEN** the outer rootless Podman uses the cgroupfs cgroup manager
- **THEN** the launcher announces the engine's unenforced budgets with the same reasons as the agent's
- **AND** it applies and verifies the derived engine task budget through the engine's startup rlimit where the fallback is supported

#### Scenario: Derived limits fail verification
- **WHEN** the engine container omits or changes a required budget, applies a budget required to be absent, or its PID 1 process limit differs from the derived value on the fallback path
- **THEN** the launcher reports an engine budget mismatch and stops before starting the agent
