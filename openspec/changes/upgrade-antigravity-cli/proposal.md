# Proposal

## Why

`hull-cobalt` pins Antigravity CLI 1.5.25. Upstream has published newer Linux releases that can be taken once the admission and provider compatibility evidence is current.

## What Changes

- Move Antigravity CLI from `1.5.25` to the newest admitted 1.5.x or 1.6.x release; 1.5.32 is the reviewed fallback, subject to the update admission policy.
- Update `AGY_VERSION`, per-architecture URLs and SHA-512 values in `Containerfile`. Bind the selected CLI, evidence and revision to `agent/policies/default.json` and refresh the wrapper's current notes, changelog and parity record.
- Link the wrapper's existing pinned-input procedure to the family admission policy.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `network-egress` — Tie the Google account inventory to the admitted CLI and record the evidence for that version while preserving the explicit hosts and telemetry exception.

## Impact

- Affected repository — `hull-cobalt`. The wrapper owns its CLI inputs, provider policy and evidence. The existing narrower traffic policy covers `google-account` and `gemini-api`. Upgrading the CLI also changes the build and qualification identity.
- On an authorized operator host, perform the maintenance rebuild and setup or qualification as applicable, and record authenticated and interactive behavior separately. Sync the wrapper-owned parity row using the family procedure.
