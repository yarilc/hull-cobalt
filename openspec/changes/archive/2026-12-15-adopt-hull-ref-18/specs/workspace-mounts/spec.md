# workspace-mounts Delta

## ADDED Requirements

### Requirement: Dedicated executable scratch and noexec cache
Every session SHALL mount executable guest scratch at `/hull-scratch` and `noexec` project guest cache at `/hull-cache`, and `hull-egress-guard` SHALL keep granting Landlock `MAKE_SOCK` only to the `/tmp`, `/run` and `/var/tmp` `tmpfs` mounts.

#### Scenario: Executable scratch and noexec cache
- **WHEN** a session writes and runs a compiled binary under `/hull-scratch` and attempts to execute a binary under `/hull-cache`
- **THEN** execution succeeds in `/hull-scratch` (on an executable native guest filesystem) and is denied in `/hull-cache`

#### Scenario: Executable temporary storage leaves the cache noexec
- **WHEN** an Antigravity session starts with the profile's `native.exec_tmp`
- **THEN** `/tmp` and the guest-backed ephemeral `/hull-home` allow execution while `/var/tmp`, `/run`, and `/hull-cache` keep `noexec`

## MODIFIED Requirements

### Requirement: Read only system and temporary storage

The container SHALL use a read-only root filesystem, writable state and workspace, explicitly provisioned ephemeral `tmpfs` storage, a per-session guest-scratch home in shared and read-only state modes, executable guest scratch at `/hull-scratch`, and project guest cache at `/hull-cache`. It SHALL expose only these mounts, the read-only CA bundle when enabled, the toolchain library, and the guard and its session inputs in restricted modes. An engine-enabled session SHALL also see the host's `/sys` read-only. Host service sockets stay outside both the session and its engine. Because the profile declares executable temporary storage, `/tmp` and the ephemeral home SHALL be executable. `/var/tmp`, `/run` and `/hull-cache` SHALL be `noexec`.

#### Scenario: System write attempt

- **WHEN** a process attempts to modify `/usr` and then writes a temporary file
- **THEN** the first operation fails, the second succeeds, and the temporary file does not persist after container removal

#### Scenario: Explicit temporary paths

- **WHEN** a CLI or shell container starts
- **THEN** `/tmp` is writable and executable with `nosuid,nodev`, mode `1777`, and a 128 MiB limit
- **AND** `/var/tmp` is writable with `nosuid,nodev,noexec`, mode `1777`, and a 64 MiB limit
- **AND** with shared state the ephemeral home `/hull-home` is a private `0700` guest-scratch directory, writable and executable with `nosuid,nodev`, and not a `tmpfs`
- **AND** `/hull-scratch` is writable and executable with `nosuid,nodev`, and `/hull-cache` is writable with `nosuid,nodev,noexec`
- **AND** `/run` is a `nosuid,nodev,noexec` tmpfs with a 32 MiB limit that the session user cannot write

#### Scenario: Temporary data expires

- **WHEN** a session writes to `/tmp`, `/var/tmp`, `/hull-scratch` and the ephemeral home outside `.gemini`, terminates, and a new session starts
- **THEN** those files are absent from the new session

#### Scenario: Private keyring runtime

- **WHEN** an account session starts in a restricted mode with explicit temporary mounts
- **THEN** no keyring runtime directory is created, `XDG_RUNTIME_DIR` is the guard's private `/tmp/hull-runtime`, and the guard's private-root layout checks accept the mounts

#### Scenario: Session with library images

- **WHEN** an agy or shell session starts with its private engine
- **THEN** the session keeps its read-only root filesystem and approved temporary paths, sees /sys read-only, and uses only its session-scoped engine endpoint
