# Spec Delta

## ADDED Requirements

### Requirement: Confined guard compilation with enforcing SELinux
When restricted setup needs a new guard, the rootless compiler SHALL be able to build under enforcing SELinux. It SHALL receive only temporary copies of the guard source and required headers and a dedicated temporary writable output. Setup SHALL preserve the permissions and SELinux labels of the managed release, workspace and persistent state.

#### Scenario: Fresh restricted setup with enforcing SELinux
- **WHEN** restricted setup needs to build the guard on a rootless engine with enforcing SELinux and a prepared immutable toolchain
- **THEN** the compiler can read the staged inputs and write its result with SELinux confinement active, networking disabled and a read-only container root filesystem
- **AND** setup validates the static guard and its digest through the existing release checks before activation

#### Scenario: Compiler failure or interruption
- **WHEN** compilation fails or is interrupted before preparing a valid guard
- **THEN** setup reports failure, removes the scratch files and cleans up only its own compiler container
- **AND** the previously active release stays selected

### Requirement: Setup labels wrapper-owned directories on SELinux hosts
When the verified engine reports SELinux enabled, guided setup SHALL list in its plan the wrapper's state directories and toolchain library that lack a container-accessible label. After the operator's consent it SHALL give them the shared container label and report each change as a persistent preparation effect. Setup SHALL also label its own disposable smoke workspace, and SHALL never label operator workspaces.

#### Scenario: Fresh setup on an SELinux host
- **WHEN** the engine reports SELinux enabled and the state directories and toolchain library are in a home where confined containers cannot write or map files
- **THEN** the setup plan lists those directories for container labeling
- **AND** after consent setup labels them before the smoke check, the smoke session can write its configuration directory, and the preparation effects list each labeled directory

#### Scenario: Directories already usable by containers
- **WHEN** a state directory or the toolchain library already has the shared container label or lies on a filesystem mounted with a fixed context
- **THEN** setup neither lists nor relabels it

#### Scenario: Engine without SELinux
- **WHEN** the engine reports SELinux disabled
- **THEN** the plan lists no labeling and setup changes no label

#### Scenario: Operator workspaces
- **WHEN** setup prepares an installation
- **THEN** no operator workspace or project directory is listed or labeled

## MODIFIED Requirements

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
- **THEN** it runs the wrapper's `--container-build` without agy arguments, so the image carries the current `build-inputs-hash` label
