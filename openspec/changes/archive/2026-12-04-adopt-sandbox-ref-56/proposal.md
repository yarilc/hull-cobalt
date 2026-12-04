# Adopt sandbox-ref-56

## Why

Antigravity currently uses the desktop setup and qualification flow from `sandbox-ref-55`. The next reference tag supplies a dedicated Podman Machine, recovers configuration from the host after machine replacement, and qualifies an eligible restricted installation automatically when it needs fresh evidence.

## What Changes

- Adopt the 24 changed and two added shared files from `sandbox-ref-56` via the reference propagation tool, pin the manifest to `f364e6913959053be1238eef54938b0b708aeb15`, and regenerate the Antigravity guides.
- **BREAKING** Make `sandboxes` the default desktop Podman Machine and manage its lifecycle across wrappers. Setup can create it and sessions share it until the last session exits. Podman Machine commands run with detached stdin during setup, Windows install, and launch.
- **BREAKING** Default Antigravity's desktop shared configuration and isolated state to the host sandbox root. Persist portable preferences, mirror profiles, and toolchain recipes there. Support recovery after machine replacement and optional toolchain restore.
- Run the fixed qualification gate automatically on eligible managed restricted launches when boot or effective inputs change. Preserve explicit diagnostics and qualification for manual installations.
- Exercise Antigravity's provider defaults and saved Gemini method, host CA selection, managed qualification, and failed setup rollback with synthetic credentials or without credentials. Keep Google account and Gemini API-key acceptance as operator checks.

## Capabilities

### New Capabilities

### Modified Capabilities

- `container-session` — managed qualification and identity matching before Antigravity sessions.
- `container-setup` — desktop defaults, CA handoff, portable preferences and optional toolchain restore.
- `dependency-mirror` — host-persisted mirror profiles.
- `macos-launcher` — dedicated machine configuration, lifecycle, host state and cold launch.
- `network-egress` — automatic execution of the fixed gate for the effective protected code and profile.
- `session-container-engine` — required engine containment evidence during managed bootstrap.
- `toolchain-library` — host recipe snapshots and restoration.
- `windows-installation` — dedicated machine preparation and cleanup during installation.
- `windows-launcher` — WSL machine lifecycle, verified host data directory and cold launch.
- `workspace-mounts` — Antigravity configuration and isolated state on verified desktop host storage.

## Impact

Shared launcher, setup, network and test files change through the pinned reference copy. Antigravity-owned docs and acceptance fixtures describe and verify the desktop layout and the existing `account`/`google-account` and `gemini`/`gemini-api` methods. The adoption uses the current Antigravity image and policy pins.
