# container-isolation Specification

## Purpose

Drop privileges and bound the resources of every Antigravity session container, verify the configured limits before the application starts, and document these controls.

## Requirements

### Requirement: Sessions have explicit resource budgets
Every agy and shell container SHALL be created with a memory limit, a CPU limit and a process limit for each budget whose cgroup v2 controller (`memory`, `cpu`, `pids`) the verified rootless engine delegates. The defaults SHALL be 6 GiB memory, 4 CPUs and 1024 processes. `HULL_COBALT_MEMORY_LIMIT`, `HULL_COBALT_CPU_LIMIT` and `HULL_COBALT_PIDS_LIMIT` SHALL override them. Only an unset variable SHALL select its default; no value SHALL disable a budget, and only a missing controller SHALL leave it unenforced.

#### Scenario: Accepted formats
- **WHEN** the operator sets a budget variable
- **THEN** memory accepts a positive integer with unit `k`, `m` or `g`, CPU accepts a positive decimal with at most three fractional digits up to 1024, and the process limit accepts an integer from 1 to 4194304

#### Scenario: Default budgets
- **WHEN** a session starts with none of the budget variables set on an engine delegating the `cpu`, `memory` and `pids` controllers
- **THEN** the container is created with 6 GiB memory, 4 CPUs and 1024 processes

#### Scenario: Operator overrides budgets
- **WHEN** the operator sets `HULL_COBALT_MEMORY_LIMIT=8g`, `HULL_COBALT_CPU_LIMIT=1.5` and `HULL_COBALT_PIDS_LIMIT=1024` on an engine delegating all three controllers
- **THEN** the container is created with exactly those limits

#### Scenario: Invalid or unbounded budget value
- **WHEN** a budget variable is set but empty or whitespace, zero, negative, `-1`, `max`, non-numeric, out of range, or has an unsupported unit
- **THEN** the wrapper exits with status 1 and names the variable before any engine query, state creation or image operation

#### Scenario: Controller not delegated
- **WHEN** the verified engine does not delegate the `cpu` controller
- **THEN** the container is created without a CPU limit, while the memory and process limits are still applied when their controllers are delegated
- **AND** the session continues and prints a notice naming the unenforced CPU budget and why it is unenforced

#### Scenario: Process controller not delegated
- **WHEN** the verified engine does not delegate the `pids` controller
- **THEN** the container is created with an explicitly unlimited cgroup process setting, so no engine default requests the missing controller
- **AND** the process budget follows the process rlimit fallback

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

### Requirement: Hardening controls are documented
Wrapper help and `docs/security.md` SHALL document the budget variables with defaults and accepted formats, the lifetime variable, the unsafe-workspace override with the refused directories, and that capabilities are dropped in every mode. They SHALL document the process rlimit fallback, its per-session scope, the condition under which it applies, and that memory and CPU have no fallback. They SHALL state that budgets and tmpfs sizes do not bound workspace or state storage growth. Help SHALL remain free of engine queries and state creation.

#### Scenario: Operator reads wrapper help
- **WHEN** the operator runs `--hull-help`
- **THEN** the output lists `HULL_COBALT_MEMORY_LIMIT`, `HULL_COBALT_CPU_LIMIT`, `HULL_COBALT_PIDS_LIMIT`, `HULL_COBALT_RUN_TIMEOUT` and `HULL_COBALT_ALLOW_UNSAFE_WORKSPACE` with their defaults
- **AND** it states that capabilities are dropped and budgets do not limit persistent storage
- **AND** no engine query or state creation occurs

#### Scenario: Operator reads about the process rlimit fallback
- **WHEN** the operator reads `docs/security.md` or wrapper help
- **THEN** it states that, without the `pids` controller, the process budget is enforced through the process rlimit per session when the host counts it per container
- **AND** it states that the usable process count is slightly below the budget because of container startup tasks

### Requirement: Engine default secrets mount is masked

Every agy and shell container SHALL be created with an empty read-only tmpfs at `/run/secrets`, in every network mode and with or without a session container engine. An engine default mount there, such as RHEL subscription secrets from `mounts.conf`, SHALL then be neither visible nor writable. No host configuration change SHALL be required.

#### Scenario: Host with a default secrets mount

- **WHEN** the engine's `mounts.conf` maps `/usr/share/rhel/secrets` to `/run/secrets`
- **THEN** the session has exactly one mount at `/run/secrets`, an empty tmpfs mounted read-only
- **AND** no host subscription file is readable inside the session

#### Scenario: Host without a default secrets mount

- **WHEN** the engine adds no mount at `/run/secrets`
- **THEN** the session still has the empty read-only tmpfs there and behaves as before

### Requirement: Terminal-compatible device mounts

Every agy and shell container SHALL keep automatic read-only tmpfs provisioning enabled, so that the engine provides `/dev` with its standard device nodes and a `devpts` at `/dev/pts` that allows pseudo-terminals, and a terminal attaches where `--read-only-tmpfs=false` would make `/dev` read-only. The container SHALL mask `/dev/shm` with an empty read-only tmpfs. Automatic provisioning SHALL add no writable path beyond the explicit temporary and guest storage mounts and the engine's `/dev`.

#### Scenario: Terminal attaches on an engine that mounts /dev read-only

- **WHEN** an interactive session starts with a terminal on Podman 5 with crun 1.27
- **THEN** the terminal attaches and `agy` starts without any host configuration change
- **AND** `/dev/pts` is present and `/dev/shm` is read-only and empty

#### Scenario: Pseudo-terminals are available to tools

- **WHEN** a process inside the session opens a pseudo-terminal, as agy does to run a tool command
- **THEN** the allocation succeeds through `/dev/ptmx`

#### Scenario: Temporary mounts keep their agy policy

- **WHEN** a session starts
- **THEN** `/tmp` keeps its executable 128 MiB policy, `/var/tmp` its `noexec` 64 MiB policy, `/run` its `noexec` 32 MiB policy and the ephemeral home its executable guest-scratch mount
- **AND** no writable `/var/log` tmpfs or writable `/dev/shm` is introduced by automatic provisioning

### Requirement: Only the systemd cgroup manager delegates controllers
A reported cgroup v2 controller SHALL count as delegated only when the verified rootless engine also reports the `systemd` cgroup manager. With `cgroupfs` or any other manager, no controller SHALL count as delegated, whatever the engine reports. An unverifiable cgroup manager response SHALL stop startup before image operations.

#### Scenario: cgroupfs engine reporting every controller
- **WHEN** a session starts on a rootless engine with the `cgroupfs` manager that reports `cpu`, `memory` and `pids`
- **THEN** the container is created without memory, CPU or cgroup process limits
- **AND** the session prints notices that the memory and CPU budgets are not enforced, naming the `cgroupfs` cgroup manager
- **AND** the process budget follows the process rlimit fallback

#### Scenario: systemd engine
- **WHEN** a session starts on a rootless engine with the `systemd` manager that reports `cpu`, `memory` and `pids`
- **THEN** the memory, CPU and cgroup process limits are applied as before

#### Scenario: Unverifiable cgroup manager
- **WHEN** the engine's cgroup manager response is empty, malformed or has more than one record
- **THEN** the wrapper exits non-zero before image operations or container creation

### Requirement: Process budget falls back to the process rlimit

When the verified engine does not delegate the `pids` controller and the engine host counts the process rlimit per container, the agent container's first process SHALL set its soft and hard process rlimit to the selected process budget before the container's program runs. The engine SHALL apply no process rlimit for the budget: one applied at creation counts every container of the user. Otherwise the process budget SHALL stay unenforced. Memory and CPU SHALL have no fallback.

#### Scenario: Process controller missing on a per-container host

- **WHEN** a session starts with the default budgets on an engine delegating `cpu` and `memory` but not `pids`, on a host that counts the process rlimit per container
- **THEN** the container's first process sets a soft and hard process rlimit of 1024 before the application, or the guard in restricted modes, runs
- **AND** the container is created without a cgroup process limit and without a process rlimit requested from the engine
- **AND** the memory and CPU limits are applied as before

#### Scenario: Process controller delegated

- **WHEN** the engine delegates the `pids` controller
- **THEN** the process budget is enforced only by the cgroup process limit
- **AND** the wrapper sets no process rlimit

#### Scenario: Per-container counting not established

- **WHEN** the engine does not delegate `pids` and the host is not known to count the process rlimit per container
- **THEN** the wrapper requests neither a cgroup process limit nor a process rlimit for the container
- **AND** the session continues with a notice that names the unenforced process budget and why the fallback was not applied

#### Scenario: Memory controller missing

- **WHEN** the engine does not delegate the `memory` controller
- **THEN** the memory budget stays unenforced and no substitute memory limit is set

#### Scenario: The session cannot raise its process rlimit

- **WHEN** a process in a session on the fallback tries to raise its soft or hard process rlimit above the selected budget
- **THEN** the attempt fails, because the session has no capabilities and no-new-privileges is set

#### Scenario: Concurrent sessions have independent limits

- **WHEN** two sessions on the fallback run at the same time and the first holds processes up to its limit
- **THEN** the second session can still create processes up to its own limit

#### Scenario: Other containers do not consume the session's budget

- **WHEN** other containers of the same user, such as proxies, engines or their nested containers, together hold more processes than the session's budget
- **THEN** the session starts, and can create processes up to its own budget

#### Scenario: The limit cannot be set

- **WHEN** the container's first process cannot set the process rlimit to the selected budget
- **THEN** the container stops before the application or the guard runs, and the launch exits non-zero

### Requirement: Process rlimit fallback is verified

When the process budget uses the rlimit fallback, each launch SHALL require the created agent container to start with the step that sets the selected budget, and to carry no process rlimit requested by the wrapper. Setup smoke and restricted qualification SHALL measure the effective limit inside the agent container. A mismatch SHALL stop startup or setup with an actionable diagnostic, without a retry using weaker limits.

#### Scenario: Engine drops the process rlimit

- **WHEN** the created container does not start with the step that sets the selected budget, for example because the engine dropped or replaced its entry command, or the step sets another value, or the container carries a process rlimit requested by the wrapper
- **THEN** the wrapper removes only its own container and exits non-zero before the application starts
- **AND** the diagnostic names the process rlimit fallback

#### Scenario: Effective rlimit is measured

- **WHEN** setup smoke or the restricted qualification probe runs inside an agent container on the fallback
- **THEN** it reads the effective soft and hard process rlimit and requires both to equal the selected budget
- **AND** it requires the cgroup process interface to be absent or unlimited

### Requirement: Sessions receive no Podman socket

No Podman API socket SHALL be mounted into an agy or shell session, in any network mode and with any state, YOLO or worktree setting. A session's Podman command SHALL reach only the session's own container engine, and only when the session has one.

#### Scenario: Session without library images

- **WHEN** a session starts while the toolchain library holds no image
- **THEN** `/run/podman/podman.sock` is absent and `CONTAINER_HOST` and `DOCKER_HOST` are unset

#### Scenario: Session with library images

- **WHEN** a session starts while the toolchain library holds an image
- **THEN** `CONTAINER_HOST` names the session's engine at `tcp://127.0.0.1:2375`, and no host Podman socket is mounted
- **AND** a host path outside the session's mounts stays inaccessible, also through containers started by the engine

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

### Requirement: Launch inputs on SELinux hosts

Restricted launches SHALL mount verified, privately labeled copies of bound release files. With host CA trust, a launch or build SHALL use a private staged copy of the bundle. On SELinux engines, the launcher SHALL label agent-exclusive scratch binds (`/hull-home`, `/hull-scratch`, `scratch_dirs`) privately with `:Z`, label the stage, state, session and guest cache directories it creates before use, and refuse any existing mounted wrapper-owned directory that lacks a container-accessible label.

#### Scenario: Guard from a release that containers cannot map
- **WHEN** SELinux is enforcing and the release lives where confined containers cannot map or read its files
- **THEN** the session runs a staged copy of the guard whose digest matches the verified guard, with staged copies of the resolver configuration and, in mirror and provider modes, of the relay modules
- **AND** the release files keep their labels and the copies are removed with the session

#### Scenario: Existing directory without a container label
- **WHEN** SELinux is enabled and an existing state directory, toolchain library, toolchain state directory, project cache directory, or trusted mirror cache directory (`~/.cache/hull/mirror`) that the launch mounts has neither the shared container label nor a fixed filesystem context
- **THEN** the launch stops before creating the container, names the directory and directs the operator to rerun setup or to label that directory
- **AND** the launch does not relabel the directory

#### Scenario: Directory created by the launch
- **WHEN** SELinux is enabled and the launch creates a new state directory, toolchain library, project cache directory, or trusted mirror cache directory
- **THEN** it gives that new empty directory the shared container label (`container_file_t:s0`) before mounting it

#### Scenario: Per-session scratch directories receive private container isolation on SELinux
- **WHEN** SELinux is enforcing and a session starts with guest scratch `/hull-home` and `/hull-scratch`
- **THEN** those agent-exclusive scratch bind mounts receive private per-container SELinux MCS labels (`:Z`) while the shared proxy/agent egress session directory and trusted mirror cache keep the shared `container_file_t:s0` label

#### Scenario: Session directory on an SELinux engine
- **WHEN** SELinux is enforcing and a launch creates its private session directory, in the egress runtime directory or the scratch directory
- **THEN** the new empty directory gets the shared container label before any session file is created in it
- **AND** the egress proxy can read its configuration and write its transport and logs, and the agent and the session container engine can read the session files mounted into them
- **AND** a failure to label it stops the launch before any container is created

#### Scenario: Host CA bundle on an SELinux engine
- **WHEN** SELinux is enforcing and a launch runs with host CA trust enabled for a custom bundle file in the operator's home directory
- **THEN** the launch writes a private `0400` copy of the bundle into the labeled session directory and mounts that copy read-only into the agent container (and into the session container engine when active)
- **AND** confined containers read the staged bundle without relabeling the operator's original file, and the staged copy is removed at shutdown

#### Scenario: Image build with host CA bundle on an SELinux engine
- **WHEN** SELinux is enforcing and `--hull-build`, an on-demand build, or setup's guard-toolchain build runs with host CA trust enabled
- **THEN** the build creates a private temporary stage directory, gives the empty directory the shared container label before writing the `0400` bundle copy, passes the staged copy as `id=build-ca`, and removes the stage directory afterwards
- **AND** a failure to label the stage directory stops the build before invoking `podman build` and removes the stage directory

#### Scenario: Engine without SELinux
- **WHEN** the verified engine reports SELinux disabled
- **THEN** no label check or labeling takes place, and launches still mount staged release copies and staged host CA copies

#### Scenario: Operator workspace
- **WHEN** the operator's workspace has a label that confined containers cannot use
- **THEN** the launch neither labels nor checks it, and the engine reports any denial

### Requirement: Ephemeral home disables image copy-up
When a session mounts an ephemeral `/hull-home` in shared-state or read-only-state mode, the mount SHALL bind a freshly created empty per-session guest scratch directory so the ephemeral home starts completely empty, inherits no image-layer files, caches, or root-owned directories, and never triggers image copy-up below nested state mounts.

#### Scenario: Ephemeral home does not copy image-layer files

- **WHEN** a session starts in shared-state or read-only-state mode with a guest-scratch ephemeral `/hull-home` and a nested mount below `/hull-home` (such as `/hull-home/.config/<dir>`)
- **THEN** `/hull-home` starts completely empty with no image-layer files or root-owned caches
- **AND** intermediate mount-point directories created inside that scratch directory are owned by the mapped caller and removed when the session ends
