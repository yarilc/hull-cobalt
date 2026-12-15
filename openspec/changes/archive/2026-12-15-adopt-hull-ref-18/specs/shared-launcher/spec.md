# shared-launcher Delta

## ADDED Requirements

### Requirement: Guest storage in the shared core
The core SHALL keep project cache keying (including linked Git worktrees, without running `git`), guest scratch setup, mount depth sorting and crash reconciliation in Bash and GNU coreutils. Every session SHALL export `HULL_CACHE_DIR=/hull-cache` and `HULL_SCRATCH_DIR=/hull-scratch`, and `--hull-help` SHALL list `HULL_COBALT_AGENTS_DIR` among the common variables.

#### Scenario: Project cache and scratch without host Python
- **WHEN** an unrestricted session with `HULL_COBALT_TOOLCHAINS=0` launches in a linked Git worktree on a host without Python 3
- **THEN** `launcher/core.sh` resolves the verified main repository path, computes the SHA-256 project cache key, reconciles orphaned scratch directories, and mounts `/hull-cache` and `/hull-scratch` using only Bash and GNU coreutils

#### Scenario: Common storage variables and global skills opt-in
- **WHEN** an Antigravity session starts or `--hull-help` runs
- **THEN** the session exports `HULL_CACHE_DIR=/hull-cache` and `HULL_SCRATCH_DIR=/hull-scratch`
- **AND** `--hull-help` lists `HULL_COBALT_AGENTS_DIR` in the common variables section

## MODIFIED Requirements

### Requirement: Bounded agent hooks
The shared core SHALL call Antigravity agent code only through the documented hooks `agent_validate`, `agent_approval_bypass`, `agent_command_args`, `agent_environment`, `agent_mounts` and `agent_build_args`, each at its documented point. A missing hook SHALL fall back to the core default. The core SHALL refuse a hook output outside its contract and SHALL stop with the hook's name when a hook fails. No hook SHALL run during shutdown or help, and `agent_help` SHALL NOT be a hook.

#### Scenario: Agent part without hooks
- **WHEN** `agent/launcher.sh` defines none of the hooks
- **THEN** the session runs with the core's default behavior

#### Scenario: Hooks never see session identity
- **WHEN** the fixture agent part records the variables visible to each hook
- **THEN** none contains the session token or the container ID

#### Scenario: Hook output outside its contract
- **WHEN** a hook returns a writable bind, a mount over `/tmp`, `/run`, `/var/tmp`, `/hull-cache`, `/hull-scratch`, `/hull-home/.agents`, a profile `cache_dirs` or `scratch_dirs` destination, the workspace, the home or another mount, a malformed tmpfs size, or a variable name the core sets (including `HULL_CACHE_DIR` and `HULL_SCRATCH_DIR`)
- **THEN** the core refuses to start the session and names the hook

#### Scenario: Leftover help hook
- **WHEN** a wrapper's `agent/launcher.sh` still defines `agent_help`
- **THEN** the alignment check fails and names `agent/help.txt` as the place for its text
- **AND** the core never calls the function

### Requirement: Antigravity agent launcher part
`agent/launcher.sh` SHALL hold Antigravity's profile data for the core, consistent with `agent/profile.json` and `agent/policies/default.json`, including a credential entry for each policy profile of the default policy. Antigravity's hooks SHALL be `agent_approval_bypass` and `agent_help`. Every other hook SHALL use the core default.

#### Scenario: Profile and launcher part disagree
- **WHEN** `agent/launcher.sh` and `agent/profile.json` or the default policy declare different values for the same property
- **THEN** the shared alignment test fails naming the property

#### Scenario: Credential entries
- **WHEN** the alignment test reads `AGENT_CREDENTIALS`
- **THEN** it lists `gemini-api=GEMINI_API_KEY` and `google-account=` with an empty credential

#### Scenario: Guest cache and scratch directories match the profile
- **WHEN** the alignment test reads `AGENT_CACHE_DIRS` and `AGENT_SCRATCH_DIRS`
- **THEN** both are empty, matching a profile without `native.cache_dirs` or `native.scratch_dirs`
- **AND** an entry or `exec` flag that differs from the profile fails the test naming the field

#### Scenario: Help documents the agent variables
- **WHEN** `--hull-help` runs
- **THEN** it lists `HULL_COBALT_YOLO` with `--dangerously-skip-permissions` and `GEMINI_API_KEY` with its forwarding rule after the common variables, and states that the container has no D-Bus session or keyring
