## ADDED Requirements

### Requirement: Host-persisted toolchain recipes and restore
When a host sandbox data directory is active, `--container-toolchain add` SHALL atomically save a normalized schema-2 recipe JSON to `<host_root>/shared/toolchains/<name>.json` after publication, and `remove` SHALL delete it. `--container-toolchain restore [<name>]` SHALL install missing saved recipes in topological dependency order through the verified `add` pipeline without modifying already-installed toolchains.

#### Scenario: Recipe snapshot saved on add and removed on remove
- **WHEN** the operator runs `--container-toolchain add` through the macOS or Windows entry and installation succeeds
- **THEN** a normalized regular non-symlink recipe file is written atomically to `<host_root>/shared/toolchains/<name>.json`
- **AND** a later `--container-toolchain remove <name>` deletes `<host_root>/shared/toolchains/<name>.json`

#### Scenario: Failed add leaves host recipe store unchanged
- **WHEN** `--container-toolchain add` fails validation, checksum verification, or the runtime image check
- **THEN** no recipe file is written or overwritten under `<host_root>/shared/toolchains/`

#### Scenario: Restore all saved recipes in dependency order
- **WHEN** the Podman Machine is recreated so the guest library is empty, `<host_root>/shared/toolchains/` contains recipes where toolchain `b` requires `a`, and the operator runs `--container-toolchain restore`
- **THEN** `restore` installs `a` before `b` through the verified `add` pipeline, reports each result, and skips any toolchain already installed in the guest library

#### Scenario: Restore a single named recipe with its required dependency
- **WHEN** the operator runs `--container-toolchain restore b` where `b` requires `a`, neither is installed, and both recipes exist in `<host_root>/shared/toolchains/`
- **THEN** `restore` installs `a` first and then `b` without installing unrelated saved recipes

#### Scenario: Missing local archive during restore
- **WHEN** a saved recipe references a local archive file that no longer exists on disk and the operator runs `--container-toolchain restore`
- **THEN** `restore` reports the missing local archive for that toolchain, continues restoring unrelated independent saved recipes, leaves failed recipes uncorrupted, and exits non-zero

#### Scenario: Untrusted or malformed saved recipe rejected
- **WHEN** a file under `<host_root>/shared/toolchains/` is a symlink, has a filename mismatching its `name`, or fails recipe schema validation
- **THEN** `restore` fails naming the offending recipe before fetching or executing any sources

## MODIFIED Requirements

### Requirement: Toolchain command on the host
`--container-toolchain` SHALL be used alone with `add <recipe.json>`, `list`, `remove <name>`, `verify [<name>]` or `restore [<name>]` on the host without starting an agent session. `add` SHALL treat its argument as a recipe file path, pull missing digest-pinned images, download archive URLs without maintenance consent, copy local images from the host engine, print each fetched or copied source, and never build an image. Changes SHALL be locked and atomic.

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

### Requirement: Windows library location is documented
Documentation SHALL state that on Windows and macOS extracted toolchain binaries and the toolchain OCI image store live inside the Podman machine's native Linux storage (shared by all wrappers in that machine), while validated recipe JSON snapshots persist on the host under `${HOME}/.config/sandboxes/shared/toolchains/` (`%USERPROFILE%\.config\sandboxes\shared\toolchains\` on Windows) so toolchains can be restored after machine recreation via `--container-toolchain restore` or the post-setup prompt.

#### Scenario: Operator reads the Windows documentation
- **WHEN** an operator reads `docs/windows.md` or `docs/toolchains.md` (linked from `README.md`)
- **THEN** it states that extracted toolchains and their OCI image store live on native Linux storage inside the machine, while recipe snapshots persist under `%USERPROFILE%\.config\sandboxes\shared\toolchains\` and can be restored after machine recreation with `--container-toolchain restore` or the post-setup prompt
