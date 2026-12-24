# container-session Specification

## Purpose

Admit Antigravity sessions only with an explicit network mode, and require a current local qualification bound to the host, engine, enforcement inputs and hardening settings before restricted launches.

## Requirements

### Requirement: Case-insensitive YOLO environment values
`HULL_COBALT_YOLO` SHALL add `--dangerously-skip-permissions` before an `agy` session's unchanged user arguments when enabled.

#### Scenario: Enabled YOLO
- **WHEN** `HULL_COBALT_YOLO` is enabled for an `agy` session with user arguments
- **THEN** the wrapper adds `--dangerously-skip-permissions` before the unchanged user arguments, retaining their order and boundaries

#### Scenario: Native permission arguments
- **WHEN** the caller supplies a native permission flag with wrapper-added YOLO disabled
- **THEN** `agy` receives that flag unchanged and persistent settings retain their existing behavior

### Requirement: Official CLI and compatible Linux runtime
The image SHALL distribute the official Google `agy` CLI for Linux amd64 and arm64 on a base compatible with Google requirements. Each architecture SHALL be installed from a recorded immutable release artifact URL. The artifact SHALL be verified against its recorded SHA-512 before installation. The image SHALL record the installed version.

#### Scenario: Build for a supported architecture
- **WHEN** the image is built for amd64 or arm64
- **THEN** the binary comes from that architecture's recorded artifact, matches its recorded SHA-512, matches the architecture, and `agy --version` reports the recorded version as a non-root user

#### Scenario: Checksum mismatch
- **WHEN** the downloaded artifact does not match its recorded SHA-512
- **THEN** the build fails without installing the binary

#### Scenario: Unsupported architecture
- **WHEN** an architecture without a recorded artifact is requested
- **THEN** the build fails with an explicit diagnosis without installing an incompatible binary

### Requirement: Complete documented toolset
The image SHALL include Google installation and runtime dependencies applicable to the CLI, Bash, Git, Python 3, OpenSSL, Bubblewrap, the Podman client, and documented search, editing, archive, and diagnostic tools. It SHALL NOT include OpenSpec, a D-Bus daemon, GNOME keyring or libsecret tools.

#### Scenario: Dependency inventory
- **WHEN** image verification runs under a non-root identity
- **THEN** the declared tools are available, required dynamic libraries are resolvable, `dbus-daemon` and `gnome-keyring-daemon` are absent, and the README distinguishes Google requirements from additional project tools

### Requirement: Image managed upgrades
The image SHALL disable automatic `agy` updates during sessions. Updates SHALL happen only by changing the recorded inputs and rebuilding the image explicitly. A rebuild after an input change SHALL download the changed artifacts again and verify their checksums; an explicit rebuild without input changes MAY reuse cached layers.

#### Scenario: Session on a read only root filesystem
- **WHEN** an ordinary session starts
- **THEN** `agy` uses the image binary without attempting to replace it and writes state or caches only to the designated paths

#### Scenario: Refresh requested
- **WHEN** `--hull-build` is requested after the recorded version or checksum changed
- **THEN** the build downloads the recorded artifacts again, verifies their checksums and labels the image with the new build-inputs hash
- **AND** the installed version equals the recorded version rather than the latest published release

### Requirement: Release artifact download honors the opt-in host CA
The recipe's download of the recorded agy release artifact SHALL verify TLS against the image's CA certificates plus the operator's selected CA bundle only when host CA trust is enabled, supplied as the same optional `build-ca` build secret. The artifact SHALL still be verified against its recorded SHA-512. Neither bundle SHALL remain in the image.

#### Scenario: TLS-intercepting network with host CA trust
- **WHEN** the runtime image is built with host CA trust enabled and a bundle that includes the network's interception CA
- **THEN** the artifact download verifies against that bundle, the SHA-512 check passes and the build completes

#### Scenario: Host CA trust disabled
- **WHEN** the runtime image is built without host CA trust
- **THEN** the download verifies only against the image's CA certificates

#### Scenario: Tampered artifact
- **WHEN** the downloaded artifact does not match the recorded SHA-512
- **THEN** the build fails, whatever CA bundle was used

### Requirement: Runtime image entrypoint and home
The runtime image SHALL use `/usr/local/bin/hull-cobalt-entrypoint` as its entrypoint with `HOME=/hull-home` and `HULL_COBALT_CONFIG_DIR=/hull-home/.gemini`, and `/workspace` as the working directory. Its home SHALL be created in a layer and contain no baked-in credentials.

#### Scenario: Image entrypoint and home
- **WHEN** a container starts from the runtime image
- **THEN** its entrypoint is `/usr/local/bin/hull-cobalt-entrypoint`, `HOME` is `/hull-home`, and `HULL_COBALT_CONFIG_DIR` is `/hull-home/.gemini`
