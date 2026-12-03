## ADDED Requirements

### Requirement: Basic setup questions and defaults
Basic setup SHALL ask for the agent memory, CPU and process limits with respective defaults `4g`, `2` and `512`, then ask whether to trust a host CA bundle with default `no`. When trust is enabled, it SHALL ask for a bundle file with default `/etc/ssl/certs/ca-certificates.crt`. These defaults apply on first setup and reruns.

#### Scenario: Effective default answers
- **WHEN** the user accepts the basic questionnaire defaults
- **THEN** setup records the three specified resource limits and leaves host CA trust disabled
- **AND** it does not ask for a bundle path

#### Scenario: CA opt-in inside a Podman Machine
- **WHEN** the user enables host CA trust on Windows or macOS
- **THEN** the prompt gives the specified default and identifies the path as one readable inside the Linux machine
- **AND** setup requires a readable regular file before preparing images under the selected trust settings

#### Scenario: Basic setup skips advanced questions
- **WHEN** the user runs basic setup with a usable service
- **THEN** the only questions are the basic questionnaire and any outstanding acknowledgement for the selected network mode
- **AND** setup asks no installation, state, permission-bypass, worktree, lifetime, command, endpoint, refresh, apply or sign-in question

## MODIFIED Requirements

### Requirement: Dedicated interactive setup invocation
`--container-setup` SHALL run basic setup and `--container-advanced-setup` SHALL run advanced setup before ordinary runtime preflight. Each command SHALL require an interactive terminal and SHALL be used alone. Setup SHALL never implicitly start an ordinary `agy` session. Wrapper help SHALL take precedence, describe both commands and remain side effect free.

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
Basic setup SHALL select `provider` with a saved `gemini` method, or with `account`, the first method of the profile. For choices omitted from the basic questionnaire it SHALL resolve the defaults advanced setup would offer, including compatible saved settings, subject to the basic overrides for networking, resources, CA trust and YOLO. Advanced setup SHALL explain and collect network, authentication, state, paths, CA trust, permission bypass and workspace scope, offering saved choices on rerun.

#### Scenario: First basic setup
- **WHEN** Antigravity is installed for the first time through basic setup
- **THEN** setup selects `provider` with the `account` method and the `google-account` profile
- **AND** it uses shared state with the host `~/.gemini`, the current workspace and the default installation, command and runtime paths

#### Scenario: Basic rerun over advanced preferences
- **WHEN** basic setup reruns over an installation whose saved mode is offline, mirror or unrestricted
- **THEN** basic setup selects `provider`
- **AND** it keeps the applicable saved choices for the omitted settings, including a saved `gemini` method, state, worktree scope and session lifetime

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
- **THEN** setup proposes shared state with the host `~/.gemini` as the configuration directory, and isolated state with `~/.local/share/antigravity-container/home` as its directory
- **AND** the saved shared choice launches with an empty `ANTIGRAVITY_CONTAINER_STATE_DIR` and the selected `ANTIGRAVITY_CONTAINER_CONFIG_DIR`

#### Scenario: Previously saved network mode
- **WHEN** advanced setup is rerun with a saved configuration, including explicit offline or mirror mode, and a same-host launch service is reachable or can be started
- **THEN** the saved network mode remains the proposed choice instead of the first-run provider default

#### Scenario: Operator selects mirror networking
- **WHEN** a same-host launch service is available or startable and the operator chooses mirror mode in advanced setup
- **THEN** setup asks for the upstream request-visibility acknowledgement unless it is recorded, and proceeds without a provider policy or authentication question

### Requirement: Optional authority requires deliberate selection
Advanced setup SHALL explain and require explicit selection of unrestricted networking, permission bypass, worktree-parent exposure and host CA trust. Basic setup SHALL enable Antigravity permission bypass (`ANTIGRAVITY_YOLO`) and SHALL require opt-in for host CA trust. Neither workflow SHALL offer host Podman delegation. Using the host launch service SHALL NOT implicitly grant its socket to the application.

#### Scenario: Restricted networking and delegation conflict
- **WHEN** a rerun finds saved preferences that enable delegation, with any network mode
- **THEN** setup explains that delegation was removed and that image toolchains replace it, and saves the preferences without it
- **AND** it never silently broadens networking

#### Scenario: Launch service without delegation
- **WHEN** setup enables or uses the API service for restricted launch
- **THEN** no saved setting grants its socket, or any other Podman socket, to the application

#### Scenario: Supported permission bypass
- **WHEN** basic setup runs for Antigravity
- **THEN** its plan and saved preferences enable `ANTIGRAVITY_YOLO`, so managed `agy` launches add `--dangerously-skip-permissions`
- **AND** advanced setup asks for permission bypass with the saved choice, or disabled on a first run, as its default

### Requirement: User-scoped Podman service preparation
Basic setup SHALL use a verified same-host Unix endpoint and SHALL stop with guidance when it cannot resolve one, without enabling or starting a service. Advanced setup SHALL reuse a verified endpoint or offer to enable and start `podman.socket` through a working systemd user session, with explicit confirmation. Both workflows SHALL verify the selected rootless endpoint before image operations or container creation.

#### Scenario: User socket activation accepted
- **WHEN** advanced setup requires a service, the systemd user manager is usable and the user confirms enablement
- **THEN** setup enables and starts the user socket and verifies the exact selected Unix endpoint
- **AND** it reports the persistent user-service change

#### Scenario: Existing explicit service
- **WHEN** setup selects a verified same-host Unix endpoint
- **THEN** it uses that endpoint without replacing it or enabling an unrelated socket
- **AND** unsupported remote or named contexts remain rejected

#### Scenario: No working systemd user session
- **WHEN** advanced setup needs a service and user socket activation is unavailable or declined
- **THEN** setup prints the applicable foreground-service and runtime-directory instructions and reports incomplete setup until an endpoint is verified
- **AND** it does not start an unmanaged background daemon or change the host init system

### Requirement: Reviewed setup mutations and maintenance
Both workflows SHALL show the effective settings, paths, service changes and image acquisition or builds before applying them, explaining that host pulls and build steps are outside runtime network filtering. Basic setup SHALL apply its displayed plan and refresh prepared images and the guard where applicable. Advanced setup SHALL keep separate refresh and explicit apply questions. Maintenance authorization SHALL be limited to setup operations and never persisted as a launch default.

#### Scenario: Basic refresh with valid artifacts
- **WHEN** basic setup finds valid artifacts from an earlier release
- **THEN** its plan announces the refresh and setup follows the existing refresh path for prepared images and guard compilation where applicable
- **AND** it proceeds without refresh or apply questions

#### Scenario: Review declined
- **WHEN** the user declines the advanced apply question before preparation
- **THEN** no installation is activated and no image pull or build occurs
- **AND** any previously approved service change is reported separately

#### Scenario: Approved build
- **WHEN** either workflow applies preparation requiring image builds
- **THEN** only the setup maintenance operations receive exact maintenance authorization
- **AND** ordinary subsequent launches still require separate authorization for missing-image builds or refreshes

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
- **THEN** the next authentication action names `antigravity-container.ps1` with no arguments and no distribution path, and says to sign in inside the interactive session

#### Scenario: Mirror mode skips authentication assistance
- **WHEN** setup prepares a mirror workflow
- **THEN** setup offers no login or API-key prompt and reports authentication as not applicable

### Requirement: Provider residual exfiltration acknowledgement
When provider mode is selected and the protected installation records no provider acknowledgement, setup SHALL show a residual-exfiltration notice before authentication questions. The notice SHALL state that the allowed hosts of the selected profile can receive workspace data sent with attacker-supplied credentials. Setup SHALL require an explicit yes, record the acceptance and reuse it in both setup commands. Declining SHALL NOT select another mode on the operator's behalf.

#### Scenario: Operator acknowledges the notice
- **WHEN** either workflow selects provider mode without a recorded provider acknowledgement and the operator acknowledges the notice
- **THEN** setup records the acceptance as protected setup state, distinct from launch authority, and continues
- **AND** the setup plan and saved launch preferences are otherwise unchanged

#### Scenario: Recorded acknowledgement
- **WHEN** either workflow selects provider mode and either command recorded a provider acknowledgement in the same installation
- **THEN** setup shows neither the notice nor the question
- **AND** the acknowledgement stays recorded after a failed refresh, a cancelled run or a release rollback

#### Scenario: Operator declines the notice
- **WHEN** the operator declines the provider acknowledgement
- **THEN** advanced setup asks for the network mode again with no mode silently substituted, and basic setup stops before installation preparation
- **AND** setup records no acceptance and no installation, image or state mutation has occurred

#### Scenario: Rerun or non-provider mode
- **WHEN** setup reruns with a saved provider selection and no recorded provider acknowledgement, or offline or unrestricted mode is selected
- **THEN** the saved preference does not imply acceptance, so a provider selection asks for the acknowledgement
- **AND** offline and unrestricted selections do not show the provider notice

#### Scenario: Mirror acceptance does not cover provider
- **WHEN** the installation records only the mirror acknowledgement and setup selects provider mode
- **THEN** setup shows the provider notice and requires an explicit yes

### Requirement: Mirror upstream visibility acknowledgement
Setup SHALL disclose that approved mirror upstreams can observe allowed request paths and timing. Selecting mirror mode without a recorded mirror acknowledgement SHALL require an explicit acknowledgement before resource preparation. Setup SHALL record the mirror acceptance independently of provider and reuse it in both setup commands.

#### Scenario: Operator acknowledges the mirror notice
- **WHEN** the operator selects mirror mode without a recorded mirror acknowledgement and acknowledges the notice
- **THEN** setup records the mirror acceptance independently of provider and continues preparing the mirror workflow

#### Scenario: Operator declines the mirror notice
- **WHEN** the operator selects mirror mode and declines the acknowledgement
- **THEN** setup offers the network choices again before mutating any installation, image or state resources
- **AND** it records no mirror acceptance

#### Scenario: Recorded mirror acknowledgement
- **WHEN** a later run of either setup command selects mirror mode in the same installation
- **THEN** setup shows neither the mirror notice nor its question
- **AND** a recorded provider acknowledgement alone does not cover mirror

### Requirement: Setup collects agent resource budgets and session lifetime
Both workflows SHALL validate the budget answers using the launcher's rules and reprompt after an invalid answer. Advanced setup SHALL also ask for session lifetime and offer any saved budget and lifetime values. Basic setup SHALL use the normal lifetime default for the installation without asking. The plan SHALL show all four effective settings.

#### Scenario: First setup accepts defaults
- **WHEN** a fresh installation uses the defaults in either workflow
- **THEN** it records memory `4g`, CPU `2`, processes `512` and lifetime `0`
- **AND** it lists them in the plan

#### Scenario: Invalid answer is asked again
- **WHEN** a budget answer is invalid, such as a unitless memory value
- **THEN** setup explains the accepted format and repeats that question without saving the invalid value

#### Scenario: Rerun proposes saved values
- **WHEN** an installation has saved memory `8g` and lifetime `3600`
- **THEN** advanced setup offers both saved values
- **AND** basic setup offers memory `4g` and carries forward lifetime `3600` without a question

### Requirement: Setup without a launch service offers only unrestricted networking
Setup SHALL check, read-only, whether a same-host Unix launch service answers at `CONTAINER_HOST`, the saved endpoint or the default endpoint. When none answers, basic setup SHALL stop with guidance to make one available. Advanced setup SHALL also check whether a usable systemd user manager could start one; when neither holds, it SHALL offer only unrestricted networking, explain why and require explicit confirmation.

#### Scenario: Host without systemd user manager or service
- **WHEN** setup runs where no launch service answers and `systemctl --user` is missing or fails, as in a Podman machine distribution on WSL
- **THEN** basic setup stops with status 1 and names `--container-advanced-setup`, without enabling a service, applying an installation or falling back to unrestricted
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

### Requirement: Setup labels wrapper-owned directories on SELinux hosts
When the verified engine reports SELinux enabled, guided setup SHALL list in its plan the wrapper's state directories and toolchain library that lack a container-accessible label. When applying the basic plan or after explicit advanced apply consent, it SHALL give them the shared container label and report each change as a persistent preparation effect. Setup SHALL also label its own disposable smoke workspace, and SHALL never label operator workspaces.

#### Scenario: Fresh setup on an SELinux host
- **WHEN** the engine reports SELinux enabled and the state directories and toolchain library are in a home where confined containers cannot write or map files
- **THEN** the setup plan lists those directories for container labeling
- **AND** during apply setup labels them before the smoke check, the smoke session can write its configuration directory, and the preparation effects list each labeled directory

#### Scenario: Directories already usable by containers
- **WHEN** a state directory or the toolchain library already has the shared container label or lies on a filesystem mounted with a fixed context
- **THEN** setup neither lists nor relabels it

#### Scenario: Engine without SELinux
- **WHEN** the engine reports SELinux disabled
- **THEN** the plan lists no labeling and setup changes no label

#### Scenario: Operator workspaces
- **WHEN** setup prepares an installation
- **THEN** no operator workspace or project directory is listed or labeled
