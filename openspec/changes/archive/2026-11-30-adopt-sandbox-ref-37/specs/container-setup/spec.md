# container-setup Delta

## ADDED Requirements

### Requirement: Mirror upstream visibility acknowledgement
Setup SHALL disclose that approved mirror upstreams can observe allowed request paths and timing. Selecting mirror mode SHALL require explicit acknowledgement before resource preparation.

#### Scenario: Operator acknowledges the mirror notice
- **WHEN** the operator selects mirror mode and acknowledges the notice
- **THEN** setup continues preparing the mirror workflow

#### Scenario: Operator declines the mirror notice
- **WHEN** the operator selects mirror mode and declines the acknowledgement
- **THEN** setup offers the network choices again before mutating any installation, image or state resources

### Requirement: Self-contained image build contexts
Every image build context shipped by a release SHALL admit through its `.containerignore` allowlist every source file copied by its `Containerfile`, and every Python module copied into the proxy or runtime image SHALL have its local module imports present in that image. Setup SHALL include `network/.containerignore` in the proxy image reuse inputs so build-context filter changes trigger a rebuild.

#### Scenario: Proxy image build context admits all mirror modules
- **WHEN** setup builds the egress proxy image from `network/Containerfile`
- **THEN** `network/.containerignore` admits `Containerfile`, `.containerignore`, and every module named in `COPY` (including `mirror.py`, `mirror_policy.py`, `mirror_cache.py`, and `mirror_metadata.py`)
- **AND** every local module imported by those proxy files is copied into `/opt/sandbox-egress/`

#### Scenario: Runtime image includes modules imported by copied egress code
- **WHEN** the runtime image is built from `Containerfile`
- **THEN** `.containerignore` admits every file copied by `Containerfile`
- **AND** `Containerfile` copies `network/revisions.py` alongside `network/relay.py` and `network/mux.py` so `/opt/sandbox-egress/mux.py` resolves its local imports inside the built image

#### Scenario: Proxy image reuse invalidates when the build-context allowlist changes
- **WHEN** `network/.containerignore` differs between the previous release and the candidate release during setup
- **THEN** setup does not reuse the previous proxy image identity and builds a fresh proxy image

## MODIFIED Requirements

### Requirement: Workflow questionnaire with explicit defaults
Setup SHALL explain and collect network mode, provider authentication method when relevant, state sharing, installation paths, host CA trust, permission bypass and workspace scope. First-run defaults SHALL select provider networking, the first authentication method of the profile (`account` for Antigravity), shared state and disabled optional authority. Existing saved choices SHALL be offered for review on rerun. When no same-host launch service is available, the network choice SHALL follow the rule for setup without a launch service instead.

#### Scenario: First setup choices
- **WHEN** the user reviews first-run defaults on a host where a same-host launch service is reachable or can be started
- **THEN** network options distinguish offline, mirror, provider-restricted and unrestricted use, and provider questions list the `account` and `gemini` methods with their hosts
- **AND** accepting the first-run network/authentication defaults selects provider/`account`
- **AND** shared host credentials, isolated fresh state, worktree-parent exposure and permission bypass are explained before selection

#### Scenario: Provider selected
- **WHEN** the user chooses provider mode and the `gemini` method without `GEMINI_API_KEY` set, and a same-host launch service is reachable or can be started
- **THEN** setup selects the protected `gemini-api` profile and reports authentication as pending
- **AND** the `account` method selects the separate `google-account` profile

#### Scenario: State defaults follow the reference
- **WHEN** the user reviews the state question on a first run
- **THEN** setup proposes shared state with the host `~/.gemini` as the configuration directory, and isolated state with `~/.local/share/antigravity-container/home` as its directory
- **AND** the saved shared choice launches with an empty `ANTIGRAVITY_CONTAINER_STATE_DIR` and the selected `ANTIGRAVITY_CONTAINER_CONFIG_DIR`

#### Scenario: Previously saved network mode
- **WHEN** setup is rerun with a saved configuration, including explicit offline or mirror mode, and a same-host launch service is reachable or can be started
- **THEN** the saved network mode remains the proposed choice instead of the first-run provider default

#### Scenario: Operator selects mirror networking
- **WHEN** a same-host launch service is available or startable and the operator chooses mirror mode
- **THEN** setup offers the upstream request-visibility acknowledgement and proceeds without a provider policy or authentication question

### Requirement: Mode-specific image and guard preparation

Setup SHALL inspect or prepare the runtime image and the additional components required by the selected mode. The runtime image SHALL be built through the wrapper's build-only operation. Every mode SHALL also receive the session engine image, built from its digest-pinned base, and the engine seccomp profile derived from the engine host's default profile. Restricted modes SHALL receive a validated static guard and digest manifest. Provider mode, Antigravity's default, SHALL also receive a valid selected policy, a private runtime directory and an immutable proxy image identity. Existing suitable artifacts SHALL be reused unless refresh is approved.

#### Scenario: Fresh provider setup

- **WHEN** provider setup is approved with no prepared artifacts
- **THEN** setup prepares the pinned build inputs and the toolchain, runtime, engine and proxy images, compiles the guard and validates its manifest and policy
- **AND** launch preferences refer to an inspected immutable proxy image rather than an unresolved local tag

#### Scenario: Offline or unrestricted setup

- **WHEN** setup prepares offline mode
- **THEN** it prepares the runtime, the guard and the engine image without requiring a provider proxy image or authentication
- **AND** unrestricted setup prepares the runtime and engine with no restricted guard or provider proxy components

#### Scenario: Runtime image built by the wrapper

- **WHEN** setup needs the runtime image
- **THEN** it runs the wrapper's `--container-build` without agy arguments, so the image carries the current `build-inputs-hash` label

#### Scenario: Preparation fails

- **WHEN** an image build, image inspection, guard compilation or validation fails
- **THEN** setup reports the failed stage and leaves the last working installation selected
- **AND** it does not substitute a different policy, toolchain or network mode

#### Scenario: Engine image and profile recorded

- **WHEN** setup prepares any mode
- **THEN** the installation records the engine image identity and the engine seccomp profile, and a later setup reuses them unless their inputs or the engine host's default profile changed

#### Scenario: Fresh mirror setup
- **WHEN** mirror setup is approved with no prepared artifacts
- **THEN** setup prepares the runtime and engine images, the guard, a private egress runtime and an immutable proxy image with the protected mirror catalog and trust inputs
- **AND** it qualifies the candidate through the selected runtime path

### Requirement: Persistent non-secret managed launch preferences

Setup SHALL save schema 3 non-secret preferences with the engine image identity and a managed launcher usable from any workspace without exports. Preferences and launcher code SHALL stay outside application-writable mounts and be validated before use. The launcher SHALL preserve arguments, stdin, terminal handling and the current directory. Direct invocation SHALL accept explicit runtime modes. An unset or empty effective mode SHALL select Antigravity's provider default, which needs the provider settings or gets setup guidance. The saved workspace scope SHALL apply only to session launches: host management commands such as `--container-toolchain` and `--container-mirror` SHALL reach the wrapper with their arguments unchanged.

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

- **WHEN** an operator explicitly sets `ANTIGRAVITY_CONTAINER_NETWORK` to an empty value for a managed launch whose saved mode is offline, mirror or unrestricted
- **THEN** the empty value overrides the saved mode and the wrapper applies its provider default, with setup guidance when the provider settings are missing
- **AND** it does not silently restore the saved mode

#### Scenario: Explicit direct operator workflow

- **WHEN** an operator invokes the wrapper directly with a valid nonempty network mode and its required configuration
- **THEN** it proceeds through existing runtime checks without requiring managed preferences
- **AND** mode selection alone does not authorize maintenance or restricted qualification

#### Scenario: Toolchain command with the saved worktree scope

- **WHEN** setup saved the worktree scope and the operator runs the managed launcher with `--container-toolchain list`, on Linux or through the Windows entry
- **THEN** the toolchain command lists the library and no session starts
- **AND** a session started by the same launcher still mounts the parent of the current directory

#### Scenario: Mirror command with the saved worktree scope
- **WHEN** setup saved the worktree scope and the operator invokes `--container-mirror add` through the managed launcher
- **THEN** the management command runs on the host and validates the import against the effective widened workspace and state mounts

### Requirement: Credential-preserving authentication assistance
Setup SHALL NOT copy credentials, collect or persist API keys or tokens in setup preferences, or call a model. Authentication SHALL use the chosen installed sandbox and preserve its selected network and CA policies. For the `account` method, whose profile declares empty `login_args`, setup SHALL offer an interactive sign-in through the installed wrapper without arguments. For API-key methods it SHALL report authentication as pending with the variable to supply.

#### Scenario: Interactive account sign-in accepted
- **WHEN** the operator selects `account` and accepts the sign-in offer
- **THEN** setup starts the installed wrapper with no `agy` arguments on the terminal, in a scratch workspace, with the saved mode and policies
- **AND** the operator completes Google's URL and code flow in `agy`, exits, and setup reports authentication as verified only when the session exits successfully

#### Scenario: Interactive account sign-in declined
- **WHEN** the operator declines the offer or the session fails, in setup started from a Linux shell
- **THEN** setup keeps the sandbox ready, reports authentication as pending and names the managed command to start for sign-in

#### Scenario: API key unavailable
- **WHEN** the `gemini` method is selected but `GEMINI_API_KEY` is not set
- **THEN** sandbox preparation can complete with authentication explicitly pending and instructions for supplying the key through the existing runtime mechanism
- **AND** no paid model request is made automatically
- **AND** no port is published and no host-network exception is added for a browser callback

#### Scenario: Interactive sign-in postponed from the Windows entry
- **WHEN** setup started by the Windows entry selects `account` and the operator declines the sign-in offer, or the sign-in session fails
- **THEN** the next authentication action names `antigravity-container.ps1` with no arguments and no distribution path, and says to sign in inside the interactive session

#### Scenario: Mirror mode skips authentication assistance
- **WHEN** setup prepares a mirror workflow
- **THEN** setup offers no login or API-key prompt and reports authentication as not applicable

### Requirement: Setup without a launch service offers only unrestricted networking

Before asking for the network mode, setup SHALL check, read-only, whether a same-host Unix launch service answers at `CONTAINER_HOST`, the saved endpoint or the default endpoint, and whether a usable systemd user manager could start one. When neither holds, setup SHALL offer only unrestricted networking, explain why and require explicit confirmation.

#### Scenario: Host without systemd user manager or service

- **WHEN** setup runs where no launch service answers and `systemctl --user` is missing or fails, as in a Podman machine distribution on WSL
- **THEN** setup states that offline, mirror and provider networking need a same-host service and that none is available or startable
- **AND** it asks for explicit confirmation of unrestricted networking and saves the local engine as the launch endpoint

#### Scenario: Local endpoint leaves CONTAINER_HOST unset

- **WHEN** the saved launch endpoint is the local engine
- **THEN** the smoke check and managed launches run Podman without `CONTAINER_HOST`, and the launcher treats an empty `CONTAINER_HOST` or `CONTAINER_CONNECTION` as unset, because Podman treats a set variable as a remote context even when it is empty

#### Scenario: Confirmation declined

- **WHEN** the user declines unrestricted networking in that situation
- **THEN** setup ends with status 1 without changes and explains how to make a service available: start a same-host Podman service, or set `CONTAINER_HOST` to its Unix endpoint, then rerun setup

#### Scenario: Saved restricted mode without a service

- **WHEN** setup is rerun with saved offline or mirror networking and no service is reachable or startable any longer
- **THEN** setup does not propose the saved restricted mode, states that the saved mode cannot be kept, and changes to unrestricted only after explicit confirmation

#### Scenario: Service reachable or startable

- **WHEN** a launch service answers at one of the checked endpoints, or a usable systemd user manager exists
- **THEN** setup offers every mode the profile allows, as before

#### Scenario: Explanation names no runtime directory

- **WHEN** setup explains how to make a service available
- **THEN** the explanation refers to the setup guide and names no socket path derived from `XDG_RUNTIME_DIR`
