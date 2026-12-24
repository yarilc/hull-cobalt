# Family workspace

<!-- family-workspace:start -->
The Hull repositories are developed as sibling checkouts in one workspace:
`hull-core` (the reference), the six wrappers and the ten toolchain kits. The
workspace root is not a Git repository: nothing kept there is versioned or
safe from cleanup.

- Family-wide OpenSpec changes and specs live in `hull-core/openspec/`, even
  when a change touches every wrapper or kit. The root `openspec/` only points
  there.
- Artifacts with historical or shared value that cannot be a spec or change of
  `hull-core` go to `hull-core/openspec/workspace-history/`, through a
  `hull-core` commit.
- Shared agent memory lives in `hull-core/openspec/workspace-history/memory/`.
  Read its `README.md` when a session starts. Record there, through a
  `hull-core` commit, what later sessions need and no repository records.
  Agents keep no harness-private memory. Keep every instruction and note
  for agents in `AGENTS.md` or in the shared memory.
- Pinned upstream inputs (agent CLIs, images, kit components, locked
  packages, GitHub Actions) change only to a release that the update
  admission policy admits: see "Updating pinned upstream inputs" in
  `hull-core/docs/propagation.md`.
- Session scratch (logs, check scripts, test temporary directories, disposable
  clones) goes under `.scratch/<topic>/` in the workspace root, never in a
  repository or in a new directory at the root, and is removed once its
  results are recorded.
- An agent that delegates checks to subagents gives each one a prepared script
  with its own scratch directory and log, and checks every report against its
  log.
- Write documentation in English, and talk with the user in Italian.
- On a pushing clone, explicitly enable the reviewed privacy hooks with
  `python3 -I .github/scripts/privacy.py hooks install`. If hooks are absent
  or use a custom path, run `python3 -I .github/scripts/privacy.py check --ref <ref>`
  for every proposed branch and tag. See `hull-core/docs/propagation.md` for
  activation, updates and manual integration.
- Commit and merge locally; push only when the user asks.
<!-- family-workspace:end -->

# Change workflow and validation environments

Validate and close work in the session where it is developed, whether it is
a planned change or a maintenance update. Checks on other hosts, a real
installation or with the operator belong to the follow-up after closure.

- **Two cycles:** the continuous cycle takes planned changes and maintenance
  updates to `main`. The periodic cycle publishes a product release when
  the user asks. Use `hull-core` `docs/release-cycles.md` to choose the kind
  of work and follow the steps for each cycle.
- **Before the change starts:** while exploring, proposing or designing, a
  spike may run on another environment to answer one specific question. The
  design records the question, the environment, the command and the result.
  A spike is never a task.
- **During the change:** run every check the session supports. A check the
  session cannot run, or one that fails because of the session's
  environment, is recorded in `docs/validation.md` as unavailable in the
  session, with its reason. It moves to the follow-up and does not block
  closure. A failure caused by the change is fixed in the change.
- **Choosing the checks:** in `hull-core`, a change runs what
  `python3 -I tools/select-tests.py` prints for its files, and its record
  keeps that output with its `map sha256`. A wrapper adoption runs the
  checklist that `tools/propagate.py` prints for it, which covers only the
  wrapper's own image, profile and tests; the reference's record is the
  evidence for the shared tests that use only the fixture profiles.
- **Parallel checks:** an agent that can start subagents runs independent
  checks in parallel on a faster model: separate runner modes, unit runs in
  different images, log summaries. It checks each report against the logs
  before recording it, and the record names the checks that shared an
  engine. A check that failed because of another suite on the same engine
  runs again alone, and the record names both results. An agent without
  subagents runs the checks itself, in parallel processes where the tools
  allow.
- **Test storage in a session:** `$HOME`, `/tmp` and `/var/tmp` are `noexec`
  there. Point `HULL_TEST_TMPDIR` at a new directory on the workspace
  mount, and remove it afterwards, or tests with stubs fail for the
  session's reasons.
- **After closure:** runs on other environments are follow-up verification:
  runner modes on WSL and on the macOS Podman Machine, `tools/adoption-run.sh`,
  `tools/windows-validate.ps1` on Windows PowerShell 5.1, sessions opened on
  another host, and operator checks with real accounts. `tasks.md` lists
  them as plain bullets under "Follow-up after closure", never as
  checkboxes. `docs/validation.md` lists them as pending, then their results.
  Host runner modes run once per product release, after its `vX.Y.Z` tags,
  at the reference tag every wrapper pins. Its runs cover the reference
  tags since the previous product release. Their host follow-ups resolve to
  the product release record. Fix defects through the continuous cycle.

`CLAUDE.md` imports this file for Claude Code and holds nothing else: edit
only `AGENTS.md`.

# Security constraints

- Every session drops all capabilities and sets no-new-privileges. Never add capabilities back, add `--privileged` or disable no-new-privileges to fix a tool; record the limitation in `docs/validation.md` instead.
- Sessions have validated, inspected memory, CPU and process budgets (`HULL_COBALT_MEMORY_LIMIT`, `HULL_COBALT_CPU_LIMIT`, `HULL_COBALT_PIDS_LIMIT`; defaults 4g, 2, 512) and an optional `HULL_COBALT_RUN_TIMEOUT`. No value disables a budget. A budget whose cgroup v2 controller the rootless engine does not delegate (`Host.CgroupControllers`) is omitted, announced and bound into the qualification identity; never require host changes to delegate it. Reported controllers count as delegated only with the `systemd` cgroup manager (`Host.CgroupManager`): a rootless `cgroupfs` engine reports controllers but applies no limits, so it delegates none (`delegated()` in `network/agent_budgets.py`, mirrored in `launcher/core.sh`). The process budget alone falls back to a soft and hard process rlimit set by the container’s first process when the engine kernel (`Host.Kernel`) is Linux 5.14 or later, which counts it per container; the mechanism (`cgroup`, `rlimit` or `none`) is one rule in `network/agent_budgets.py` and `launcher/core.sh`, verified and qualified like a cgroup budget.
- Sessions keep automatic read-only tmpfs provisioning so the engine provides `/dev` and a PTY-capable `devpts`, with an empty read-only `/dev/shm` and `/run/secrets` mask; never reintroduce `--read-only-tmpfs=false`, an explicit `devpts` mount (it gets `ptmxmode=000`) or a writable `/dev/shm`.
- The recipe fetches Debian packages over verified HTTPS only; the host CA reaches the apt and agy download steps only as the `build-ca` secret. It creates `/workspace` in a build step: never declare a `WORKDIR` that no build step creates.
- Sensitive workspace roots (`/`, system directories, `/tmp`, the physical home, `/mnt/<letter>` and the Windows system and profile folders on those drives) are refused unless exactly `HULL_COBALT_ALLOW_UNSAFE_WORKSPACE=1`.
- Image inputs (base digest and `agy` release artifact with SHA-512 per architecture) are pinned in `Containerfile` and change only through the README update procedure. OpenSpec is not bundled in the image; the operator toolchain library provides it.
- Use the propagation checklist for an adoption. `tests/test_wrapper.py` and `tests/test_image_pins.py` exercise Antigravity's inputs without credentials.

# Network sandbox

- `hull-cobalt.sh` is the shared thin entry. It dispatches macOS to `launcher/macos/entry.py`. On Linux it sources `launcher/core.sh` with Antigravity's `agent/launcher.sh`, which supplies profile values, the restricted entrypoint, executable temporary storage, `AGY_CLI_DISABLE_AUTO_UPDATE=true`, and the `HULL_COBALT_YOLO` help and approval hook. The core owns arguments, mounts, state, signals, and the session lifecycle. See `docs/launcher-contract.md` in `hull-core` for the shared contract. Make shared launcher changes there.
- `hull-cobalt.ps1` is the thin Windows entry, identical in every wrapper under the wrapper's name: it runs the shared shim `launcher/windows/core.ps1`, which starts the managed installation inside a Podman machine's WSL distribution through `launcher/windows/bootstrap.sh`, and runs sessions and setup in the machine's systemd namespaces through `launcher/windows/enter.sh`. Windows supports every network mode that setup prepared, without Podman delegation; see the README's Windows section. `launcher/windows/` is shared like `launcher/core.sh`.
- The desktop entries share the rootless `hull` Podman Machine across wrappers. Podman Machine commands use detached stdin. Managed launches hold a session lock through qualification and application exit, and the last session stops the machine.
- An unset or empty `HULL_COBALT_NETWORK` selects `provider`. Missing protected installation or provider settings stop the launch with setup guidance. Managed restricted launches qualify the effective identity on the current boot when matching reusable evidence is missing. Every image build and proxy pull needs exact `HULL_COBALT_MAINTENANCE=1`. `--hull-build` without `agy` arguments builds and exits. Exact `HULL_COBALT_PODMAN=1` is refused in every launch mode with migration guidance.
- Native Linux defaults to shared `~/.gemini`. Managed macOS and Windows launches use the verified host sandbox root for `hull-cobalt/config` or `hull-cobalt/state`. In shared mode `HULL_COBALT_CONFIG_DIR` can select a different configuration directory. `HULL_COBALT_STATE_DIR` selects an isolated home. Desktop setup saves portable preferences and can restore saved toolchains after machine recreation.
- Explicit `mirror` mode serves approved read-only dependencies on the confined loopback listener and skips provider setup authentication. Provider mode can serve the same routes alongside its CONNECT tunnels. `--hull-mirror` manages profiles on protected host storage. Setup explains that approved mirror upstreams can see request paths and timing. `hull-ref-23` requires matching mux protocol 2 and guard revision `abi3-seccomp-mux-v2`. Refresh the prepared runtime and proxy images and guard through setup to renew qualification.
- `agent/profile.json` and `agent/policies/default.json` hold every Antigravity-specific value used by the shared network code (identity, images, state layout, the `google-account` and `gemini-api` profiles). Restricted preparation, proxy lifecycle and restricted container arguments come from `network/session.py` (`prepare`, `start`, `agent-args`, `stop`), called by the core.
- `network/`, `setup/`, `launcher/` and the shared tests listed in `tests/test_alignment.py` are byte-identical copies of `hull-core` at `hull-ref-23`. Keep agent identifiers (`antigravity`, `agy`, `gemini`) out of shared files. Fix shared defects in `hull-core`, then propagate the files and update `tests/test_reference_copy.py`.
- The reference templates render `README.md` and the Linux, macOS, Windows, toolchain, mirror, and security guides. Put Antigravity-specific guidance in `agent/readme-notes.md`. Use the standalone recipes and operator-managed mirror profiles documented in the guides.
- The shared `setup/toolchains.py` manages the operator toolchain library, mounted read-only at `/toolchains`; the core owns its dispatch, mount and environment, and places the toolchain environment before `AGY_CLI_DISABLE_AUTO_UPDATE=true`. Every session starts the session engine unless `HULL_COBALT_ENGINE=0`. Keep its fixed hardening exceptions and lifecycle in the shared reference. Sessions receive no host Podman socket.
- There is no D-Bus session or keyring in the container: `agy` keeps account tokens in files in the private state home. Never add a Unix-socket exception to the guard for a bus or another tool.
- New users start with `--hull-setup`. Basic setup selects provider with `account` or a saved `gemini` method, enables `HULL_COBALT_YOLO` and asks the budget and CA questions. On macOS and Windows the entry collects CA trust before guest setup. The `account` method declares empty `login_args`. Basic setup names the command for sign-in inside interactive `agy`, and `--hull-advanced-setup` offers that sign-in.
- The adoption checklist selects from `bash tests/run-runtime.sh --wrapper`, `--setup-runtime`, `--qualification`, `--network`, and the default unrestricted suite. `--wrapper` runs `tests/test_wrapper.py`. Use the reference release's results for shared fixture-only suites. Automated tests use synthetic credentials. Record the guarded terminal probe result if the runner cannot attach, and list Google account and Gemini API-key acceptance as operator follow-up.
- Every tracked `*.sh` file, the shared `launcher/core.sh` and launcher fixtures included, passes `bash ../hull-core/tools/shellcheck.sh .` (pinned ShellCheck, warning level). Antigravity's agent part `agent/launcher.sh` starts with `# shellcheck shell=bash disable=SC2034,SC2154`, because the core reads its data and defines the state its hooks read.
- Every tracked `*.ps1` file passes `bash ../hull-core/tools/powershell.sh .` (pinned PSScriptAnalyzer, warning level), which also runs the shared shim tests `tests/windows/shim_tests.ps1` against a fake `wsl.exe`. The thin entry and the shim stay ASCII and run on Windows PowerShell 5.1 and PowerShell 7; Windows PowerShell 5.1 itself is validated on a Windows host, as follow-up after closure. Scripts keep LF line endings through `.gitattributes`.
