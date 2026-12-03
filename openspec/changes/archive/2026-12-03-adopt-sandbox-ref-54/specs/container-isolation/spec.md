# Spec Delta

## ADDED Requirements

### Requirement: Launch inputs on SELinux hosts

Restricted launches SHALL mount verified, privately labeled copies of bound release files. With host CA trust enabled, a launch or build SHALL use a private staged copy of the selected bundle. On SELinux engines, the launcher SHALL label its newly created stage and state directories before use and refuse any existing mounted wrapper-owned directory that lacks a container-accessible label.

#### Scenario: Guard from a release that containers cannot map
- **WHEN** SELinux is enforcing and the release lives where confined containers cannot map or read its files
- **THEN** the session runs a staged copy of the guard whose digest matches the verified guard, with staged copies of the resolver configuration and, in mirror and provider modes, of the relay modules
- **AND** the release files keep their labels and the copies are removed with the session

#### Scenario: Existing directory without a container label
- **WHEN** SELinux is enabled and an existing state directory or toolchain library that the launch mounts has neither the shared container label nor a fixed filesystem context
- **THEN** the launch stops before creating the container, names the directory and directs the operator to rerun setup or to label that directory
- **AND** the launch does not relabel the directory

#### Scenario: Directory created by the launch
- **WHEN** SELinux is enabled and the launch creates a new state directory or toolchain library
- **THEN** it gives that new empty directory the shared container label before mounting it

#### Scenario: Session directory on an SELinux engine
- **WHEN** SELinux is enforcing and a launch creates its private session directory, in the egress runtime directory or the temporary directory
- **THEN** the new empty directory gets the shared container label before any session file is created in it
- **AND** the egress proxy can read its configuration and write its transport and logs, and the agent and the session container engine can read the session files mounted into them
- **AND** a failure to label it stops the launch before any container is created

#### Scenario: Host CA bundle on an SELinux engine
- **WHEN** SELinux is enforcing and a launch runs with host CA trust enabled for a custom bundle file in the operator's home directory
- **THEN** the launch writes a private `0400` copy of the bundle into the labeled session directory and mounts that copy read-only into the agent container (and into the session container engine when active)
- **AND** confined containers read the staged bundle without relabeling the operator's original file, and the staged copy is removed at shutdown

#### Scenario: Image build with host CA bundle on an SELinux engine
- **WHEN** SELinux is enforcing and `--container-build`, an on-demand build, or setup's guard-toolchain build runs with host CA trust enabled
- **THEN** the build creates a private temporary stage directory, gives the empty directory the shared container label before writing the `0400` bundle copy, passes the staged copy as `id=build-ca`, and removes the stage directory afterwards
- **AND** a failure to label the stage directory stops the build before invoking `podman build` and removes the stage directory

#### Scenario: Engine without SELinux
- **WHEN** the verified engine reports SELinux disabled
- **THEN** no label check or labeling takes place, and launches still mount staged release copies and staged host CA copies

#### Scenario: Operator workspace
- **WHEN** the operator's workspace has a label that confined containers cannot use
- **THEN** the launch neither labels nor checks it, and the engine reports any denial

## MODIFIED Requirements

### Requirement: Hardening controls are documented
Wrapper help and `docs/security.md` SHALL document the budget variables with defaults and accepted formats, the lifetime variable, the unsafe-workspace override with the refused directories, and that capabilities are dropped in every mode. They SHALL document the process rlimit fallback, its per-session scope, the condition under which it applies, and that memory and CPU have no fallback. They SHALL state that budgets and tmpfs sizes do not bound workspace or state storage growth. Help SHALL remain free of engine queries and state creation.

#### Scenario: Operator reads wrapper help
- **WHEN** the operator runs `--container-help`
- **THEN** the output lists `ANTIGRAVITY_CONTAINER_MEMORY_LIMIT`, `ANTIGRAVITY_CONTAINER_CPU_LIMIT`, `ANTIGRAVITY_CONTAINER_PIDS_LIMIT`, `ANTIGRAVITY_CONTAINER_RUN_TIMEOUT` and `ANTIGRAVITY_CONTAINER_ALLOW_UNSAFE_WORKSPACE` with their defaults
- **AND** it states that capabilities are dropped and budgets do not limit persistent storage
- **AND** no engine query or state creation occurs

#### Scenario: Operator reads about the process rlimit fallback
- **WHEN** the operator reads `docs/security.md` or wrapper help
- **THEN** it states that, without the `pids` controller, the process budget is enforced through the process rlimit per session when the host counts it per container
- **AND** it states that the usable process count is slightly below the budget because of container startup tasks

### Requirement: Resource budgets are verified, not assumed
Before starting the application, each launch SHALL inspect the created container and require each cgroup-enforced budget to equal its selected value and each budget whose controller is not delegated to have no cgroup limit. A mismatch or missing enforced limit SHALL stop startup with an actionable diagnostic, without a retry using weaker limits. Runtime verification SHALL measure the effective cgroup v2 limits inside the session in the same way.

#### Scenario: Engine ignores a budget
- **WHEN** the created container reports no limit or a different limit for a budget whose controller the engine delegates
- **THEN** the wrapper removes only its own container and exits non-zero before the application starts
- **AND** the diagnostic names rootless cgroup v2 controller delegation and the controllers the engine reported

#### Scenario: Unenforced budget unexpectedly present
- **WHEN** the created container reports a cgroup limit for a budget whose controller the engine does not delegate
- **THEN** the wrapper removes only its own container and exits non-zero before the application starts

#### Scenario: Effective limits are measured
- **WHEN** the real-engine runtime checks run a session with default and overridden budgets
- **THEN** the container's cgroup v2 `memory.max`, `pids.max` and `cpu.max` match the selected budgets for every delegated controller, and are absent or unlimited for the others
- **AND** on the process rlimit fallback, the session's soft and hard process rlimit equal the selected process budget
- **AND** a process count beyond the process limit fails inside the session, unless the process budget is unenforced

#### Scenario: Budgets do not bound persistent storage
- **WHEN** the operator reads `docs/security.md` (linked from `README.md`) or wrapper help
- **THEN** it states that the budgets and tmpfs sizes do not limit workspace or state storage growth
