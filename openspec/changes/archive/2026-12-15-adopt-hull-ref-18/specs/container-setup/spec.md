# container-setup Delta

## MODIFIED Requirements

### Requirement: Setup labels wrapper-owned directories on SELinux hosts
When the verified engine reports SELinux enabled, guided setup SHALL list and (on basic apply or explicit advanced consent) label with `container_file_t:s0` any wrapper state directories, toolchain library, existing toolchain state directories, and existing guest cache roots (`~/.cache/hull/projects` and `~/.cache/hull/mirror`) lacking a container-accessible label, reporting each change. Setup SHALL label its disposable smoke workspace and SHALL never label operator workspaces.

#### Scenario: Fresh setup on an SELinux host
- **WHEN** the engine reports SELinux enabled and the state directories and toolchain library are in a home where confined containers cannot write or map files
- **THEN** the setup plan lists those directories for container labeling
- **AND** during apply setup labels them before the smoke check, the smoke session can write its configuration directory, and the preparation effects list each labeled directory

#### Scenario: Existing toolchain state and guest project cache labeled on SELinux
- **WHEN** the engine reports SELinux enabled and existing toolchain state directories or `${XDG_CACHE_HOME:-$HOME/.cache}/hull/projects` exist without a container-accessible label
- **THEN** the setup plan lists those directories for shared container labeling
- **AND** during apply setup gives them `container_file_t:s0` and reports each labeled directory in the preparation effects

#### Scenario: Existing trusted mirror cache labeled on SELinux
- **WHEN** the engine reports SELinux enabled and `${XDG_CACHE_HOME:-$HOME/.cache}/hull/mirror` exists without a container-accessible label
- **THEN** the setup plan lists that directory for shared container labeling
- **AND** during apply setup gives it `container_file_t:s0` and reports it in the preparation effects

#### Scenario: Directories already usable by containers
- **WHEN** a state directory, toolchain library, toolchain state directory, guest project cache root, or trusted mirror cache root already has the shared container label or lies on a filesystem mounted with a fixed context
- **THEN** setup neither lists nor relabels it

#### Scenario: Engine without SELinux
- **WHEN** the engine reports SELinux disabled
- **THEN** the plan lists no labeling and setup changes no label

#### Scenario: Operator workspaces
- **WHEN** setup prepares an installation
- **THEN** no operator workspace or project directory is listed or labeled

### Requirement: Persistent non-secret managed launch preferences

Setup SHALL save schema 3 non-secret preferences with the engine image identity and a managed launcher usable from any workspace without exports. Preferences and launcher code SHALL stay outside application-writable mounts and be validated before use. The launcher SHALL preserve arguments, stdin, terminal handling and the current directory. Direct invocation SHALL accept explicit runtime modes. An unset or empty effective mode SHALL select Antigravity's provider default, which needs the provider settings or gets setup guidance. The saved workspace scope SHALL apply only to session launches: host management commands (`--hull-toolchain`, `--hull-mirror`, `--hull-acl`, `--hull-netlog` and `--hull-cache`) SHALL reach the wrapper unchanged, with the saved `runtime_dir` supplied for `--hull-netlog` and `--hull-cache`.

#### Scenario: New terminal and workspace

- **WHEN** the user invokes the managed launcher in a new terminal from a separate workspace
- **THEN** the saved network, profile, state, service, CA and approval choices apply without modifying shell startup files
- **AND** the current directory determines the mounted workspace and container working directory

#### Scenario: Explicit environment overrides

- **WHEN** a supported runtime variable is explicitly present in the launch environment
- **THEN** its value, including an empty value, takes precedence over the saved default
- **AND** the effective configuration still passes existing conflict, privacy and enforcement checks

#### Scenario: Unsafe or malformed preferences

- **WHEN** managed preferences are untrusted, invalid or use an unsupported schema
- **THEN** the launcher fails before image operations or container creation without evaluating their contents as shell code

#### Scenario: Invoked dispatcher or alias is writable

- **WHEN** an invocation uses a dispatcher copy or a symlink chain with any entry inside a writable workspace or state mount
- **THEN** launch fails before application execution even if the configured command and final symlink target are protected
- **AND** relative paths and dot-dot components are interpreted with filesystem symlink semantics

#### Scenario: Legacy managed dispatcher needs migration

- **WHEN** an old managed dispatcher cannot identify its actual invocation path to the installed helper
- **THEN** normal launch fails with setup guidance while help and setup remain available
- **AND** setup atomically upgrades the recognized dispatcher without overwriting unrelated command files

#### Scenario: Saved mode supplies launch configuration

- **WHEN** a validated managed launcher supplies saved offline, mirror, provider or unrestricted mode and there is no network environment override
- **THEN** the wrapper uses that mode instead of its default
- **AND** existing mode-specific readiness and qualification checks still determine whether an application can start

#### Scenario: Empty network override is not replaced

- **WHEN** an operator explicitly sets `HULL_COBALT_NETWORK` to an empty value for a managed launch whose saved mode is offline, mirror or unrestricted
- **THEN** the empty value overrides the saved mode and the wrapper applies its provider default, with setup guidance when the provider settings are missing
- **AND** it does not silently restore the saved mode

#### Scenario: Explicit direct operator workflow

- **WHEN** an operator invokes the wrapper directly with a valid nonempty network mode and its required configuration
- **THEN** it proceeds through existing runtime checks without requiring managed preferences
- **AND** mode selection alone does not authorize maintenance or restricted qualification

#### Scenario: Toolchain command with the saved worktree scope

- **WHEN** setup saved the worktree scope and the operator runs the managed launcher with `--hull-toolchain list`, on Linux or through the Windows entry
- **THEN** the toolchain command lists the library and no session starts
- **AND** a session started by the same launcher still mounts the parent of the current directory

#### Scenario: Mirror command with the saved worktree scope
- **WHEN** setup saved the worktree scope and the operator invokes `--hull-mirror add` through the managed launcher
- **THEN** the management command runs on the host and validates the import against the effective widened workspace and state mounts

#### Scenario: Cache command with saved worktree scope and offline mode
- **WHEN** setup saved worktree scope and a custom `runtime_dir` (even in offline mode) and the operator invokes `--hull-cache list` through the managed launcher
- **THEN** `--hull-cache` reaches the wrapper as the first argument without prepending `--hull-git-worktree`
- **AND** the saved `runtime_dir` is supplied so retained `netlog` storage is included in inspection and pruning

### Requirement: Protected complete installation
Setup SHALL prepare all files needed for the selected workflow in a native installation outside writable workspace, worktree-parent and state trees, including the shared launcher core and the agent launcher part. It SHALL validate ownership, ancestor permissions and overlaps, create missing private directories, and refuse unsafe existing paths without recursive permission repair, credential imports, relabeling or added privileges. When a host sandbox data directory is active, setup SHALL allow the wrapper's own writable state mounts inside `<host_root>/<wrapper>/` and `<host_root>/shared/<shared_dir>` while keeping workspaces outside `<host_root>` and isolating state mounts from `machine.json`, `preferences.json`, `shared/mirrors/`, `shared/toolchains/`, `shared/acl/`, `shared/.agents`, and sibling wrapper directories.

Managed launches SHALL verify the entry script, the launcher core and the agent launcher part as protected files. Setup and its smoke checks SHALL ignore host values of `HULL_COBALT_ENV_VARS` and `HULL_COBALT_READONLY_STATE`.

#### Scenario: Checkout on a Windows mount
- **WHEN** setup runs from a checkout on a permission-emulating Windows filesystem and the user selects a valid native installation
- **THEN** it copies the required installation inputs to native storage and validates them there
- **AND** it does not require executing a compiled guard on the source mount

#### Scenario: Unsafe installation or state path
- **WHEN** a chosen path has unsafe ancestors, cannot enforce private permissions (and is not under a Windows host-NTFS-ACL-verified sandbox root on `drvfs`), or overlaps an application-writable mount
- **THEN** setup identifies the path and fails without modifying existing permissions or claiming completion

#### Scenario: Host sandbox control and sibling paths stay isolated from state mounts
- **WHEN** setup or a managed launch with `<host_root>` active selects a writable state directory that equals `<host_root>`, `<host_root>/<wrapper>`, or `<host_root>/shared`, or overlaps `machine.json`, `preferences.json`, `shared/mirrors/`, `shared/toolchains/`, `shared/acl/`, `shared/.agents`, or another wrapper's subtree
- **THEN** validation fails before image preparation or container launch naming the conflicting path

#### Scenario: Installed launcher core
- **WHEN** setup completes an installation
- **THEN** the release contains `launcher/core.sh` and `agent/launcher.sh` as protected files, and a managed launch refuses a release where either is writable by others
