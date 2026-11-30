# Proposal

## Why

Antigravity currently ships the shared sandbox from `sandbox-ref-36`. Adopting `sandbox-ref-37` brings the read-only dependency mirror and its published fixes to Antigravity, so a restricted session can fetch approved dependencies while keeping the outer network boundary.

## What Changes

- Propagate the byte-for-byte shared delta from `sandbox-ref-36` to `sandbox-ref-37` and update Antigravity's reference manifest. The dry run identifies 33 files to update and 10 to add.
- Add explicit `mirror` mode, approved dependency reads alongside existing provider CONNECT traffic, and the operator's `--container-mirror` workflow on Linux and Windows. Carry the reference's RPM, Maven, PyPI, npm, Cargo and Go support, including the reviewed Rocky 9 and Amazon Linux 2023 profiles and multiple approved route prefixes.
- Align Antigravity's runtime build context, test runner and fixtures with the mirror modules and the tagged transport revision. Update operator documentation and record validation from the working session.
- Keep `provider` as the default, with the existing `google-account` and `gemini-api` profiles and the existing Antigravity state and permission controls. Mirror setup skips provider authentication and requires explicit acknowledgement of upstream request visibility.
- **BREAKING** for stale prepared installations using restricted egress. Refresh setup images and qualification evidence together because the relay, proxy and guard require matching revisions.

## Capabilities

### New Capabilities

- `dependency-mirror` documents protected profiles, approved routes, verified HTTPS upstreams, the read-only loopback service and client integration.

### Modified Capabilities

- `container-launcher` extends restricted environment forwarding and credential controls to mirror mode.
- `container-session` requires current qualification evidence before mirror execution.
- `container-setup` adds the mirror setup choice, disclosure, protected assets, saved preferences, management dispatch and self-contained image build contexts.
- `network-egress` defines the mirror network boundary, shared transport with provider CONNECT, qualification and visibility disclosures.
- `session-container-engine` extends the session network contract to dependency reads from nested containers and builds.
- `toolchain-library` adds optional mirror profile names for schema 2 recipes, including image-only toolchains.
- `windows-launcher` admits mirror sessions and management through the Windows entry into the Podman machine.

## Impact

The shared delta covers `launcher/`, `network/`, `setup/` and the shared tests. Antigravity owns the runtime build inputs, wrapper-specific fixture and runner updates, operator documentation and OpenSpec deltas. Antigravity's `agy` and OpenSpec version pins stay at 1.5.3 and 2.0.0. Operators validate and close the adoption in the working session, then run host-specific verification on WSL, native Linux and Windows after closure.
