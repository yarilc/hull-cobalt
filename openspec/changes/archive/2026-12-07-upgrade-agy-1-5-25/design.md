# Design

## Context

See `proposal.md` for motivation and scope.

`hull-cobalt` installs the official Google Antigravity CLI (`agy`) as a native Go binary inside `Containerfile` from architecture-specific HTTPS archives pinned by URL and SHA-512 checksum. `tests/test_image_pins.py` enforces that:
- `AGY_VERSION` matches the version embedded in both `AGY_URL_AMD64` and `AGY_URL_ARM64`;
- both `AGY_SHA512_AMD64` and `AGY_SHA512_ARM64` are 128-hex-character SHA-512 digests used with `sha512sum --check`;
- `AGY_VERSION` equals the leading version token in `agent/policies/default.json` `tested.cli`.

Verification performed on 2026-12-07 against the official release manifests (`https://antigravity-cli-auto-updater-974169037036.us-central1.run.app/manifests/linux_amd64.json` and `linux_arm64.json`) and both downloaded archives:
- **Version:** `1.5.25` (build `1.5.25-4542227695927296`)
- **`amd64`:** `https://storage.googleapis.com/antigravity-public/antigravity-cli/1.5.25-4542227695927296/linux-x64/cli_linux_x64.tar.gz` — SHA-512 `b14aeb6be86ba4111ed327e18c6b7b624bb17d34dbf9d72b9e3abb77af7caf1108a45fe6f480764f1e95adeb684bc4112642bc0ce4d5a7637a6eef74edf85e0a` (verified download match; archive member `['antigravity']`)
- **`arm64`:** `https://storage.googleapis.com/antigravity-public/antigravity-cli/1.5.25-4542227695927296/linux-arm/cli_linux_arm64.tar.gz` — SHA-512 `dc0b974affde9623b159eec34d72fd48f0d220538a7fa60c68ff78615e65b732a3e02069f0c46c3c7d25493a19f9a6da6fe60dd71d35dc3eb1dc5718b747d446` (verified download match; archive member `['antigravity']`; `./antigravity --version` outputs `1.5.25`)
- **Static binary parity (`1.5.3` vs `1.5.25`):**
  - `AGY_CLI_DISABLE_AUTO_UPDATE` remains present in `1.5.25`.
  - All 7 `google-account` endpoints (`oauth2.googleapis.com`, `cloudcode-pa.googleapis.com`, `daily-cloudcode-pa.googleapis.com`, `www.googleapis.com`, `aicode.googleapis.com`, `www.gstatic.com`, `play.googleapis.com`) and `generativelanguage.googleapis.com` (`gemini-api`) remain present.
  - Additional Google API strings appearing in `1.5.25` (`gmail.googleapis.com`, `drive.googleapis.com`, `calendar.googleapis.com`, `bigquery.googleapis.com`, etc.) belong to optional Google Workspace/Cloud integrations and are intentionally excluded from the default egress profiles.

## Goals / Non-Goals

**Goals:**
- Pin `agy` `1.5.25` in `Containerfile` with verified `amd64` and `arm64` URLs and SHA-512 digests.
- Keep `agent/policies/default.json` aligned with `AGY_VERSION=1.5.25` while preserving the least-privilege destination lists.
- Eliminate the hardcoded `'1.5.3'` version assertion in `tests/test_network_runtime.py` so future CLI upgrades stay DRY with `Containerfile` (matching `tests/test_setup_runtime.py`).
- Keep documentation (`docs/network-contract.md`, `CHANGELOG.md`, `docs/validation.md`) and `openspec/specs/network-egress/spec.md` accurate and transparent about static vs. live authenticated testing.

**Non-Goals:**
- Expanding `agent/policies/default.json` or `agent/profile.json` with unmeasured Google Workspace/Cloud connector hosts.
- Modifying `container-entrypoint.sh`, `agent/launcher.sh`, `README.md` templates, or any shared `hull-core` files.

## Decisions

### 1. Keep egress destinations unchanged and bump policy metadata (`revision` and `tested.cli`)
Static binary comparison shows all 7 `google-account` hosts and `generativelanguage.googleapis.com` are unchanged in `1.5.25`, while newly visible Google Workspace API strings are optional connectors. Keeping the destination sets identical avoids widening network exposure without operator-observed necessity, while updating `revision` to `antigravity-2026-12-07-v1`, `source_date` to `2026-12-07`, and `tested.cli` to `1.5.25 (...)` satisfies `tests/test_image_pins.py` and signals setup to refresh the protected policy copy.

*Alternative considered:* Pre-emptively allowing newly referenced Workspace/Cloud API hosts. Rejected because it violates least-privilege egress and `network-egress` requires operator measurement before adding hosts.

### 2. Read `AGY_VERSION` dynamically in `tests/test_network_runtime.py`
`tests/test_setup_runtime.py` already parses `AGY_VERSION` from `Containerfile`, whereas `tests/test_network_runtime.py:450` hardcoded `'1.5.3'`. Parsing `AGY_VERSION` from `Containerfile` in `tests/test_network_runtime.py` preserves the exact runtime version verification while removing duplicate hardcoded version literals.

### 3. Keep `agent/profile.json` and `README.md` unchanged
Neither `agent/profile.json` nor `README.md` embeds the numeric `1.5.3` version string, and the host allowlists did not change, so `render_docs.py --check` stays clean with zero template or README churn.

## Risks / Trade-offs

- **[Runtime endpoint delta in 1.5.25 during live authenticated sessions]** Static inspection confirms the existing endpoints are still compiled in, but a live authenticated `google-account` session on `1.5.25` could theoretically touch a new required host. -> **Mitigation:** Record `1.5.25` as statically verified in `agent/policies/default.json` and `docs/network-contract.md`, and note live operator smoke testing on the host after rebuilding `localhost/hull-cobalt:latest` as the final verification step before archiving.
- **[Stale image and policy revision on existing installations]** Changing `Containerfile` and `agent/policies/default.json` invalidates existing local `hull-cobalt` images and installed policy copies. -> **Mitigation:** Expected maintenance behavior; rebuild with `HULL_COBALT_MAINTENANCE=1 ./hull-cobalt.sh --hull-build` and re-run `./hull-cobalt.sh --hull-setup` on the host.

## Migration Plan

1. Update `Containerfile` (`AGY_VERSION`, `AGY_URL_AMD64`, `AGY_SHA512_AMD64`, `AGY_URL_ARM64`, `AGY_SHA512_ARM64`, and manifest date comment).
2. Update `agent/policies/default.json` (`revision`, `source_date`, `tested.cli`, `tested.authentication`).
3. Update `tests/test_network_runtime.py` to derive expected version from `Containerfile`.
4. Update `docs/network-contract.md`, `CHANGELOG.md`, and `docs/validation.md`.
5. Run credential-free test suites (`tests.test_image_pins`, `tests.test_network_policy`, `tests.test_alignment`, `tests.test_reference_copy`, `tests.test_agent_profile`, `render_docs.py --check`).
6. On the host (local Podman Unix socket), rebuild `hull-cobalt` under `HULL_COBALT_MAINTENANCE=1`, run `./hull-cobalt.sh --hull-setup`, and verify live `agy --version` (`1.5.25`) + an authenticated smoke session.
7. **Rollback:** Revert `Containerfile` and `agent/policies/default.json` back to `1.5.3` and rebuild under `HULL_COBALT_MAINTENANCE=1`.
