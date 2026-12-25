# Antigravity Notes

## Authentication and persistent state

In shared mode, the configuration directory is mounted at
`/hull-home/.gemini` below an ephemeral, executable home on native guest
scratch storage, created empty for each session. On native Linux
it defaults to `~/.gemini`. On macOS it defaults to
`${HOME}/.config/hull/hull-cobalt/config`, and on Windows to
`%USERPROFILE%\.config\hull\hull-cobalt\config`.
`HULL_COBALT_CONFIG_DIR` can select another directory accessible
to the launcher, using an absolute path without colon, CR or LF. Settings are
in `antigravity-cli/settings.json` under the selected configuration directory.

| `HULL_COBALT_STATE_DIR` | State |
| --- | --- |
| unset or empty | Shared configuration below an ephemeral home |
| a path | That private isolated home, mounted at `/hull-home` |

A nonempty `HULL_COBALT_STATE_DIR` conflicts with
`HULL_COBALT_CONFIG_DIR`, must be absolute and must not overlap the
workspace; `.gemini` and the CA parent inside it must stay inside the home and
be private. Earlier versions defaulted to a separate home at
`~/.local/share/hull-cobalt/home`. On desktop the setup default for
an isolated home is `hull-cobalt/state` under the same host sandbox
root. To use an existing isolated home, set `HULL_COBALT_STATE_DIR`
to its path. `HULL_COBALT_READONLY_STATE` (`1`, `true` or `yes`) mounts
the existing configuration read-only instead; it must exist, nothing is created,
and `agy` cannot save sign-ins or sessions in such a launch.

With shared state only `.gemini` persists; `agy` files under `~/.config`
(plugin secrets, user scope) last only for the session. With the native Linux
shared default, other tools using `~/.gemini` share their files with the
container. Select isolated state to give Antigravity a separate home.

For account sign-in, launch from an interactive terminal and choose Google
OAuth. The container has no D-Bus session or keyring, so `agy` uses its file
token storage (`~/.gemini/antigravity-cli/antigravity-oauth-token`). A
process-local SSH environment marker requests Google's remote sign-in flow, so
authorization uses an external browser and a code entered in the terminal. No
host SSH client, SSH agent, display, D-Bus, or keyring is mounted, and no port
is published. Google account login, token reuse, and `/logout` must be verified
with an actual account; see the validation record for current coverage.

Account tokens and other state persist in the selected home. Directory
permissions protect them, including the user-only NTFS ACL on the verified
Windows sandbox data root. Keep the directory and its backups private. State creation,
physical path resolution, ownership, access, and permission checks complete
after engine verification and before image inspection or build, including
explicit rebuilds. A new state directory can therefore remain after a later
image failure. The wrapper scopes its private creation umask to state directory
creation; this does not set the container process umask. Newly created
directories use user-only permissions; existing directory permissions are not
changed recursively. The state directory must belong to the caller and deny
group/other access. Startup fails if it is not private; run `chmod 700` on an
existing directory on a POSIX filesystem. On Windows, use the verified host
sandbox root or native Linux storage. `/logout` uses
the CLI's native account logout behavior. Removing a container does not remove
its persistent state.

For automation without a terminal, select the native API key provider. Open
the settings file in the selected state and merge this setting into its JSON object:

```json
{
  "modelProvider": "gemini"
}
```

Export `GEMINI_API_KEY` in the calling shell, then run:

```bash
hull-cobalt -p "Describe this repository" --print-timeout 60s
```

The wrapper forwards an existing key by name in unrestricted mode when the
forwarding list includes it, or in provider mode with the
`gemini-api` profile, without printing it or reading host credential files. A
key alone does not select the provider. Missing keys produce native CLI
diagnostics. Session-only `--settings` provider selection also works. Removing
`modelProvider` restores account sign-in. ADC, Vertex AI and enterprise setup
are outside this version's scope.

On Windows, set `$env:GEMINI_API_KEY` before starting the wrapper.
Use a path inside the Podman Machine distribution for
`HULL_COBALT_CONFIG_DIR` and `HULL_COBALT_STATE_DIR`.
The default managed command keeps account tokens in the host-backed
configuration directory above. See [desktop setup and recovery](setup.md#macos-and-windows-with-podman-machine).

### Keyring migration

- The private D-Bus session and GNOME keyring were removed: `agy` now keeps
  account tokens in files. Accounts signed in through the keyring sign in again
  once. The old keyring files stay in the state home
  (`.local/share/keyrings/`); delete them after the new sign-in if you no
  longer need them.

## Permissions

`HULL_COBALT_YOLO` accepts `1`, `true` or `yes`, and `0`, `false` or `no`,
ignoring case. An unset or empty value leaves native approvals enabled.
Unsupported values stop before image operations. Shell mode validates the
setting and starts Bash without agy arguments.

```bash
hull-cobalt -p 'Check the project'
HULL_COBALT_YOLO=1 hull-cobalt -p 'Check the project'
```

YOLO adds Google's `--dangerously-skip-permissions` without modifying saved
settings. Disabling this variable does not override permission flags supplied
directly to `agy` or existing settings. Google's internal terminal sandbox
(`--sandbox`) is separate from approvals and from container isolation. Its
availability depends on the host kernel and namespace policy.

### Known internal sandbox incompatibility

Antigravity CLI 1.4.12 failed to execute sandboxed terminal commands in the
tested Linux amd64 / WSL2 environment with rootless Podman 4.9.3 and its
standard seccomp profile. The CLI reported a sandbox server connection reset;
its log identified the underlying failure:

```text
sbox: sethostname: operation not permitted
```

The default profile blocks `sethostname` without `CAP_SYS_ADMIN`, including
when the CLI attempts it inside a nested user namespace. Basic namespace and
Bubblewrap checks succeeded, so those checks alone do not establish that
Google's internal sandbox is usable. The CLI returned exit code 0 despite
the failed tool call; verify the actual operation and its output.

The project retains Podman's standard seccomp policy and does not provide a
custom-profile override or add capabilities to work around this issue. On
the tested setup, omit `--sandbox` and keep the native
`enableTerminalSandbox` setting disabled. Normal approval checks remain
available, and the outer container still enforces its existing mount,
identity, and read-only root filesystem boundaries. YOLO remains a separate
choice about native approvals.

In restricted modes the guard's filter and the dropped capabilities also stop
Bubblewrap from creating namespaces (`Failed to make / slave: Operation not
permitted`). Commands still run inside the guarded container, which is the
boundary; the guard is never relaxed for the internal sandbox.

This finding applies to the tested versions and environment. Recheck internal
sandbox compatibility after relevant CLI or engine updates; see the evidence
and accepted limitation in [docs/validation.md](validation.md).

## TLS GREASE ECH compatibility

`agy` 1.6.1 is built with Go 1.28 and sends a TLS 1.3 GREASE Encrypted Client
Hello extension (`0xfe0d`, RFC 9849 section 6.2) by default. The trusted
CONNECT proxy rejects any ClientHello carrying ECH or GREASE ECH with
`tls-ech`, because a passive non-intercepting proxy cannot distinguish GREASE
ECH from real ECH hiding another server name without weakening destination-name
binding.

Restricted sessions (`offline`, `mirror` including tunnel grants, and
`provider`, including `--hull-shell`) set `GODEBUG=tlsechgrease=0` after
toolchain and forwarded variables, so `agy` uses a supported non-ECH TLS
configuration. `unrestricted` sessions leave `GODEBUG` unset and keep Go's
default; listing `GODEBUG` in `HULL_COBALT_ENV_VARS` forwards the caller's value
by name only in unrestricted sessions, while restricted sessions skip it with a
notice. The proxy's `tls-ech` rejection and mandatory server-name binding are
unchanged. Existing installations need no runtime image rebuild, only a
refreshed protected installation and requalification.

## Telling the agent

The wrapper never edits `GEMINI.md`, `AGENTS.md` or other instruction files.
The library contains a generated `/toolchains/toolchains.md` with the usage
rules and every installed toolchain, plus a machine-readable
`/toolchains/index.json`. Add one line to the project's `GEMINI.md` or
`AGENTS.md`, or to `GEMINI.md` in the selected configuration directory
(`/hull-home/.gemini/GEMINI.md` in the session). The `agy` binary names
both files. Which ones it loads was
not verified without credentials.

```markdown
Read /toolchains/toolchains.md before using or looking for build tools.
```

The agent then runs a toolchain in one command with
`. /toolchains/<name>/env.sh && <command>`. This form also works for
toolchains added after the session started.

## Updates and rollback

`agy` automatic updates are disabled with `AGY_CLI_DISABLE_AUTO_UPDATE=true`.
The binary belongs to the read-only image. To update, preserve the current
image and explicitly rebuild:

```bash
podman tag localhost/hull-cobalt:latest localhost/hull-cobalt:previous
HULL_COBALT_MAINTENANCE=1 hull-cobalt --hull-build
# Roll back the executable and toolchain:
HULL_COBALT_IMAGE=localhost/hull-cobalt:previous hull-cobalt --version
```

An absent image is built only with `HULL_COBALT_MAINTENANCE=1`.
Explicit builds keep the layer cache; a changed recorded version or checksum in
`Containerfile` invalidates the download layers, so the build downloads the
recorded artifacts again and verifies their checksums. The build prints the
`agy` version and binary architecture. It installs the recorded `agy` release,
not the latest published one; Debian packages are not pinned, so builds are not
bit-for-bit reproducible.

### Updating pinned image inputs

Move a pin only to a release that the family update admission policy admits
(`hull-core` `docs/propagation.md`, "Updating pinned upstream inputs").

1. Read `https://antigravity-cli-auto-updater-974169037036.us-central1.run.app/manifests/linux_amd64.json`
   and `linux_arm64.json` for the new release.
2. Record `AGY_VERSION`, both `AGY_URL_*` values and both `AGY_SHA512_*` values,
   and any new base digest (from
   `podman image inspect --format '{{.Digest}}'` after pulling
   `docker.io/library/node:24-bookworm-slim`) in `Containerfile`. OpenSpec is
   not an image input; update it through the toolchain library's recipe
   procedure in [Toolchains & Container Tests](toolchains.md).
3. Rebuild explicitly with `HULL_COBALT_MAINTENANCE=1 hull-cobalt --hull-build`
   and check `agy --version` and that `openspec` is absent from the image.
4. Update `tested.cli` in `agent/policies/default.json` to the same version
   (`tests/test_image_pins.py` checks it), remeasure the Google hosts, rerun
   the credential-free wrapper and image-pin suites and the applicable runtime
   checks, and requalify. Verify account login manually.
5. Record the tested versions and results with the date in `docs/validation.md`.
State persists across image updates; back it up separately if you need to
restore application data as well as the executable.

## Engine verification records

The launch service must be a same-host Unix endpoint such as `unix:///run/user/1000/podman/podman.sock`, with an absolute socket path beyond the root directory. The launcher accepts one Podman verification record with an optional final LF and rejects malformed or additional records.
