# Proposal

## Why

On `sandbox-ref-56`, Antigravity setup with host CA import enabled failed at the confined qualification probe on the SELinux-enforcing Apple Silicon Podman Machine. The operator passed the same smoke test with standard CA trust, and the reference wrapper passed with host CA import enabled after the fix shipped in `sandbox-ref-57`.

## What Changes

- Adopt the two shared files changed in `sandbox-ref-57` and update Antigravity's reference manifest to `f09d90b3e4d3a397a811429db69a77bbf476b805`.
- Use the selected CA bundle's bytes from a private, labeled, read-only copy during confined qualification on SELinux. Bind the probe's digest to the qualification identity and remove the staged copy when the probe exits.
- Update the current reference documentation and record the Antigravity qualification checks. Track the macOS rerun with imported host CAs as post-closure verification.

## Capabilities

### New Capabilities

### Modified Capabilities

- `host-ca-trust` covers private CA bundle staging and digest verification for restricted qualification on SELinux.

## Impact

The adoption updates `network/qualification_records.py`, its shared tests, the reference manifest, and Antigravity documentation. It affects restricted setup and managed qualification with host CA trust enabled on SELinux, including the Antigravity `google-account` and `gemini-api` provider profiles.
