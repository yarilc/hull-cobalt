# Changelog

All notable changes to this project are documented in this file.

## [Unreleased]

### Changed

- Pin Antigravity CLI `1.6.1` from the official update manifests, admitted at
  the 2026-12-20 update check (previously `1.5.25`). The provider hosts and the
  policy revision are unchanged.

## [1.1.0]

### Added

- Adopt shared reference `hull-ref-15`. Project egress ACLs (`--hull-acl`)
  grant read-only HTTPS access to explicitly approved paths. `hull-fetch`
  uses those grants, and `--hull-netlog` shows the project's session traffic.
- Schema 3 toolchain recipes can declare persistent state. Use
  `--hull-toolchain check <recipe.json>` to validate a recipe offline.

### Changed

- Update the shared runtime base to Node.js 22.24.0, which includes security fixes.
  Rebuild the runtime image under maintenance to use the updated base.
- **OpenSpec migration (breaking).** The runtime image drops the bundled CLI
  and sessions stop mounting the host's `~/.config/openspec`. Register the
  recipe from the [standalone OpenSpec kit](https://github.com/yarilc/openspec-toolchain)
  with `hull-cobalt --hull-toolchain add <recipe.json>`. Copy the contents of your
  existing configuration manually into `openspec/.config/openspec/` under
  `~/.config/hull-toolchain-state/` on Linux and WSL or under
  `.config/hull/shared/.config/hull-toolchain-state/` in your desktop home on
  macOS and Windows. See [toolchain state](docs/toolchains.md#toolchain-state).
- See [Antigravity authentication and persistent state](docs/antigravity.md#authentication-and-persistent-state) for account setup and configuration.

### Fixed

- `--hull-netlog --follow` emits the selected session's final complete records
  once, in order, even when retention moves the log between reads.
- Release archives include the guides linked from the README and validate
  local document paths and headings in both `.tar.gz` and `.zip` formats.

## [1.0.0] - 2026-12-07

### Added

- Product version file (`VERSION` at `1.0.0`) and `--hull-version` across Linux/WSL, macOS, and Windows.
- Shared GitHub Actions CI (`ci.yml`) and release automation (`release.yml`) from `hull-core` tag `hull-ref-6`, with deterministic `.tar.gz`/`.zip` archives, `SHA256SUMS`, and build provenance attestations.
- Updated base runtime image to `docker.io/library/node:22-bookworm-slim` (Node.js 22.23.5) with OpenSpec CLI `2.3.0`.

- Guided setup (`add-container-setup`): `--hull-setup` prepares images,
  guard and a protected installation with a managed launcher at
  `~/.local/bin/hull-cobalt`, qualifies restricted modes and runs a
  smoke check. For the `account` method it offers sign-in inside the interactive
  `agy` (empty `login_args`, `hull-amber` tag `hull-ref-9`).
- `docs/setup.md`, the shared `tests/test_setup.py` and `tests/test_alignment.py`,
  `tests/test_setup_runtime.py`, and the five-wrapper parity table.
- The wrapper passes client stderr through the shared diagnostics filter.

- Network modes (`add-network-egress`): `HULL_COBALT_NETWORK` selects
  `offline`, `provider` (exact-destination egress proxy) or `unrestricted`.
  Restricted modes use the native guard, the multiplexed relay and the egress
  proxy copied unchanged from `hull-amber` tag `hull-ref-8`.
- Provider profiles `google-account` and `gemini-api` in
  `agent/policies/default.json`, with `agent/profile.json`.
- `--hull-qualify` and the per-launch local qualification check.
- Opt-in host CA trust (`HULL_COBALT_TRUST_HOST_CA`,
  `HULL_COBALT_CA_BUNDLE`).
- Shared state: an empty `HULL_COBALT_STATE_DIR` mounts the host
  `~/.gemini` (or the new `HULL_COBALT_CONFIG_DIR`) below an
  ephemeral home. An unset value keeps the dedicated home.
- `docs/network-contract.md`; network runtime, TLS fixture and reference-copy
  tests.

### Changed

- Pin `agy` 1.5.25 (`1.5.25-4542227695927296`, verified Linux `amd64` and `arm64`
  release archives and SHA-512 checksums) and bump `agent/policies/default.json`
  revision to `antigravity-2026-12-07-v1` with unchanged egress destination sets.
- Pin OpenSpec 2.3.0 in the image (`agy` remains at 1.5.3 because the live
  manifest 1.5.25 is below the 72-hour soak threshold). Use
  `openspec init --scope project` inside shared-state sessions because
  OpenSpec 2.1+ defaults to `~/.agents/skills/` under the ephemeral home.
- Pin OpenSpec 2.0.0 in the image. This release generates skills in
  `.agents/skills/` and removes the generated `/opsx:*` command files.
- Shared files now come from `hull-amber` tag `hull-ref-10`: a failed
  setup smoke check shows the wrapper's sanitized stderr, and setup refusals of
  non-private directories name the reason and the `chmod 700` fix.
- Account profile hosts (`add-daily-cloudcode-host`): `google-account` now
  also allows the hosts that the operator sessions of 2026-11-11 saw denied:
  `daily-cloudcode-pa.googleapis.com` (default Cloud Code URL of `agy` 1.5.3),
  `www.googleapis.com` (user information), `aicode.googleapis.com`,
  `www.gstatic.com` and `play.googleapis.com` (telemetry). Without them, the
  eligibility check failed with `Bad Gateway`. Telemetry stays denied under
  `gemini-api`, and the sandbox Cloud Code variants stay denied. Policy
  revision `antigravity-2026-11-11-v2`: existing installations must rerun
  `--hull-setup` or `--hull-qualify`.
- A launch with no `HULL_COBALT_NETWORK` now stops with
  `setup required:` guidance naming `--hull-setup`.
- Shared files now come from `hull-amber` tag `hull-ref-9`.

- **BREAKING:** every launch requires an explicit
  `HULL_COBALT_NETWORK`. Set `unrestricted` to keep the previous
  networking.
- **BREAKING:** every image build, including the build of a missing image,
  requires exact `HULL_COBALT_MAINTENANCE=1`.
- **BREAKING:** the private D-Bus session, the GNOME keyring and its passphrase
  were removed (`keyring-session.sh`, `dbus`, `gnome-keyring`, `libsecret`).
  `agy` keeps account tokens in files in the private state home; accounts
  signed in through the keyring sign in again once.
- **BREAKING:** `HULL_COBALT_PODMAN=1` is rejected in `offline` and
  `provider`.
- The image copies `network/relay.py` and `network/mux.py` and includes
  `openssl`; the build context admits five files.
- Restricted sessions forward no host proxy or CA variables; `GEMINI_API_KEY`
  is forwarded only in unrestricted mode and with `gemini-api`.
