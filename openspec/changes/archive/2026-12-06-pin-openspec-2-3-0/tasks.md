# Tasks

## 1. Registry gate, manifest check, and baseline

- [x] 1.1 On a host with direct network access, run `npm view @fission-ai/openspec time --json | jq 'del(.created,.modified) | to_entries | sort_by(.value) | .[-6:]'` and fetch both official `agy` manifests (`https://antigravity-cli-auto-updater-974169037036.us-central1.run.app/manifests/linux_amd64.json` and `linux_arm64.json`). Confirm OpenSpec `2.3.0` is an exact published non-prerelease version at least 72 hours old and record the live `agy` version/timestamp confirming `agy` stays deferred; pause if the eligible OpenSpec target differs.
- [x] 1.2 Record the current `localhost/hull-cobalt:latest` image ID and reported `agy --version` (`1.5.3`) and `openspec --version` (`2.0.0`), tag the existing image as `localhost/hull-cobalt:previous` for rollback, and run `python3 -m unittest tests.test_image_pins` on the unchanged tree to capture the baseline.

## 2. Pin and pin tests

- [x] 2.1 Set `ARG OPENSPEC_VERSION=2.3.0` in `Containerfile` while keeping `AGY_VERSION=1.5.3`, both `AGY_URL_*` and `AGY_SHA512_*` values, and the `node:22-bookworm-slim` base digest unchanged; update the OpenSpec version-range mutation (`2.0.0` -> `2.3.0`) in `tests/test_image_pins.py`. Verify by running `python3 -m unittest tests.test_image_pins` and confirming all tests pass with every mutation rejected (including `policy_divergence` against unchanged `agent/policies/default.json`).
- [x] 2.2 Run `git grep -nE 'OPENSPEC_VERSION|2\.0\.0' -- ':!docs/validation.md' ':!openspec/changes/archive'` and verify no active pin or pin test still references `2.0.0` as the current OpenSpec version (unrelated test fixtures like `tests/test_dependency_mirror.py` excepted).

## 3. Build, OpenSpec check, and integration suites

- [x] 3.1 Rebuild with `HULL_COBALT_NETWORK=unrestricted HULL_COBALT_MAINTENANCE=1 ./hull-cobalt.sh --hull-build` (adding `HULL_COBALT_TRUST_HOST_CA=1` if on a TLS-intercepting network). Verify the build confirms `agy` `1.5.3` (passing `sha512sum --check --strict`) and `openspec` `2.3.0`, and record the new image ID.
- [x] 3.2 Run the offline OpenSpec `2.3.0` round trip in `--hull-shell` under the guard using project-local scope (temporary directory: `openspec init --scope project --tools none`, `new change`, `validate --all`, `list --json`), then run `agy --version` under the guard. Verify exit 0, `agy` reports `1.5.3`, no network is required, and no skills are written to `/hull-home/.agents/skills/`.
- [x] 3.3 Run the credential-free unit suites and `bash tests/run-runtime.sh` across all applicable modes (`--shared`, `--setup`, `--setup-runtime`, `--qualification`, `--wrapper`, `--guard`, `--network-policy`, `--network`, and default), then requalify. Verify every test passes (or matches documented baseline environment skips).
- [x] 3.4 Run `bash ../hull-core/tools/shellcheck.sh .` (if pinned image is available; otherwise `bash -n`), `python3 -I ../hull-core/tools/legacy-names.py .`, and `git diff --check`. Verify zero new findings.

## 4. Record and change validation

- [x] 4.1 Add a dated entry to `docs/validation.md` recording the 72-hour rule, OpenSpec `2.3.0` npm UTC timestamp, the observed live `agy` manifest version and why `agy` stays at `1.5.3` (age rule and reported `VALIDATION_REQUIRED` / `SUBSCRIPTION_REQUIRED` auth loops on `1.5.23`–`1.5.25`), old/new image IDs, unchanged base digest, offline OpenSpec round trip, suite results, and the OpenSpec `2.1+` `--scope project` caveat in shared-state mode. Add a matching entry to `CHANGELOG.md` under Unreleased. Verify `git diff` touches only the scoped files (`Containerfile`, `tests/test_image_pins.py`, `docs/validation.md`, `CHANGELOG.md`).
- [x] 4.2 Run `openspec validate pin-openspec-2-3-0 --strict` and verify exit 0 with zero errors before committing on `main`.

## Workflow follow-up

- Push `main` and rerun `--hull-setup` (or `--hull-qualify` for manual protected installations) on each host because the runtime image identity changed.
- Archive the change with `/openspec-archive-change` for `pin-openspec-2-3-0` (no specs to sync).
- Track updating `agy` beyond `1.5.3` in a dedicated change once an official manifest passes the 72-hour rule and clears an operator authenticated check (that change will require a `network-egress` spec delta because `openspec/specs/network-egress/spec.md` names `agy` `1.5.3`).
