# Spec Delta

## ADDED Requirements

### Requirement: Toolchain commands respect SELinux labels
On engines with SELinux enabled, `--container-toolchain add` SHALL give a newly created library directory the shared container label (`container_file_t:s0`) while empty and remove it if labeling fails. When an existing library lacks a container-accessible label, `add` and `verify` SHALL stop before any fetch or container operation without relabeling it, giving setup and `chcon` guidance. `list`, `remove` and `verify` SHALL NOT create a missing library directory.

#### Scenario: New library created by add on an SELinux engine
- **WHEN** the engine reports SELinux enabled and `--container-toolchain add` targets a library directory that does not exist yet
- **THEN** `add` creates the private directory, gives the empty directory the shared container label before writing or extracting files, and proceeds with installation and verification
- **AND** if labeling fails, `add` removes the empty directory and exits non-zero with the `chcon` error before any fetch or container call

#### Scenario: Existing unlabeled library refused by add and verify
- **WHEN** the engine reports SELinux enabled and an existing toolchain library has neither the shared container label nor a fixed filesystem context
- **THEN** `add` and `verify` exit non-zero before any image pull, download or container check, name the library path, and direct the operator to rerun setup or run `chcon -R -t container_file_t -l s0`
- **AND** neither command relabels or modifies the existing directory

#### Scenario: Existing labeled or fixed-context library accepted
- **WHEN** the engine reports SELinux enabled and the existing toolchain library already has `container_file_t` at `s0` or lies on a filesystem mounted with a fixed `context=` option
- **THEN** `add` and `verify` apply no label change and proceed as normal

#### Scenario: Read-only and removal commands do not create a missing library
- **WHEN** the toolchain library directory does not exist and the operator runs `--container-toolchain list`, `remove <name>`, or `verify`
- **THEN** none of those commands creates the directory
- **AND** `list` reports no installed toolchains without querying the engine, `remove` fails naming the missing toolchain, and `verify` reports no installed toolchain to verify (or fails naming the missing toolchain)

#### Scenario: Engine without SELinux skips library labeling
- **WHEN** the engine reports SELinux disabled
- **THEN** `add` and `verify` query or change no SELinux labels and behave as before

## MODIFIED Requirements

### Requirement: Toolchain command on the host
`--container-toolchain` SHALL be used alone with `add <recipe.json>`, `list`, `remove <name>` or `verify [<name>]` on the host without starting an agent session. `add` SHALL treat its argument as a recipe file path, pull missing digest-pinned images, download archive URLs without maintenance consent, copy local images from the host engine, print each fetched or copied source, and never build an image. Changes SHALL be locked and atomic.

#### Scenario: Pull without maintenance
- **WHEN** `add` needs to pull a digest-pinned image and `ANTIGRAVITY_CONTAINER_MAINTENANCE` is unset
- **THEN** the command pulls the image, names it in its output, and installs the toolchain

#### Scenario: Fetch failure
- **WHEN** a pull or a download fails
- **THEN** `add` fails naming the image or URL, and the library is unchanged

#### Scenario: Concurrent changes
- **WHEN** two `--container-toolchain` commands change the library at the same time
- **THEN** they run one after the other and the index lists the result of both

#### Scenario: Replace and remove
- **WHEN** `add` installs a name that already exists, or `remove` deletes one
- **THEN** the old directory is replaced or removed only after the new state is complete, and the index is regenerated

#### Scenario: Required toolchains
- **WHEN** a recipe requires a toolchain that is not installed, or `remove` targets a toolchain that another one requires
- **THEN** the command fails naming the missing or dependent toolchain, and the library is unchanged

#### Scenario: Recipe image pulled into the store
- **WHEN** `add` installs a recipe that lists a digest-pinned image
- **THEN** the command pulls it into the library's image store without any maintenance setting, and names it in its output

#### Scenario: List shows installed toolchains only
- **WHEN** the operator runs `--container-toolchain list`
- **THEN** the output shows the library path and only installed toolchains (or states that no toolchains are installed), without querying the engine or listing bundled catalog entries

### Requirement: Untested security modules are documented
Documentation SHALL state that on SELinux hosts setup gives the toolchain library the shared container label, that the tools in the library were not tested with SELinux or AppArmor enforcement, and that tools must be profiled by the operator on such hosts.

#### Scenario: Operator reads the toolchain documentation
- **WHEN** an operator reads `docs/toolchains.md` or `docs/security.md` (linked from `README.md`)
- **THEN** it states that setup labels the library on SELinux hosts and that SELinux and AppArmor enforcement remain untested for the tools the library holds

### Requirement: Archive downloads by the toolchain command
`add` SHALL download an archive source named by URL itself, only over HTTPS with certificate verification, following redirects only to HTTPS URLs. It SHALL trust the host CA bundle saved by setup when host CA trust is enabled, and the system trust otherwise. It SHALL verify the SHA-256 before extracting anything and SHALL keep no downloaded file after the command ends.

#### Scenario: Catalog recipe with archive URLs
- **WHEN** the operator adds a standalone recipe file whose sources are HTTPS archive URLs, without any local archive file or maintenance environment variable
- **THEN** `add` downloads and verifies the archives, installs the toolchain, and leaves no downloaded file behind

#### Scenario: Plain HTTP URL
- **WHEN** a recipe names an `http://` archive URL
- **THEN** `add` fails before any download, and the library is unchanged

#### Scenario: Redirect to plain HTTP
- **WHEN** the HTTPS server redirects the download to an `http://` URL
- **THEN** `add` fails without following it, and the library is unchanged

#### Scenario: Network that re-signs TLS
- **WHEN** setup saved a host CA bundle and the network re-signs TLS with that CA
- **THEN** the download verifies the server certificate against that bundle and succeeds

### Requirement: Operator recipes outside writable mounts
`add` SHALL refuse a recipe file inside a writable mount that a session started from the current directory would have: the workspace, widened to its parent by the saved worktree scope, and the state directories. The refusal SHALL name the recipe and happen before any fetch. Local archive files pinned by SHA-256 in the recipe SHALL NOT be subject to this check.

#### Scenario: Recipe written in the workspace
- **WHEN** the operator runs `--container-toolchain add tools/java.json` from a project directory that contains that file
- **THEN** `add` fails naming the recipe as inside the workspace, fetches nothing, and the library is unchanged

#### Scenario: Recipe kept by the operator
- **WHEN** the recipe is in `~/recipes` and the operator runs `add ~/recipes/java.json` from a project directory
- **THEN** `add` proceeds

#### Scenario: Saved worktree scope
- **WHEN** setup saved the worktree scope and the recipe is in a sibling of the current project
- **THEN** `add` refuses it, because sessions started from the project mount the parent

#### Scenario: Local archive in the workspace
- **WHEN** a recipe kept outside the workspace names a local archive inside it
- **THEN** `add` accepts the archive if its SHA-256 matches the recipe

### Requirement: Windows library location is documented
Documentation SHALL state that on Windows the toolchain library lives inside the Podman machine's distribution, is shared by the wrappers that run in that machine, and is lost when the machine is recreated, after which the operator adds the toolchains again.

#### Scenario: Operator reads the Windows documentation
- **WHEN** an operator reads `docs/windows.md` (linked from `README.md`)
- **THEN** it states where the library lives and that recreating the machine removes it

## REMOVED Requirements

### Requirement: Release catalog of reviewed recipes
**Reason**: Reviewed toolchain recipes have moved to dedicated standalone toolchain kit repositories (`go-toolchain`, `jvm-toolchain`, `python-toolchain`, `rust-toolchain`, `node-toolchain`, `rocky9-systemd-toolchain`, `al2023-systemd-toolchain`, `ubuntu-24.04-systemd-toolchain`, `docgen-toolchain`) with independent versioning and dual-architecture (`x86_64` and `aarch64`) support.
**Migration**: Pass a recipe file path from the relevant standalone toolchain repository or an operator recipes directory outside writable mounts using `--container-toolchain add <recipe.json>`.
