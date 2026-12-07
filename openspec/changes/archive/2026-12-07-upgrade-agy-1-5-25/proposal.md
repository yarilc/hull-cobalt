# Proposal

## Why

`hull-cobalt` currently pins the Google Antigravity CLI (`agy`) to `1.5.3` (from 2026-11-09). The official Antigravity CLI release manifests (`linux_amd64.json` and `linux_arm64.json`) now publish `1.5.25` (build `1.5.25-4542227695927296`), 22 releases ahead. Upgrading to `1.5.25` keeps the containerized CLI current while preserving digest/SHA-512 pinning, auto-update suppression, and the existing network egress policy contract.

## What Changes

- Update `Containerfile` to pin `AGY_VERSION=1.5.25` along with the verified official Linux `amd64` and `arm64` release artifact URLs and SHA-512 checksums from the official manifests (checked 2026-12-07).
- Update `agent/policies/default.json` metadata (`revision`, `source_date`, `tested.cli`) to match `1.5.25` (as required by `runtime-image` and `tests/test_image_pins.py`), keeping the approved destination sets for `google-account` (7 hosts) and `gemini-api` (`generativelanguage.googleapis.com:443`) unchanged based on static binary inventory parity.
- Update `tests/test_network_runtime.py` so the version check reads the pinned `AGY_VERSION` from `Containerfile` instead of hardcoding `'1.5.3'`.
- Update `docs/network-contract.md`, `CHANGELOG.md`, and `docs/validation.md` to record `agy` `1.5.25`, the static inventory findings, and the post-build operator verification coverage.
- Keep `node:22-bookworm-slim@sha256:be979e55…`, `OPENSPEC_VERSION=2.3.0`, `AGY_CLI_DISABLE_AUTO_UPDATE=true`, `container-entrypoint.sh`, `agent/profile.json`, and all shared `hull-core` reference files unchanged.

## Capabilities

### New Capabilities

<!-- None. -->

### Modified Capabilities

- `network-egress`: Update the version-scoped `Measured Google account hosts` and `Profile-scoped telemetry exception` requirements from `agy` `1.5.3` to `agy` `1.5.25` while preserving the exact approved destination sets, denied sandbox/auto-updater endpoints, and telemetry scope.

## Impact

- **Affected repository:** `hull-cobalt` only (`Containerfile`, `agent/policies/default.json`, `tests/test_network_runtime.py`, `docs/network-contract.md`, `CHANGELOG.md`, `docs/validation.md`, and `openspec/specs/network-egress/spec.md` on archive). Zero changes to `hull-core` or other wrappers.
- **Operational impact:** Changing `Containerfile` changes the image's `build-inputs-hash` label, and changing `agent/policies/default.json` changes the policy revision (`antigravity-2026-12-07-v1`). Existing local installations require an explicit maintenance rebuild (`HULL_COBALT_MAINTENANCE=1 ./hull-cobalt.sh --hull-build`) and setup/requalification (`./hull-cobalt.sh --hull-setup`) for restricted network modes.
- **Out of scope:** Adding new Google Workspace or optional connector hosts (`gmail.googleapis.com`, `drive.googleapis.com`, etc.) to `google-account`, changing `OPENSPEC_VERSION`, or modifying shared `hull-core` files.
