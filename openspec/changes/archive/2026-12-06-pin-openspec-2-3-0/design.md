# Design

## Context

See `proposal.md` (Why) for motivation and the 72-hour soak selection.

`agent/readme-notes.md` ("Updating pinned image inputs") governs updates in `hull-cobalt`. Only `OPENSPEC_VERSION` changes here; `AGY_VERSION`, both `AGY_URL_*` and `AGY_SHA512_*` values, and `agent/policies/default.json` (`tested.cli` = `1.5.3`, revision `antigravity-2026-11-11-v2`) stay unchanged so `tests/test_image_pins.py` remains satisfied without re-measuring Google hosts.

`openspec/specs/network-egress/spec.md` explicitly scopes `Measured Google account hosts` and `Profile-scoped telemetry exception` to `agy` `1.5.3`. Because `agy` does not move, those requirements stay accurate as written.

Because this change was planned inside a restricted session without direct network access to npm or the Google Cloud Run updater endpoint, both the `@fission-ai/openspec` publish timestamp and the live `agy` manifests must be confirmed from the host before applying the change.

## Goals / Non-Goals

**Goals:**
- Verify the exact UTC npm publish timestamp of `@fission-ai/openspec@2.3.0` and inspect the live `linux_amd64.json` and `linux_arm64.json` `agy` manifests on the host to confirm `agy` still fails the 72-hour rule.
- Pin `OPENSPEC_VERSION=2.3.0` in `Containerfile` while leaving every `AGY_*` pin and the `node:22-bookworm-slim` base digest unchanged.
- Verify the rebuilt image reports `agy` `1.5.3` and `openspec` `2.3.0`, passes the offline OpenSpec round trip (with project-local scope), and passes the credential-free and runtime suites under the guard.

**Non-Goals:**
- Updating `agy` from `1.5.3` to `1.5.25` (or sourcing older unindexed `1.5.22`/`1.5.23` checksums from third-party package repositories).
- Updating `node:22-bookworm-slim` (including `22.23.5` or aligning the multi-platform index digest from `hull-core`).
- Modifying `agent/policies/default.json`, `agent/launcher.sh`, `container-entrypoint.sh`, `agent/readme-notes.md`, `docs/network-contract.md`, or any shared file tracked by `tests/test_reference_copy.py`.
- Adding a `network-egress` spec delta (only required when `agy` itself moves).

## Decisions

- **Keep `agy` pinned at `1.5.3`.**
  - *Choice:* Leave `AGY_VERSION=1.5.3` and its recorded `amd64`/`arm64` URLs and SHA-512 digests unchanged.
  - *Rationale:* The official manifest endpoint exposes only the latest build (`1.5.25`, released 2026-12-05, `< 72h` old), and `1.5.23`–`1.5.25` also carry user-reported `VALIDATION_REQUIRED` / `SUBSCRIPTION_REQUIRED` authentication loops. Deferring `agy` follows the exact precedent of `2026-11-18-pin-openspec-2-0-0`.
  - *Alternatives rejected:* (a) Granting a 72-hour exception for `1.5.25` before it stabilizes; (b) copying build IDs and SHA-512 hashes for `1.5.22`/`1.5.23` from unofficial third-party mirrors (e.g., AUR), which weakens provenance guarantees.
- **Host-side registry and manifest check before editing.**
  - *Choice:* Query `npm view @fission-ai/openspec time --json` and both official `agy` manifest JSON files on the host first.
  - *Rationale:* Confirms exact UTC publish time for OpenSpec `2.3.0` and records the live `agy` manifest version observed on the implementation date inside `docs/validation.md`. If an `agy` release unexpectedly satisfies the 72-hour rule, keep it separate from this change unless the user chooses to open a dedicated `agy` bump change.
- **No spec delta (`skip_specs: true`).**
  - *Choice:* Skip `specs/` for this change.
  - *Rationale:* Only the recorded OpenSpec package version moves; no spec-level requirement changes, and `network-egress` references to `agy` `1.5.3` remain truthful.
- **Project-local OpenSpec offline round trip.**
  - *Choice:* Run the offline OpenSpec round trip inside `--hull-shell` under the guard using project-local scope (`--scope project` / `--tools none`) instead of global `~/.agents/skills/`.
  - *Rationale:* In shared-state mode `/hull-home` is an ephemeral 512 MiB tmpfs (`agent/profile.json` persists only `.gemini`).

## Risks / Trade-offs

- [OpenSpec `2.3.0` changes global `node_modules` alongside `agy`] -> `agy` is a standalone native Go binary at `/usr/local/bin/agy`, independent of Node modules; the build version check, guard check, and runtime suite confirm `agy` `1.5.3` is unaffected.
- [Rebuilding the OpenSpec layer invalidates the subsequent `agy` download layer] -> `Containerfile` re-downloads the recorded `1.5.3-6604829099950080` tarball and verifies its SHA-512 with `--strict`. If Google ever removed the `1.5.3` tarball from GCS, the build would fail closed before tagging a new image (preserving the prior image if tagged `localhost/hull-cobalt:previous` beforehand).
- [Users run `openspec init` without `--scope project` in shared-state mode] -> Skills written to `/hull-home/.agents/skills/` vanish on container exit; recorded in `docs/validation.md` (`agent/readme-notes.md` stays untouched in this pure bump).
- [`agy` remains further behind upstream (`1.5.3` vs `1.5.25`)] -> Accepted until a live official manifest passes the 72-hour soak window and clears an operator authenticated check in a dedicated follow-up change.

## Migration Plan

1. Tag the existing image as `localhost/hull-cobalt:previous` before rebuilding (protects rollback if GCS artifact fetch or tests fail).
2. Confirm the OpenSpec `2.3.0` npm timestamp and record the live `agy` manifests on the host; run the baseline pin tests.
3. Update `OPENSPEC_VERSION` in `Containerfile` and the mutation test in `tests/test_image_pins.py`; rebuild with `HULL_COBALT_NETWORK=unrestricted HULL_COBALT_MAINTENANCE=1 ./hull-cobalt.sh --hull-build`.
4. Run the offline OpenSpec round trip, `agy --version` under the guard, and the credential-free and runtime suites; record results in `docs/validation.md` and `CHANGELOG.md`.
5. Commit and push `main`, then rerun `--hull-setup` (or `--hull-qualify`) on each host.
6. **Rollback:** restore `localhost/hull-cobalt:previous` or revert the single-line `OPENSPEC_VERSION` change and test literal, then rebuild and rerun `--hull-setup`.
