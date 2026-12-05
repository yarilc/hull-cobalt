# Spec Delta

## MODIFIED Requirements

### Requirement: Dedicated interactive setup invocation
`--hull-setup` SHALL run basic setup and `--hull-advanced-setup` SHALL run advanced setup before ordinary runtime preflight. Each command SHALL require an interactive terminal and SHALL be used alone. Setup SHALL never implicitly start an ordinary `agy` session. Wrapper help SHALL take precedence, describe both commands and remain side effect free.

#### Scenario: Setup before runtime configuration exists
- **WHEN** an interactive user requests either setup command with missing provider settings, no protected installation or an absent image
- **THEN** setup runs its prerequisite checks and questionnaire without requiring them first
- **AND** the option is not forwarded to `agy`

#### Scenario: Unattended or ambiguous invocation
- **WHEN** a setup command has no interactive terminal, or is combined with the other setup command or with shell, build, worktree or `agy` arguments
- **THEN** it fails with usage guidance before mutations or image operations

#### Scenario: Help takes precedence
- **WHEN** wrapper help is requested together with either setup command and invalid configuration
- **THEN** help succeeds without loading managed preferences, prompting or requiring Podman
- **AND** it describes both setup commands

### Requirement: Workflow questionnaire with explicit defaults
Basic setup SHALL select `provider` with a saved `gemini` method, or with `account`, the first method of the profile. For choices omitted from the basic questionnaire it SHALL resolve the defaults advanced setup would offer, including compatible saved settings from protected guest preferences or portable host preferences, subject to the basic overrides for networking, resources, CA trust and YOLO. Advanced setup SHALL explain and collect network, authentication, state, paths, CA trust, permission bypass and workspace scope, offering saved choices on rerun.

#### Scenario: First basic setup
- **WHEN** Antigravity is installed for the first time through basic setup
- **THEN** setup selects `provider` with the `account` method and the `google-account` profile
- **AND** it uses the current workspace and shared state at `<host_root>/hull-cobalt/config` on a managed Podman Machine or `~/.gemini` on native Linux, with default installation, command and runtime paths

#### Scenario: Basic rerun over advanced preferences
- **WHEN** basic setup reruns over an installation whose saved mode is offline, mirror or unrestricted
- **THEN** basic setup selects `provider`
- **AND** it keeps the applicable saved choices for the omitted settings, including a saved `gemini` method, state mode, worktree scope and session lifetime

#### Scenario: First setup choices
- **WHEN** advanced setup runs on a host where a same-host launch service is reachable or can be started
- **THEN** network options distinguish offline, mirror, provider-restricted and unrestricted use, and provider questions list the `account` and `gemini` methods with their hosts
- **AND** accepting the first-run network/authentication defaults selects provider/`account`
- **AND** shared host credentials, isolated fresh state, worktree-parent exposure and permission bypass are explained before selection

#### Scenario: Provider selected
- **WHEN** advanced setup selects provider mode and the `gemini` method without `GEMINI_API_KEY` set, and a same-host launch service is reachable or can be started
- **THEN** setup selects the protected `gemini-api` profile and reports authentication as pending
- **AND** the `account` method selects the separate `google-account` profile

#### Scenario: State defaults follow the reference
- **WHEN** the user reviews the state question in advanced setup on a first run
- **THEN** on macOS and Windows setup proposes `<host_root>/hull-cobalt/config` for shared state and `<host_root>/hull-cobalt/state` for isolated state
- **AND** on native Linux it proposes `~/.gemini` and `~/.local/share/hull-cobalt/home` respectively
- **AND** the saved shared choice launches with an empty `HULL_COBALT_STATE_DIR` and the selected `HULL_COBALT_CONFIG_DIR`

#### Scenario: Previously saved network mode
- **WHEN** advanced setup is rerun with a saved configuration, including explicit offline or mirror mode, and a same-host launch service is reachable or can be started
- **THEN** the saved network mode remains the proposed choice instead of the first-run provider default

#### Scenario: Operator selects mirror networking
- **WHEN** a same-host launch service is available or startable and the operator chooses mirror mode in advanced setup
- **THEN** setup asks for the upstream request-visibility acknowledgement unless it is recorded, and proceeds without a provider policy or authentication question

### Requirement: Optional authority requires deliberate selection
Advanced setup SHALL explain and require explicit selection of unrestricted networking, permission bypass, worktree-parent exposure and host CA trust. Basic setup SHALL enable Antigravity permission bypass (`HULL_COBALT_YOLO`) and SHALL require opt-in for host CA trust. Neither workflow SHALL offer host Podman delegation. Using the host launch service SHALL NOT implicitly grant its socket to the application.

#### Scenario: Restricted networking and delegation conflict
- **WHEN** a rerun finds saved preferences that enable delegation, with any network mode
- **THEN** setup explains that delegation was removed and that image toolchains replace it, and saves the preferences without it
- **AND** it never silently broadens networking

#### Scenario: Launch service without delegation
- **WHEN** setup enables or uses the API service for restricted launch
- **THEN** no saved setting grants its socket, or any other Podman socket, to the application

#### Scenario: Supported permission bypass
- **WHEN** basic setup runs for Antigravity
- **THEN** its plan and saved preferences enable `HULL_COBALT_YOLO`, so managed `agy` launches add `--dangerously-skip-permissions`
- **AND** advanced setup asks for permission bypass with the saved choice, or disabled on a first run, as its default

### Requirement: Installed host prerequisites only
Setup SHALL check that Podman is installed and the chosen engine supports Linux rootless operation. It SHALL diagnose missing user-session, rootless, native-storage and selected-mode dependencies with actionable guidance. It SHALL NOT install host packages, invoke privilege escalation, edit subordinate ID ranges, enable lingering or modify system-wide WSL configuration. On macOS and Windows, the host entry MAY initialize and configure the user-scoped dedicated Podman Machine through the installed `podman` CLI without privilege escalation or modifying `.wslconfig` or `~/.config/containers/containers.conf`.

#### Scenario: Podman missing or rootless unavailable
- **WHEN** Podman is absent or the engine cannot operate rootlessly
- **THEN** setup stops before image operations and reports the prerequisite and next action
- **AND** no package manager, sudo command or rootful fallback runs

#### Scenario: Unsupported restricted platform
- **WHEN** the selected restricted mode fails the existing platform or enforcement prerequisites
- **THEN** setup reports that mode as unavailable and does not publish a ready configuration or select unrestricted mode automatically

#### Scenario: Dedicated Podman Machine preparation stays user-scoped
- **WHEN** macOS or Windows setup initializes or configures the dedicated `hull` Podman Machine
- **THEN** it uses only the installed user-scoped `podman` CLI and writes shared machine settings under the user's `~/.config/hull/machine.json`
- **AND** it does not install packages, escalate privileges, edit `~/.config/containers/containers.conf`, or edit `%USERPROFILE%\.wslconfig`

### Requirement: Protected complete installation
Setup SHALL prepare all files needed for the selected workflow in a native installation outside writable workspace, worktree-parent and state trees, including the shared launcher core and the agent launcher part. It SHALL validate ownership, ancestor permissions and overlaps, create missing private directories, and refuse unsafe existing paths without recursive permission repair, credential imports, relabeling or added privileges. When a host sandbox data directory is active, setup SHALL allow the wrapper's own state mounts inside `<host_root>/<wrapper>/` and `<host_root>/shared/<shared_dir>` while keeping workspaces outside `<host_root>` and isolating state mounts from `machine.json`, `preferences.json`, `shared/mirrors/`, `shared/toolchains/`, and sibling wrapper directories.

Managed launches SHALL verify the entry script, the launcher core and the agent launcher part as protected files. Setup and its smoke checks SHALL ignore host values of `HULL_COBALT_ENV_VARS` and `HULL_COBALT_READONLY_STATE`.

#### Scenario: Checkout on a Windows mount
- **WHEN** setup runs from a checkout on a permission-emulating Windows filesystem and the user selects a valid native installation
- **THEN** it copies the required installation inputs to native storage and validates them there
- **AND** it does not require executing a compiled guard on the source mount

#### Scenario: Unsafe installation or state path
- **WHEN** a chosen path has unsafe ancestors, cannot enforce private permissions (and is not under a Windows host-NTFS-ACL-verified sandbox root on `drvfs`), or overlaps an application-writable mount
- **THEN** setup identifies the path and fails without modifying existing permissions or claiming completion

#### Scenario: Host sandbox control and sibling paths stay isolated from state mounts
- **WHEN** setup or a managed launch with `<host_root>` active selects a state directory that equals `<host_root>`, `<host_root>/<wrapper>`, or `<host_root>/shared`, or overlaps `machine.json`, `preferences.json`, `shared/mirrors/`, `shared/toolchains/`, or another wrapper's subtree
- **THEN** validation fails before image preparation or container launch naming the conflicting path

#### Scenario: Installed launcher core
- **WHEN** setup completes an installation
- **THEN** the release contains `launcher/core.sh` and `agent/launcher.sh` as protected files, and a managed launch refuses a release where either is writable by others

### Requirement: Mode-specific image and guard preparation
Setup SHALL prepare the runtime image via the wrapper's build-only command, the digest-pinned session engine image, and the engine seccomp profile. Restricted modes SHALL add a static guard and digest manifest. Antigravity's default mode, provider, SHALL add a selected policy, private runtime directory, and immutable proxy image. Mirror and provider setup SHALL prepare the egress service with protected mirror modules, trust, and qualification inputs, reusing suitable artifacts unless refreshed.

#### Scenario: Fresh provider setup
- **WHEN** provider setup is approved with no prepared artifacts
- **THEN** setup prepares the pinned build inputs and the toolchain, runtime, engine and proxy images, compiles the guard and validates its manifest and policy
- **AND** launch preferences refer to an inspected immutable proxy image rather than an unresolved local tag

#### Scenario: Offline or unrestricted setup
- **WHEN** setup prepares offline mode
- **THEN** it prepares the runtime, the guard and the engine image without requiring a provider proxy image or authentication
- **AND** unrestricted setup requires neither the restricted guard nor provider proxy components

#### Scenario: Preparation fails
- **WHEN** an image build, image inspection, guard compilation or validation fails
- **THEN** setup reports the failed stage and leaves the last working installation selected
- **AND** it does not substitute a different policy, toolchain or network mode

#### Scenario: Engine image and profile recorded
- **WHEN** setup prepares any mode
- **THEN** the installation records the engine image identity and the engine seccomp profile, and a later setup reuses them unless their inputs or the engine host's default profile changed

#### Scenario: Fresh mirror setup
- **WHEN** mirror setup is approved with no prepared artifacts
- **THEN** setup prepares the guard and trusted mirror service and qualifies them through the selected runtime path
- **AND** setup prepares the private profile library and reports authentication as not applicable

#### Scenario: Runtime image built by the wrapper

- **WHEN** setup needs the runtime image
- **THEN** it runs the wrapper's `--hull-build` without agy arguments, so the image carries the current `build-inputs-hash` label

### Requirement: Persistent non-secret managed launch preferences

Setup SHALL save schema 3 non-secret preferences with the engine image identity and a managed launcher usable from any workspace without exports. Preferences and launcher code SHALL stay outside application-writable mounts and be validated before use. The launcher SHALL preserve arguments, stdin, terminal handling and the current directory. Direct invocation SHALL accept explicit runtime modes. An unset or empty effective mode SHALL select Antigravity's provider default, which needs the provider settings or gets setup guidance. The saved workspace scope SHALL apply only to session launches: host management commands such as `--hull-toolchain` and `--hull-mirror` SHALL reach the wrapper with their arguments unchanged.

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

### Requirement: Credential-preserving authentication assistance
Setup SHALL NOT copy credentials, collect or persist API keys or tokens in setup preferences, or call a model. Authentication SHALL use the chosen installed sandbox and its network and CA policies. For the `account` method, whose profile declares empty `login_args`, advanced setup SHALL offer an interactive sign-in through the installed wrapper without arguments; basic setup SHALL name the command that starts it without asking. For API-key methods setup SHALL report the variable to supply.

#### Scenario: Interactive account sign-in accepted
- **WHEN** the operator selects `account` in advanced setup and accepts the sign-in offer
- **THEN** setup starts the installed wrapper with no `agy` arguments on the terminal, in a scratch workspace, with the saved mode and policies
- **AND** the operator completes Google's URL and code flow in `agy`, exits, and setup reports authentication as verified only when the session exits successfully

#### Scenario: Interactive account sign-in declined
- **WHEN** the operator declines the advanced offer or the session fails, in setup started from a Linux shell
- **THEN** setup keeps the sandbox ready, reports authentication as pending and names the managed command to start for sign-in

#### Scenario: Account sign-in after basic setup
- **WHEN** basic setup completes with the `account` method
- **THEN** it asks no sign-in question and starts no `agy` session
- **AND** it reports authentication as pending, says that existing shared account credentials may already be usable, and names the command to start for sign-in inside the interactive session

#### Scenario: API key unavailable
- **WHEN** the `gemini` method is selected but `GEMINI_API_KEY` is not set
- **THEN** sandbox preparation can complete with authentication explicitly pending and instructions for supplying the key through the existing runtime mechanism
- **AND** no paid model request is made automatically
- **AND** no port is published and no host-network exception is added for a browser callback

#### Scenario: Interactive sign-in postponed from the Windows entry
- **WHEN** setup started by the Windows entry selects `account`, and basic setup completes, the operator declines the advanced offer or the sign-in session fails
- **THEN** the next authentication action names `hull-cobalt.ps1` with no arguments and no distribution path, and says to sign in inside the interactive session

#### Scenario: Mirror mode skips authentication assistance
- **WHEN** setup prepares a mirror workflow
- **THEN** setup offers no login or API-key prompt and reports authentication as not applicable

### Requirement: Saved budgets govern managed launches and verification
The managed launcher SHALL supply the saved budgets and lifetime through `HULL_COBALT_MEMORY_LIMIT`, `HULL_COBALT_CPU_LIMIT`, `HULL_COBALT_PIDS_LIMIT` and `HULL_COBALT_RUN_TIMEOUT` when these are absent from the launch environment. An explicitly present variable SHALL take precedence. Setup smoke and qualification SHALL use the saved values for every budget the engine can enforce, through its cgroup controller or the process rlimit fallback.

#### Scenario: Managed launch uses saved budgets
- **WHEN** the user launches through the managed command with no budget variables exported
- **THEN** the agent container receives the saved budgets and lifetime
- **AND** a restricted launch reuses the setup report when it matches the current identity and is reusable, or qualifies the same settings for the current host

#### Scenario: Explicit override differs from qualified values
- **WHEN** the user exports `HULL_COBALT_MEMORY_LIMIT=16g` for a restricted managed launch qualified with `4g`
- **THEN** the managed bootstrap qualifies the effective 16g limit and starts the application only after qualification succeeds

#### Scenario: Smoke verifies saved values
- **WHEN** setup runs its installed smoke check
- **THEN** the smoke compares the effective cgroup limits of every cgroup-enforced budget with the saved budgets, not with ambient environment values
- **AND** when the process budget uses the rlimit fallback, it compares the effective soft and hard process rlimit with the saved process budget
- **AND** it requires every budget whose controller is missing to have no cgroup limit

#### Scenario: Setup plan names unenforced budgets
- **WHEN** setup runs on an engine that does not delegate the `cpu` controller
- **THEN** the setup plan lists the CPU budget as not enforced, with the missing controller, and setup continues without an extra question

#### Scenario: Setup plan names the process rlimit fallback
- **WHEN** setup runs on an engine that does not delegate the `pids` controller, on a host that counts the process rlimit per container
- **THEN** the setup plan lists the process budget as enforced through the process rlimit, with the missing controller, and setup continues without an extra question

#### Scenario: Setup plan names a cgroup manager without limits
- **WHEN** setup runs on a rootless engine with the `cgroupfs` cgroup manager that reports every controller
- **THEN** the setup plan lists no enforced cgroup budget, names the `cgroupfs` manager as the reason for the memory and CPU budgets, and lists the process budget mechanism
- **AND** setup continues without an extra question

### Requirement: Setup without a launch service offers only unrestricted networking
Setup SHALL check, read-only, whether a same-host Unix launch service answers at `CONTAINER_HOST`, the saved endpoint or the default endpoint. When none answers, basic setup SHALL stop with guidance to make one available. Advanced setup SHALL also check whether a usable systemd user manager could start one; when neither holds, it SHALL offer only unrestricted networking, explain why and require explicit confirmation.

#### Scenario: Host without systemd user manager or service
- **WHEN** setup runs where no launch service answers and `systemctl --user` is missing or fails, as in a Podman machine distribution on WSL
- **THEN** basic setup stops with status 1 and names `--hull-advanced-setup`, without enabling a service, applying an installation or falling back to unrestricted
- **AND** advanced setup states that offline, mirror and provider networking need a same-host service and that none is available or startable, asks for explicit confirmation of unrestricted networking and saves the local engine as the launch endpoint

#### Scenario: Local endpoint leaves CONTAINER_HOST unset
- **WHEN** the saved launch endpoint is the local engine
- **THEN** the smoke check and managed launches run Podman without `CONTAINER_HOST`, and the launcher treats an empty `CONTAINER_HOST` or `CONTAINER_CONNECTION` as unset, because Podman treats a set variable as a remote context even when it is empty

#### Scenario: Confirmation declined
- **WHEN** the user declines unrestricted networking in advanced setup in that situation
- **THEN** setup ends with status 1 without changes and explains how to make a service available: start a same-host Podman service, or set `CONTAINER_HOST` to its Unix endpoint, then rerun setup

#### Scenario: Saved restricted mode without a service
- **WHEN** setup is rerun over saved offline, mirror or provider networking and no service is reachable or startable any longer
- **THEN** basic setup refuses to replace it with unrestricted
- **AND** advanced setup does not propose the saved restricted mode, states that the saved mode cannot be kept, and changes to unrestricted only after explicit confirmation

#### Scenario: Service reachable or startable
- **WHEN** a launch service answers at one of the checked endpoints, or a usable systemd user manager exists
- **THEN** advanced setup offers every mode the profile allows, as before
- **AND** basic setup proceeds only when a service answers at a checked endpoint

#### Scenario: Explanation names no runtime directory
- **WHEN** setup explains how to make a service available
- **THEN** the explanation refers to the setup guide and names no socket path derived from `XDG_RUNTIME_DIR`

### Requirement: Setup started by the Windows entry
When the Windows entry starts setup, setup SHALL omit the shell `PATH` guidance and the managed-command lines for launching and reviewing setup from its plan and summary, and SHALL state that the Windows entry starts sessions. Its pending authentication steps SHALL name `<name>.ps1` and PowerShell's `$env:`, not the managed command. Setup started from a Linux shell SHALL keep that guidance.

#### Scenario: Setup from the Windows entry
- **WHEN** the user runs `<name>.ps1 --hull-setup`, or `--hull-install` runs setup from the installed copy
- **THEN** the setup output contains no `export PATH=` line, no shell startup file and no distribution path of the managed command, and the entry then prints how to start sessions

#### Scenario: Login postponed from the Windows entry
- **WHEN** setup started by the Windows entry selects a method with login arguments and the user declines the login
- **THEN** the next authentication action is `<name>.ps1` followed by the login arguments, with no distribution path

#### Scenario: API key method from the Windows entry
- **WHEN** setup started by the Windows entry selects a method with a credential variable `<KEY>`
- **THEN** it says to set `$env:<KEY>` in PowerShell before running `<name>.ps1`

#### Scenario: Setup from a Linux shell
- **WHEN** setup runs from a Linux shell whose `PATH` lacks the managed command directory
- **THEN** it prints the `export PATH=` guidance and the managed-command lines as before

### Requirement: Self-contained image build contexts
Every image build context shipped by a release SHALL admit through its `.containerignore` allowlist every source file copied by its `Containerfile`, and every Python module copied into the proxy or runtime image SHALL have its local module imports present in that image. Setup SHALL include `network/.containerignore` in the proxy image reuse inputs so build-context filter changes trigger a rebuild.

#### Scenario: Proxy image build context admits all mirror modules
- **WHEN** setup builds the egress proxy image from `network/Containerfile`
- **THEN** `network/.containerignore` admits `Containerfile`, `.containerignore`, and every module named in `COPY` (including `mirror.py`, `mirror_policy.py`, `mirror_cache.py`, and `mirror_metadata.py`)
- **AND** every local module imported by those proxy files is copied into `/opt/hull-egress/`

#### Scenario: Runtime image includes modules imported by copied egress code
- **WHEN** the runtime image is built from `Containerfile`
- **THEN** `.containerignore` admits every file copied by `Containerfile`
- **AND** `Containerfile` copies `network/revisions.py` alongside `network/relay.py` and `network/mux.py` so `/opt/hull-egress/mux.py` resolves its local imports inside the built image

#### Scenario: Proxy image reuse invalidates when the build-context allowlist changes
- **WHEN** `network/.containerignore` differs between the previous release and the candidate release during setup
- **THEN** setup does not reuse the previous proxy image identity and builds a fresh proxy image

### Requirement: Portable host wrapper preferences for machine recovery
When a host sandbox data directory is active, setup SHALL save versioned non-secret portable preferences (`schema_version: 1`: `wrapper`, `network`, `auth`, `state_mode`, `yolo`, `worktree`, budgets, `run_timeout`, `trust_ca`) atomically to `<host_root>/<wrapper>/preferences.json` upon activation. On a fresh machine with no guest `setup.json`, setup SHALL validate and load `preferences.json` to seed defaults without auto-migrating guest credentials.

#### Scenario: Portable preferences saved on activation
- **WHEN** setup activates a release with a host sandbox data directory active
- **THEN** setup writes `<host_root>/<wrapper>/preferences.json` atomically with `schema_version: 1`, matching `wrapper`, and only non-secret portable settings (omitting guest-local paths, image IDs, and credentials)

#### Scenario: Fresh Podman Machine seeds defaults from host preferences
- **WHEN** the Podman Machine was recreated so no guest `setup.json` exists, `<host_root>/<wrapper>/preferences.json` exists, and the operator runs `--hull-setup` or `--hull-advanced-setup`
- **THEN** setup validates `preferences.json`, seeds the questionnaire defaults (including `state_mode` mapping to `<host_root>/<wrapper>/config` or `<host_root>/<wrapper>/state`, `worktree`, `auth`, and saved budgets/lifetime in advanced setup), and neither copies nor imports guest-local credentials

#### Scenario: Malformed or untrusted host preferences refused
- **WHEN** `<host_root>/<wrapper>/preferences.json` is a symlink, has an unsupported schema version, contains unknown fields, mismatches the wrapper name, or fails privacy validation
- **THEN** setup fails naming `preferences.json` before mutating installation state or preparing images

### Requirement: Post-setup saved toolchain restore prompt
After setup activates a release and finishes re-verification while a host sandbox data directory is active, if `<host_root>/shared/toolchains/` holds saved recipes not installed in the guest library, setup SHALL list them and offer interactively to restore them. Declining or encountering a restore failure SHALL NOT fail or roll back the activated release.

#### Scenario: Operator accepts post-setup toolchain restore
- **WHEN** setup activates a release on a fresh machine while `<host_root>/shared/toolchains/` contains saved recipes absent from the guest library and the operator answers yes
- **THEN** setup invokes `--hull-toolchain restore` using the activated release so missing toolchains are installed in dependency order and verified against the new runtime image

#### Scenario: Operator declines post-setup toolchain restore
- **WHEN** saved host toolchain recipes are missing from the guest library and the operator declines the post-setup restore prompt
- **THEN** setup completes normally, keeps the activated release ready, and prints the `<command> --hull-toolchain restore` command for later use

#### Scenario: Restore failure does not roll back the activated sandbox
- **WHEN** the operator accepts the post-setup restore prompt and one or more saved recipes fail to restore (for example due to a missing local archive or offline failure)
- **THEN** setup reports the restore failure and retry command, keeps the activated release ready, and does not roll back the sandbox installation

#### Scenario: No prompt when all saved toolchains are already installed
- **WHEN** no host recipe directory exists or every saved recipe under `<host_root>/shared/toolchains/` is already present in the guest library
- **THEN** setup displays no toolchain restore prompt
