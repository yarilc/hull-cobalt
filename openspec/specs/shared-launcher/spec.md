# shared-launcher Specification

## Purpose
Defines how Antigravity's launcher is built from the shared Bash core of the `hull-core` reference and Antigravity's own agent part, so launcher behavior is specified, fixed and tested once for all wrappers.

## Requirements

### Requirement: Launcher runs on the shared core
`hull-cobalt.sh` SHALL be the thin entry script of the reference. It SHALL be identical to the reference's `hull-core.sh` after the wrapper name is replaced, and SHALL dispatch macOS to `launcher/macos/entry.py` and source `launcher/core.sh` with `agent/launcher.sh` and its arguments on Linux. `launcher/core.sh` SHALL be a byte-identical copy from the adopted reference tag, recorded in the reference-copy manifest. Shared lifecycle and security logic SHALL live in the shared launcher.

#### Scenario: Core edited in this wrapper
- **WHEN** `launcher/core.sh` differs from the adopted reference tag
- **THEN** the reference-copy test fails naming the file

#### Scenario: Entry script compared with the reference
- **WHEN** `hull-cobalt.sh` is compared with the reference entry script after replacing the wrapper name
- **THEN** they are identical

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

### Requirement: Antigravity session settings from the agent part
The agent part SHALL make the core run `/usr/local/bin/hull-cobalt-entrypoint` as the restricted application, while unrestricted `agy` sessions use the image entrypoint. Every session SHALL receive `AGY_CLI_DISABLE_AUTO_UPDATE=true` after forwarded and toolchain variables and SHALL have `DBUS_SESSION_BUS_ADDRESS` removed. `HULL_COBALT_YOLO` SHALL add `--dangerously-skip-permissions` before the user's arguments, never in shell mode or the qualification probe. The profile SHALL declare executable temporary storage.

#### Scenario: Restricted application
- **WHEN** an offline or provider `agy` session starts with `HULL_COBALT_YOLO=1` and the user arguments `-p "a b"`
- **THEN** the guard runs `/usr/local/bin/hull-cobalt-entrypoint --dangerously-skip-permissions -p "a b"` with `a b` as one argument

#### Scenario: Fixed settings win
- **WHEN** a toolchain or `HULL_COBALT_ENV_VARS` supplies `AGY_CLI_DISABLE_AUTO_UPDATE=false` or `DBUS_SESSION_BUS_ADDRESS`
- **THEN** the session has `AGY_CLI_DISABLE_AUTO_UPDATE=true` and no `DBUS_SESSION_BUS_ADDRESS`
- **AND** the forwarding list skips both names with a notice

### Requirement: Antigravity launcher tests cover only Antigravity's part

Antigravity's launcher behavior SHALL be tested by the shared `tests/test_launcher.py` and `tests/fake_podman.py`, copied unchanged from the reference tag. `tests/test_wrapper.py` SHALL test only Antigravity's hooks, agent data, credential rules per policy profile and shipped policy inventories. An Antigravity launcher case that the shared tests do not cover SHALL be added to the reference first, not kept as a wrapper copy.

#### Scenario: Wrapper runtime tests

- **WHEN** `bash tests/run-runtime.sh --wrapper` runs
- **THEN** it runs `tests/test_wrapper.py` against this checkout, using the reference release results for the shared launcher tests

#### Scenario: Approval bypass combinations

- **WHEN** tests/test_wrapper.py exercises enabled and disabled HULL_COBALT_YOLO in shared and isolated sessions
- **THEN** the agy bypass arguments follow HULL_COBALT_YOLO and the existing mount and hardening assertions continue to hold

#### Scenario: Retired host-service opt-in

- **WHEN** the shared launcher fixture checks the old Podman opt-in across network modes
- **THEN** the shared suite covers the early refusal and its migration diagnostic

### Requirement: Launcher files pass ShellCheck
`launcher/core.sh`, `launcher/windows/bootstrap.sh`, the launcher fixtures and every `agent/launcher.sh` SHALL each pass ShellCheck alone, at warning level. Each SHALL declare its shell with a `shell=bash` directive. A suppressed finding SHALL concern only data and state the core shares with the agent part, or an indirectly assigned variable, and SHALL carry a comment naming the reason. The reference SHALL provide a check with a pinned ShellCheck version that runs on any checkout.

#### Scenario: Shared files checked alone
- **WHEN** the reference check runs on a reference or wrapper checkout at warning level
- **THEN** it reports no finding for `launcher/core.sh`, `launcher/windows/bootstrap.sh`, `tests/fixtures/agent/launcher.sh`, `tests/fixtures/shell-agent/launcher.sh` or `agent/launcher.sh`

#### Scenario: New finding in the core
- **WHEN** a change to `launcher/core.sh` introduces a ShellCheck warning
- **THEN** the reference check fails naming the file and line

#### Scenario: Lint-only edits keep behavior
- **WHEN** the directives and quoting are added
- **THEN** the shared launcher tests pass unchanged

### Requirement: Shared Windows shim and bootstrap
The shared launcher SHALL include the Windows shim `launcher/windows/core.ps1`, the installer scripts under `launcher/windows/` and the bootstrap `launcher/windows/bootstrap.sh`, copied byte for byte from the reference tag like the other shared files. None SHALL contain agent identifiers: the shim and the installer SHALL read the wrapper name, file name and variable prefix from `agent/profile.json`. Setup SHALL install the bootstrap in every release.

#### Scenario: Shim edited in a wrapper
- **WHEN** a wrapper's `launcher/windows/core.ps1` differs from the reference tag
- **THEN** the reference-copy test fails naming the file

#### Scenario: Agent-neutral shim
- **WHEN** the alignment test scans the shim and the bootstrap
- **THEN** neither contains the reference's name, prefix or other profile identifiers

#### Scenario: Agent-neutral installer
- **WHEN** the alignment test scans the installer scripts
- **THEN** none contains the reference's name, prefix or other profile identifiers, and each is ASCII

### Requirement: Thin PowerShell entry script
Each wrapper SHALL provide `<wrapper>-container.ps1` next to its Bash entry. It SHALL only set strict error handling and run the shared shim with its own directory, its arguments and whether it received pipeline input. The PowerShell entries of all wrappers SHALL be identical. Because propagation copies only shared directories, the adoption steps SHALL name the entry and the repository's `.gitattributes`.

#### Scenario: Comparing two wrappers
- **WHEN** the PowerShell entries of two wrappers are compared
- **THEN** they are byte-identical and contain no agent identifier

#### Scenario: Adopting the Windows entry
- **WHEN** a wrapper adopts the reference tag that introduces the shim
- **THEN** the propagation guide tells the operator to copy `<wrapper>-container.ps1` and `.gitattributes` from the reference

### Requirement: Scripts keep LF line endings in every repository
The reference and every wrapper SHALL carry a `.gitattributes` that checks out text files with LF line endings regardless of the user's `core.autocrlf` setting. A shared test SHALL fail when a tracked text file contains a carriage return.

#### Scenario: Clone with Git for Windows defaults
- **WHEN** a repository is cloned on Windows with `core.autocrlf=true`
- **THEN** the checked-out `.sh`, `.py` and `.ps1` files contain no carriage return

#### Scenario: Carriage return committed
- **WHEN** a tracked text file contains a carriage return
- **THEN** the shared test fails naming the file

### Requirement: PowerShell files pass PSScriptAnalyzer and logic tests
The shim and the PowerShell entry SHALL pass PSScriptAnalyzer at warning level with a pinned analyzer version, and the shim logic tests SHALL pass on PowerShell 7. The reference check SHALL select, without network on any checkout, `HULL_POWERSHELL_IMAGE`, then a registered `powershell` toolchain image (`--pull=never`), then the `tools/powershell.Containerfile` fallback, enforcing `-RequiredVersion` for the pinned analyzer. Windows PowerShell 5.1 SHALL be validated on Windows and logged.

#### Scenario: New analyzer finding
- **WHEN** a change to the shim introduces a PSScriptAnalyzer warning
- **THEN** the reference check fails naming the file and line

#### Scenario: Shim logic regression
- **WHEN** a change breaks argument encoding, environment selection or a refusal rule
- **THEN** the shim logic tests fail without a Windows host

#### Scenario: Offline session with registered powershell toolchain
- **WHEN** the reference check runs in an offline session whose `/toolchains/index.json` registers a `powershell` image present in the session container engine
- **THEN** the check uses that image with `--pull=never --network=none`, verifies the exact pinned PSScriptAnalyzer version, and runs without network access or building `tools/powershell.Containerfile`

#### Scenario: Explicit HULL_POWERSHELL_IMAGE override missing locally
- **WHEN** `HULL_POWERSHELL_IMAGE` names an image that does not exist in `podman`
- **THEN** the reference check exits non-zero before attempting any network download or image build

#### Scenario: Toolchain image carries wrong PSScriptAnalyzer version
- **WHEN** the selected PowerShell image does not contain the exact pinned PSScriptAnalyzer version
- **THEN** `Import-Module PSScriptAnalyzer -RequiredVersion <pinned>` fails closed and the reference check exits non-zero

#### Scenario: Windows PowerShell 5.1 validation
- **WHEN** a reference tag changes the shim, the bootstrap or the Windows entry
- **THEN** the validation log records the Windows host check of that tag on Windows PowerShell 5.1

### Requirement: Shared bootstrap tests
The bootstrap SHALL be tested by shared Linux tests that run it with a fake `wslpath` and a fake managed command. They SHALL cover argument decoding, working-directory translation and refusals, the missing installation and the entry-directory overlap.

#### Scenario: Bootstrap regression
- **WHEN** a change to the bootstrap drops empty arguments
- **THEN** the shared bootstrap tests fail on Linux without Windows

### Requirement: Shared launcher tests grouped by contract phase
Each test class in `tests/test_launcher.py` SHALL hold the cases of one phase of the launcher contract in `docs/launcher-contract.md`: arguments, host and state checks, mounts and image, the session container engine, creation, or shutdown. The class name SHALL name that phase, so a `-k` pattern selects one phase. The agent-profile cases and the fake engine's own checks SHALL keep separate classes.

#### Scenario: Change to shutdown handling
- **WHEN** a maintainer runs `tests/test_launcher.py` with the shutdown phase's `-k` pattern
- **THEN** every shared case of the signal, shutdown and recovery phase runs, and no case of another phase runs

#### Scenario: New shared case
- **WHEN** a change adds a shared launcher case
- **THEN** the case belongs to the class of the phase it verifies

### Requirement: Launcher tests do not wait out production bounds
A shared launcher test that stalls an engine call bounded by `timeout(1)` SHALL shorten that bound inside the test and assert the nominal bound that the core requested. It SHALL NOT wait for the production duration. A test that proves an engine call is unbounded SHALL show that no `timeout(1)` wraps the call. It SHALL NOT rely on wall time alone.

#### Scenario: Stalled read-only query
- **WHEN** a test stalls the engine's `info` query
- **THEN** the launch stops with the query diagnostic, the test log shows the nominal 10 s bound and its 1 s kill delay, and the test takes a fraction of 10 s

#### Scenario: Healthy build and session
- **WHEN** a test runs a build and a session that last longer than every launcher bound
- **THEN** the test log shows no `timeout(1)` around `build`, `create` or `start`, and the session outlives the 20 s shutdown budget

#### Scenario: Grace periods measured by the core
- **WHEN** a bound is measured by the core itself, such as the 5 s grace after a forwarded signal
- **THEN** the test keeps the real duration and runs it for one representative signal

### Requirement: Shared rules compared as tables
A rule that `launcher/core.sh` defines as a function and shares with `network/agent_budgets.py` SHALL be compared with the Python rule over its whole value table in one shell, with no wrapper launch per value. A shared rule written inline in the core SHALL be checked with one launch per outcome. Full launches SHALL show how each outcome of a rule appears in the created command and in the launch messages.

#### Scenario: Kernel table of the process budget
- **WHEN** the shared tests compare the process-budget mechanism for every listed kernel version, with and without the `pids` controller
- **THEN** the core's rule and the Python rule agree on each pair, and one launch for each of `cgroup`, `rlimit` and `none` checks the created command

#### Scenario: Regression in the core's copy of the rule
- **WHEN** the core's rule accepts a kernel version that the Python rule refuses
- **THEN** the table comparison fails and names the kernel version

### Requirement: Launch matrices cover each choice
A shared launcher test that varies launch options SHALL run each value of each option at least once. It SHALL run the full product only of options whose combination changes the result, for example the network mode and the process-budget mechanism. A test of accepted values of one variable SHALL include a rejected value of the same variable, so the test proves that the variable was checked.

#### Scenario: Hardening across modes
- **WHEN** the hardening test runs the offline and unrestricted modes
- **THEN** shared and isolated state, the default entry and the shell option each appear in at least one launch, and the full product of the four options does not run

#### Scenario: Accepted values stopped before the engine
- **WHEN** a test checks accepted values of a variable through launches that a later validation stops before any engine query
- **THEN** a rejected value of the same variable, in the same kind of launch, stops with that variable's own message

### Requirement: Agent-neutral macOS launcher
The shared launcher SHALL include a macOS entry path and guest bootstrap sourced from the reference. Wrapper identity and forwarding rules SHALL come from the agent profile and shared contracts. Setup SHALL package every guest-side file required by the bootstrap in the protected release.

#### Scenario: Comparing reference and wrapper launchers
- **WHEN** a sibling adopts the macOS launcher from a reference tag
- **THEN** the shared files match the tag byte for byte and contain no agent identifiers
- **AND** the adoption checklist names the thin entry update and the macOS validation steps

#### Scenario: Subsequent launch from another project
- **WHEN** a managed macOS session launches from a different project after setup
- **THEN** the guest bootstrap and Linux launcher are loaded from the protected release

### Requirement: Shared macOS entry tests
Shared tests SHALL exercise macOS dispatch and the guest bootstrap with synthetic machine metadata and a fake transport on Linux. Tests SHALL distinguish transport behavior they simulate from observations on a real macOS host.

#### Scenario: Transport regression
- **WHEN** the macOS entry drops an empty argument, accepts an ineligible machine, forwards a reserved variable, alters piped data or accepts a writable overlap
- **THEN** a shared test detects the regression without access to a Mac

#### Scenario: Linux and Windows invocation
- **WHEN** the existing Linux or Windows entry launches a session
- **THEN** its invocation continues through the corresponding launcher path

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

### Requirement: Static agent help text
This wrapper SHALL keep the help of its Antigravity-specific variables as static text in `agent/help.txt`. That text SHALL appear in `--hull-help` after the common variables on the Linux, macOS and Windows entries, without running agent code.

#### Scenario: Agent help on every platform
- **WHEN** `agent/help.txt` documents the `HULL_COBALT_YOLO` and `GEMINI_API_KEY` variables
- **THEN** the Linux, macOS and Windows entries print that text after the common variables in `--hull-help`

#### Scenario: Wrapper without agent help
- **WHEN** `agent/help.txt` is empty
- **THEN** `--hull-help` prints the common help without an agent part

### Requirement: Analyzer pin follows the powershell toolchain kit
The wrapper's shared CI workflow SHALL pin the PSScriptAnalyzer version and package hash of the reference check in `hull-core`, and that version SHALL equal the analyzer version that the `powershell` toolchain kit ships. The workflow SHALL be copied unchanged from the adopted reference tag; the reference's host unit test enforces both rules, so a new pin reaches this wrapper only through a new reference tag.

#### Scenario: Pins agree with the kit
- **WHEN** the wrapper adopts a reference tag
- **THEN** its `.github/workflows/ci.yml` names the same PSScriptAnalyzer version and package hash as the reference check at that tag
- **AND** the reference check, run on this checkout in a session with the kit's image registered, imports the pinned analyzer and checks the files

#### Scenario: Kit ships a different analyzer
- **WHEN** the `powershell` toolchain kit ships a PSScriptAnalyzer version other than the pin
- **THEN** the reference's host unit test fails naming both versions, and this wrapper keeps the adopted pin until it adopts a reference tag that changes it

### Requirement: Guest storage in the shared core
The core SHALL keep project cache keying (including linked Git worktrees, without running `git`), guest scratch setup, mount depth sorting and crash reconciliation in Bash and GNU coreutils. Every session SHALL export `HULL_CACHE_DIR=/hull-cache` and `HULL_SCRATCH_DIR=/hull-scratch`, and `--hull-help` SHALL list `HULL_COBALT_AGENTS_DIR` among the common variables.

#### Scenario: Project cache and scratch without host Python
- **WHEN** an unrestricted session with `HULL_COBALT_TOOLCHAINS=0` launches in a linked Git worktree on a host without Python 3
- **THEN** `launcher/core.sh` resolves the verified main repository path, computes the SHA-256 project cache key, reconciles orphaned scratch directories, and mounts `/hull-cache` and `/hull-scratch` using only Bash and GNU coreutils

#### Scenario: Common storage variables and global skills opt-in
- **WHEN** an Antigravity session starts or `--hull-help` runs
- **THEN** the session exports `HULL_CACHE_DIR=/hull-cache` and `HULL_SCRATCH_DIR=/hull-scratch`
- **AND** `--hull-help` lists `HULL_COBALT_AGENTS_DIR` in the common variables section
