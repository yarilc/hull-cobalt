# Proposal

## Why

The `hull-cobalt` runtime image pins OpenSpec `2.0.0` (2026-11-11). Applying the agreed 72-hour soak rule on 2026-12-06 (cutoff `2026-12-03T03:00Z`) selects OpenSpec **`2.3.0`** (2026-12-02) as the newest stable release at least 72 hours old.

The `agy` CLI stays at **`1.5.3`**. Google's official auto-updater manifest (`manifests/linux_{amd64,arm64}.json`) exposes only the current release (`1.5.25`, released 2026-12-05), which is below the 72-hour threshold and has community-reported `VALIDATION_REQUIRED` / `SUBSCRIPTION_REQUIRED` authentication loops (`1.5.23`–`1.5.25`). Exact npm publication timestamps and the live `agy` manifests must be confirmed from a host with direct network access before applying the pin (because this proposal was authored inside a restricted session).

## What Changes

- **`Containerfile`**:
  - Move `OPENSPEC_VERSION` from `2.0.0` to `2.3.0`.
  - Keep `AGY_VERSION=1.5.3`, both `AGY_URL_*` values, both `AGY_SHA512_*` values, and the `node:22-bookworm-slim` base image digest (`sha256:4b150b48...`, Node `22.23.4`, which satisfies OpenSpec's `>= 22.20.0` requirement) unchanged.
- **Tests:**
  - `tests/test_image_pins.py`: update the OpenSpec version-range mutation (`2.0.0` -> `2.3.0`).
- **Documentation:**
  - `docs/validation.md`: add a dated maintenance entry recording the npm timestamp verification, live `agy` manifest check (documenting why `agy` stays at `1.5.3`), old and new image IDs, offline OpenSpec round trip, and suite results.
  - `CHANGELOG.md`: record the OpenSpec `2.3.0` pin under Unreleased.
- **Notable upstream behavior note (no wrapper change in this pure pin bump):**
  - OpenSpec `2.1.0`+ changes the default of `openspec init` to global scope (`~/.agents/skills/`). In `hull-cobalt` shared-state mode, `/hull-home` is an ephemeral tmpfs (only `.gemini` persists), so operators running `openspec init` inside a container must pass `--scope project` and decline migrating local skills to global scope during `openspec update`. OpenSpec `2.1.1`+ bundles skills in the npm package for offline installation; `2.2.0` adds the `/openspec` skill router while keeping explicit `/openspec-*` skills compatible; `2.3.0` adds opt-in Lifecycle Actions.

No shared launcher file, `agent/launcher.sh`, `container-entrypoint.sh`, policy file, or base image digest changes, and no new `hull-ref-*` tag is created.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. Existing `runtime-image` requirements already require an exact recorded `@fission-ai/openspec` version, and `network-egress` explicitly names `agy` `1.5.3`, which does not change. This change sets `skip_specs: true`.

## Impact

- **Files:** `Containerfile`, `tests/test_image_pins.py`, `docs/validation.md`, `CHANGELOG.md`.
- **Policy:** `agent/policies/default.json` (`tested.cli`, hosts, and revision `antigravity-2026-11-11-v2`) stays unchanged because `AGY_VERSION` stays `1.5.3`. No Google host is remeasured.
- **Image identity:** changes `localhost/hull-cobalt`; operators must rebuild with exact `HULL_COBALT_MAINTENANCE=1` and rerun `--hull-setup` (or `--hull-qualify`) on each host.
- **Out of scope:** updating `agy` (deferred to a separate change with its own manifest read, endpoint inventory, operator authentication check, and `network-egress` spec delta once a release meets the 72-hour rule), updating `node:22-bookworm-slim` (e.g., to `22.23.5`), modifying `agent/readme-notes.md`, bumping sibling repositories (`hull-core`, `hull-quartz`, `hull-slate`), and refreshing workspace-root `.agents/skills`.
- **Persistent state:** existing `.gemini` state is preserved across image rebuilds.
