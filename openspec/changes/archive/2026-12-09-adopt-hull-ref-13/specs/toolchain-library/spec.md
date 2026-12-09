## MODIFIED Requirements

### Requirement: Toolchain command on the host
`--hull-toolchain` SHALL be used alone with `add <recipe.json>`, `check <recipe.json>`, `list`, `remove <name>`, `verify [<name>]` or `restore [<name>]` on the host without starting a session. `add` SHALL pull digest-pinned images and download archive URLs without maintenance consent, never build an image, and print each fetched source. `check` SHALL validate offline without fetching. Changes SHALL be locked and atomic.

#### Scenario: Pull without maintenance
- **WHEN** `add` needs to pull a digest-pinned image and `HULL_COBALT_MAINTENANCE` is unset
- **THEN** the command pulls the image, names it in its output, and installs the toolchain

#### Scenario: Fetch failure
- **WHEN** a pull or a download fails
- **THEN** `add` fails naming the image or URL, and the library is unchanged

#### Scenario: Concurrent changes
- **WHEN** two `--hull-toolchain` commands change the library at the same time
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
- **WHEN** the operator runs `--hull-toolchain list`
- **THEN** the output shows the library path and only installed toolchains (or states that no toolchains are installed), without querying the engine or listing bundled catalog entries

#### Scenario: Check does not fetch
- **WHEN** the operator runs `--hull-toolchain check <recipe.json>` with an unreachable source URL
- **THEN** the command validates offline, reports every problem and exits non-zero without fetching

### Requirement: Host-persisted toolchain recipes and restore
When a host sandbox data directory is active, `--hull-toolchain add` SHALL atomically save a normalized recipe JSON, keeping its schema version and its `state` declaration, to `<host_root>/shared/toolchains/<name>.json` after publication, and `remove` SHALL delete it. `--hull-toolchain restore [<name>]` SHALL install missing saved recipes in topological dependency order through the verified `add` pipeline without modifying already-installed toolchains.

#### Scenario: Recipe snapshot saved on add and removed on remove
- **WHEN** the operator runs `--hull-toolchain add` through the macOS or Windows entry and installation succeeds
- **THEN** a normalized regular non-symlink recipe file is written atomically to `<host_root>/shared/toolchains/<name>.json`
- **AND** a later `--hull-toolchain remove <name>` deletes `<host_root>/shared/toolchains/<name>.json`

#### Scenario: Schema 3 snapshot keeps state
- **WHEN** the operator adds a schema 3 recipe with `state` through the macOS or Windows entry, recreates the machine and runs `restore`
- **THEN** the restored toolchain declares the same state paths, and its existing host state directories are used again

#### Scenario: Failed add leaves host recipe store unchanged
- **WHEN** `--hull-toolchain add` fails validation, checksum verification, or the runtime image check
- **THEN** no recipe file is written or overwritten under `<host_root>/shared/toolchains/`

#### Scenario: Restore all saved recipes in dependency order
- **WHEN** the Podman Machine is recreated so the guest library is empty, `<host_root>/shared/toolchains/` contains recipes where toolchain `b` requires `a`, and the operator runs `--hull-toolchain restore`
- **THEN** `restore` installs `a` before `b` through the verified `add` pipeline, reports each result, and skips any toolchain already installed in the guest library

#### Scenario: Restore a single named recipe with its required dependency
- **WHEN** the operator runs `--hull-toolchain restore b` where `b` requires `a`, neither is installed, and both recipes exist in `<host_root>/shared/toolchains/`
- **THEN** `restore` installs `a` first and then `b` without installing unrelated saved recipes

#### Scenario: Missing local archive during restore
- **WHEN** a saved recipe references a local archive file that no longer exists on disk and the operator runs `--hull-toolchain restore`
- **THEN** `restore` reports the missing local archive for that toolchain, continues restoring unrelated independent saved recipes, leaves failed recipes uncorrupted, and exits non-zero

#### Scenario: Untrusted or malformed saved recipe rejected
- **WHEN** a file under `<host_root>/shared/toolchains/` is a symlink, has a filename mismatching its `name`, or fails recipe schema validation
- **THEN** `restore` fails naming the offending recipe before fetching or executing any sources

### Requirement: Recipes can name dependency mirror profiles
Schema 2 and schema 3 recipes SHALL accept an optional bounded `registries` array of profile names, including for image-only toolchains. The library SHALL expose the names as optional index metadata, and `--hull-toolchain add` SHALL print declared `registries` and `notes` to the operator after installation. An absent declaration SHALL be treated as empty. A recipe SHALL have no authority to define an upstream or select the network mode.

#### Scenario: Valid declaration and legacy recipe
- **WHEN** a schema 2 or schema 3 recipe names profiles or a recipe predates the field
- **THEN** the library installs it under the existing schema and offline check rules
- **AND** the index and operator guidance show the optional names when declared

#### Scenario: Operator sees mirror guidance on add
- **WHEN** `--hull-toolchain add` installs a recipe that declares `registries` or `notes`
- **THEN** the command prints the declared mirror profile names and each note after confirming installation

#### Scenario: Destination supplied in a recipe
- **WHEN** a recipe specifies an upstream URL, credential or invalid name in `registries`
- **THEN** validation fails before fetching sources and the installed library is unchanged

#### Scenario: Default toolchain in a mirror-enabled session
- **WHEN** a default toolchain eligible for the session declares an installed profile
- **THEN** the launcher includes that profile in the session's launch-time selection
- **AND** an ineligible or non-default toolchain supplies no automatic activation

#### Scenario: Library disabled or offline
- **WHEN** the library is disabled or the session uses offline networking
- **THEN** recipes add no mirror profile or network access to that session

## ADDED Requirements

### Requirement: Schema 3 recipes
Recipes SHALL accept `"schema": 3`, which allows everything schema 2 allows plus a `state` declaration of home-relative paths whose content persists. Schema 1 and 2 recipes SHALL stay valid and unchanged. A recipe with a schema this wrapper does not support SHALL be rejected, naming the schema, without ignoring unknown fields.

#### Scenario: Runtime and bundle in one toolchain
- **WHEN** a schema 3 recipe lists a pinned Node.js archive placed at `node/` and a local bundle archive providing `bin/openspec`, with `path` `["bin"]`
- **THEN** `add` installs both into one root, the session gets `openspec` but not `node` on `PATH`, and the check runs `openspec --version` offline

#### Scenario: Unknown schema
- **WHEN** a recipe declares `"schema": 4`
- **THEN** `add` and `check` fail naming the schema, and the library is unchanged

### Requirement: Add applies the recipe check first
`add` SHALL run the validation of `--hull-toolchain check` before pulling, downloading or copying any source, and SHALL print each declared state path after installation. The macOS and Windows entries SHALL forward `check` in the same way as the other subcommands.

#### Scenario: Add refuses a state conflict before fetching
- **WHEN** `add` receives a recipe whose state overlaps a reserved path
- **THEN** it fails with the same report as `check`, before any pull or download, and the library is unchanged

#### Scenario: Check from a Podman Machine host
- **WHEN** the operator runs `--hull-toolchain check <recipe.json>` through the macOS or Windows entry
- **THEN** the entry forwards the command, translating a Windows drive path as it does for `add`, and prints the same report
