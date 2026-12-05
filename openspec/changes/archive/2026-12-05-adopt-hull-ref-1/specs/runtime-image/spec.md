# Spec Delta

## MODIFIED Requirements

### Requirement: Image managed upgrades
The image SHALL disable automatic `agy` updates during sessions. Updates SHALL happen only by changing the recorded inputs and rebuilding the image explicitly. A rebuild after an input change SHALL download the changed artifacts again and verify their checksums; an explicit rebuild without input changes MAY reuse cached layers.

#### Scenario: Session on a read only root filesystem
- **WHEN** an ordinary session starts
- **THEN** `agy` uses the image binary without attempting to replace it and writes state or caches only to the designated paths

#### Scenario: Refresh requested
- **WHEN** `--hull-build` is requested after the recorded version or checksum changed
- **THEN** the build downloads the recorded artifacts again, verifies their checksums and labels the image with the new build-inputs hash
- **AND** the installed version equals the recorded version rather than the latest published release

### Requirement: Explicit image build inputs
The image build context SHALL deny local inputs by default and allow only root-level `Containerfile`, `container-entrypoint.sh` and `.containerignore`, plus `network/relay.py` and `network/mux.py`, which the image copies to `/opt/hull-egress/`. The image SHALL NOT contain the guard. New local inputs SHALL require deliberate allowlist changes. The image SHALL carry a `build-inputs-hash` label over `Containerfile`, `.containerignore`, `network/relay.py`, `network/mux.py` and `container-entrypoint.sh`, and a launch SHALL refuse an image whose label does not match. Unknown files, credentials, configuration, and other nested files SHALL remain excluded independently of Git tracking or ignore rules.

#### Scenario: Unknown or sensitive files exist
- **WHEN** the build context contains unknown files, `.env`, local authentication/configuration, state, or nested directories
- **THEN** none of those inputs is available to build COPY/ADD operations

#### Scenario: Nested filenames resemble allowed inputs
- **WHEN** nested directories contain files named `Containerfile`, `container-entrypoint.sh`, `relay.py` or `mux.py` outside `network/`
- **THEN** those nested files remain excluded

#### Scenario: Required helper copies
- **WHEN** the image recipe copies its root-level entrypoint and the relay and multiplex modules from the restricted context
- **THEN** the copies succeed and retain the content needed for the existing runtime and restricted sessions

#### Scenario: Context inventory
- **WHEN** a real Podman fixture copies all available context inputs into an inspection directory
- **THEN** the resulting inventory contains exactly the five allowed files and no other local inputs

#### Scenario: Entrypoint change makes the image stale
- **WHEN** `container-entrypoint.sh` changes after the image was built
- **THEN** a launch without `--hull-build` stops naming the rebuild command

### Requirement: Runtime image inputs are pinned
The image recipe SHALL install an exact `@fission-ai/openspec` version recorded in the repository and SHALL reference the base image by registry digest. No floating tag, `latest` specifier or version range SHALL select an image input. Sessions SHALL NOT change the installed `agy` or OpenSpec version.

#### Scenario: Build uses recorded versions
- **WHEN** the image is built with `--hull-build`
- **THEN** `agy --version` and `openspec --version` in the resulting image report exactly the recorded versions
- **AND** the base layer comes from the recorded digest

#### Scenario: Unpinned input is rejected by tests
- **WHEN** the recipe uses a base image without digest, an OpenSpec package without exact version or `@latest`, a release manifest or remote installer instead of a recorded `agy` artifact, or an `agy` artifact without a recorded SHA-512
- **THEN** the credential-free unit suite fails

### Requirement: Version updates follow explicit maintenance
The Antigravity notes in `README.md` SHALL describe the update procedure:
- read the official release manifest for each supported architecture;
- record the new `agy` version, artifact URLs and SHA-512 values, the OpenSpec version or the base digest in the recipe;
- rebuild explicitly with `--hull-build`;
- rerun the credential-free and real-engine checks, including the keyring checks;
- record the tested versions with the date in the validation record.

#### Scenario: Maintainer updates agy
- **WHEN** a maintainer follows the documented procedure to move to a new `agy` release
- **THEN** the procedure requires recorded per-architecture URLs and checksums, an explicit rebuild, a rerun of the checks and a dated validation entry naming the tested versions

### Requirement: Proxy image acquisition requires maintenance and a digest
Provider mode SHALL use the immutable egress proxy image named by `HULL_COBALT_EGRESS_IMAGE`. An absent proxy image SHALL be pulled only with exact `HULL_COBALT_MAINTENANCE=1` and only when the reference is pinned by digest. Otherwise startup SHALL fail with maintenance guidance before agent execution.

#### Scenario: Proxy image absent without authorization
- **WHEN** the proxy image is absent and maintenance is not authorized or the reference has no digest
- **THEN** startup fails without pulling and names the required operator action

### Requirement: Package-source trust bootstrap uses pinned inputs and opt-in host CA
Before Debian `ca-certificates` is installed, the recipe SHALL verify HTTPS package fetches with roots from the digest-pinned base image, plus the operator's selected CA bundle only when host CA trust is enabled. It SHALL add no image, digest or download input. It SHALL remove the bootstrap bundle in the same build step, and the built image SHALL contain Debian `ca-certificates`.

#### Scenario: No bootstrap residue
- **WHEN** a user lists the bootstrap bundle path inside a container started from the runtime image
- **THEN** the file does not exist
- **AND** the Debian `ca-certificates` package is installed

#### Scenario: Host CA trust disabled
- **WHEN** setup or `--hull-build` builds the runtime image with host CA trust disabled
- **THEN** the build receives no host CA bundle and verifies only against the base image's roots

#### Scenario: TLS-intercepting network with host CA trust
- **WHEN** setup or `--hull-build` builds the runtime image with host CA trust enabled and a CA bundle that includes the network's interception CA
- **THEN** the build receives that bundle only as a build secret, the HTTPS package fetches verify against it, and the build completes

#### Scenario: Host CA bundle is not persisted
- **WHEN** a user searches a container started from an image built with host CA trust enabled
- **THEN** neither the bootstrap bundle nor the build secret is present in the image

### Requirement: Separate runtime and session engine images

The runtime image selection SHALL continue to apply to the agy or shell container. Sessions that require a container engine SHALL use a separate prepared engine image. A missing engine image SHALL stop an engine-required launch with setup guidance.

#### Scenario: Runtime image is overridden

- **WHEN** HULL_COBALT_IMAGE selects a custom runtime and a session uses an installed image toolchain
- **THEN** the session uses the requested runtime and starts its engine from the separate prepared engine image

#### Scenario: Required engine image is missing

- **WHEN** the toolchain library contains images and the configured or default engine image is missing
- **THEN** the launch stops with guidance to rerun setup or disable the library, before the application starts
