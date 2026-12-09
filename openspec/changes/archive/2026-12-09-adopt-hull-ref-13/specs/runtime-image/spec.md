## MODIFIED Requirements

### Requirement: Runtime image inputs are pinned
The image recipe SHALL install the exact Antigravity CLI (`agy`) version recorded by `AGY_VERSION` and the policy's tested CLI and reference the pinned `node:22-bookworm-slim` base by digest. It SHALL install no OpenSpec CLI: `OPENSPEC_VERSION`, the `@fission-ai/openspec` install and the `openspec --version` build check SHALL be absent. No floating tag or version range SHALL select an input, and agy self-update SHALL NOT change the installed version in a session.

#### Scenario: Build uses recorded versions
- **WHEN** the image is built with `--hull-build`
- **THEN** `agy --version` in the resulting image reports exactly the recorded version, `openspec` is not on its `PATH`, and the base layer comes from the recorded digest

#### Scenario: Unpinned input is rejected by tests
- **WHEN** the recipe names a package without an exact version, uses `@latest` or a version range, references the base image without a digest, or installs OpenSpec
- **THEN** the credential-free unit suite fails and names the violation

### Requirement: Version updates follow explicit maintenance
The Antigravity notes in `README.md` SHALL describe the update procedure: read each architecture's release manifest, record the new `agy` version, artifact URLs, SHA-512 values and digest, rebuild explicitly with `HULL_COBALT_MAINTENANCE=1` and `--hull-build`, check `agy --version` and that `openspec` is absent, and record tested versions with a date. Sessions SHALL NOT update pinned inputs; OpenSpec updates use the toolchain library's recipe procedure.

#### Scenario: Maintainer updates agy
- **WHEN** a maintainer follows the documented procedure to move to a new `agy` release
- **THEN** the procedure requires recorded per-architecture URLs and checksums, an explicit rebuild, a rerun of the checks and a dated validation entry naming the tested versions
- **AND** the procedure checks that `openspec` is absent from the image and re-measures the Google host inventory before the policy's tested CLI version changes

### Requirement: Image package sources use verified HTTPS
The runtime image recipe SHALL fetch Debian packages only from `https://` sources, with TLS peer verification enabled for every fetch. The build SHALL NOT require outbound port 80 and SHALL NOT fall back to plain HTTP. The built image SHALL keep HTTPS Debian sources.

#### Scenario: Host blocks outbound port 80
- **WHEN** the runtime image is built under maintenance authorization on a host where outbound TCP 80 is blocked and HTTPS to the Debian and container registries and the agy artifact host is reachable
- **THEN** the build completes and the image reports the recorded agy version with no OpenSpec installed

#### Scenario: Built image keeps HTTPS sources
- **WHEN** a user inspects the Debian source configuration inside a container started from the runtime image
- **THEN** every Debian source URI uses `https://`

#### Scenario: Insecure transport is rejected by tests
- **WHEN** the recipe uses a plain-HTTP Debian source or disables apt TLS peer or host verification
- **THEN** the credential-free unit suite fails and names the violation

### Requirement: Package-source trust bootstrap uses pinned inputs and opt-in host CA
Before Debian `ca-certificates` is installed, the recipe SHALL verify HTTPS package fetches with roots from the digest-pinned base image, plus the operator's selected CA bundle only when host CA trust is enabled. It SHALL add no image, digest or download input. It SHALL remove the bootstrap bundle in the same build step, and the built image SHALL contain Debian `ca-certificates`. The optional `build-ca` secret SHALL stay available to the pinned agy release artifact download.

#### Scenario: No bootstrap residue
- **WHEN** a user lists the bootstrap bundle path inside a container started from the runtime image
- **THEN** the file does not exist
- **AND** the Debian `ca-certificates` package is installed

#### Scenario: Host CA trust disabled
- **WHEN** setup or `--hull-build` builds the runtime image with host CA trust disabled
- **THEN** the build receives no host CA bundle and verifies only against the base image's roots

#### Scenario: TLS-intercepting network with host CA trust
- **WHEN** setup or `--hull-build` builds the runtime image with host CA trust enabled and a CA bundle that includes the network's interception CA
- **THEN** the build receives that bundle only as a build secret, the HTTPS package fetches and the pinned agy artifact download verify against it, and the build completes

#### Scenario: Host CA bundle is not persisted
- **WHEN** a user searches a container started from an image built with host CA trust enabled
- **THEN** neither the bootstrap bundle nor the build secret is present in the image
