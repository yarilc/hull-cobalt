# Proposal

## Why

Antigravity still uses `sandbox-ref-38`. Adopting `sandbox-ref-54` brings it onto the release already adopted by Claude and Codex and gives it the same shared macOS, arm64, and SELinux support.

## What Changes

- Adopt `sandbox-ref-54` at commit `c712cd3b3eff0175f8ba767ebc940c52bdeb98f2` through the reference propagation tool. Update the manifest and the thin Bash entry for Darwin dispatch.
- Adopt the architecture-bound guard, SELinux preparation and qualification, and the launcher retry when a reserved container name becomes free before ownership can be established.
- **BREAKING** Bundled toolchain and dependency mirror catalogs are removed. Document the reviewed standalone recipes and operator-managed mirror profiles used in their place.
- Render the README and six user guides. Preserve Antigravity's authentication, keyring, permissions, native sandbox, image maintenance, and operator guidance in the rendered guides, existing contracts, or Antigravity notes.
- Move to the wrapper adoption checklist and keep Antigravity-specific runtime coverage. Record Antigravity's adoption and measured evidence in its local parity row. The separately scoped reference change `refresh-wrapper-parity-ref-54` updates the central table after this adoption.

## Capabilities

### New Capabilities

- `macos-launcher` covers the managed Antigravity command and the Apple Silicon Podman Machine entry.

### Modified Capabilities

- `container-isolation` covers SELinux launch inputs and hardening guidance.
- `container-launcher` covers retrying a released container name.
- `container-session` updates first-run and migration guidance for the rendered documentation.
- `container-setup` covers confined guard compilation, SELinux labels, and mode-specific preparation.
- `dependency-mirror` covers operator-installed profiles and preserved RPM signature checks.
- `host-ca-trust` covers staging and binding the selected CA bundle.
- `network-egress` covers native guard identity, SELinux qualification, proxy readiness diagnostics, and evidence for Apple Silicon.
- `runtime-image` locates Antigravity's image pin maintenance instructions in the rendered notes.
- `session-container-engine` covers nested SELinux labeling and operator guidance.
- `shared-launcher` covers Darwin dispatch and the reference and wrapper test responsibilities.
- `toolchain-library` covers SELinux labels, archive downloads, operator recipes, and the removal of the release catalog.
- `workspace-mounts` locates worktree scope and limitations in the rendered security guide.

## Impact

The adoption affects Antigravity's shared copies, Bash entry, manifest, user guides, runner, runtime tests, and OpenSpec requirements. It uses the current pinned Antigravity image recipe and provider policies. The Apple Silicon scope is a Linux guest on Podman Machine with usable Landlock and local qualification. Raspberry Pi qualification and a Landlock-free guard are outside this adoption.
