# Proposal

## Why

The workspace change `rename-to-hull` renames the launcher family to hull, and `hull-core` released the renamed shared components as `hull-ref-1`. This wrapper, which runs Google Antigravity, becomes `hull-cobalt`. It adopts that release and renames its own identity in the same change.

## What Changes

- Adopt `hull-ref-1` from `sandbox-ref-58` through `tools/propagate.py`: the shared files, the manifest (`hull-ref-1`, sibling `hull-core`), the rendered README and guides, and the parity cells.
- **BREAKING** Rename the wrapper's own identity:
  - entry scripts `hull-cobalt.sh` and `hull-cobalt.ps1`, command `hull-cobalt`;
  - prefix `HULL_COBALT`, labels `io.hull-cobalt`;
  - images `localhost/hull-cobalt`, `-egress`, `-guard-toolchain` and `-engine`, and state `hull-cobalt-egress`;
  - session home `/hull-home`;
  - `HULL_COBALT_YOLO` and `HULL_COBALT_CONFIG_DIR`, which replace `ANTIGRAVITY_YOLO` and `ANTIGRAVITY_CONTAINER_CONFIG_DIR`;
  - `identifiers` lead with `hull-cobalt` and `hull_cobalt`.
- Declare the harness (`Google Antigravity`, vendor `Google`) in the profile. The README renders the product title and the non-affiliation notice from it.
- Keep the Google Antigravity names that working with the harness requires: the `agy` command, `.gemini`, `AGY_*`, `ANTIGRAVITY_*`, `GEMINI_*` and `GOOGLE_API_KEY` variables, and the policy profiles and hosts.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

The renamed names in 107 requirements of these capabilities: `agent-authentication`, `container-isolation`, `container-launcher`, `container-session`, `container-setup`, `dependency-mirror`, `host-ca-trust`, `macos-launcher`, `network-egress`, `runtime-image`, `session-container-engine`, `shared-launcher`, `toolchain-library`, `windows-installation`, `windows-launcher`, `workspace-mounts`.

## Impact

Profile, agent launcher part, entry scripts, `Containerfile`, docs, `AGENTS.md`, per-wrapper tests and specs. Existing installations, images and state under the old name stay untouched; the operator sets up `hull-cobalt` afresh.
