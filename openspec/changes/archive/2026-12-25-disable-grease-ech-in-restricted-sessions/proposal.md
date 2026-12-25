# Proposal

## Why

Antigravity CLI 1.6.1 is compiled with Go 1.28 (`go1.28-20261211-RC00`), which sends a TLS 1.3 GREASE Encrypted Client Hello (ECH, extension `0xfe0d`, RFC 9849 section 6.2) by default. The trusted egress proxy strictly rejects `0xfe0d` with `tls-ech` because a passive non-intercepting proxy cannot distinguish GREASE ECH from real ECH hiding another server name, causing `hull-cobalt` provider sessions to fail during startup eligibility checks (`EOF` on `daily-cloudcode-pa.googleapis.com`, `www.googleapis.com` and `play.googleapis.com`).

## What Changes

- Set `GODEBUG=tlsechgrease=0` in `hull-cobalt`'s restricted session environment (`AGENT_RESTRICTED_ENV` in `agent/launcher.sh`) so `agy` runs in a supported non-ECH TLS configuration in `offline`, `mirror` (including project tunnel grants) and `provider` modes, including `--hull-shell` invocations, while leaving `unrestricted` sessions and the proxy's `tls-ech` enforcement unchanged.
- Extend `hull-cobalt`'s wrapper unit tests and network runtime tests to verify that `GODEBUG=tlsechgrease=0` is applied in restricted modes, wins over toolchain and forwarded variables, and is absent in `unrestricted` mode.
- Document the Go 1.28 GREASE ECH / `tls-ech` compatibility behavior and the `GODEBUG=tlsechgrease=0` setting in `docs/antigravity.md`, `docs/network-contract.md`, `CHANGELOG.md` and `docs/validation.md`.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `agent-authentication`: add a requirement specifying that restricted Antigravity sessions disable Go's GREASE ECH via `GODEBUG=tlsechgrease=0` (winning over toolchain and forwarded variables), while unrestricted sessions do not set it and the trusted proxy keeps rejecting ECH unchanged.

No reference-shared product capability (`network-egress`, `shared-launcher`, `runtime-image`) changes; the proxy's mandatory TLS server-name binding and ECH/GREASE rejection remain intact.

## Impact

- `agent/launcher.sh`: sets `AGENT_RESTRICTED_ENV=(GODEBUG=tlsechgrease=0)` without modifying `launcher/core.sh`, `agent/profile.json`, `Containerfile`, `container-entrypoint.sh` or any shared `hull-core` file.
- `tests/test_wrapper.py` and `tests/test_network_runtime.py`: verify restricted-only `GODEBUG=tlsechgrease=0` delivery, precedence over toolchain and `HULL_COBALT_ENV_VARS`, and end-to-end `agy` 1.6.1 TLS compatibility through the real proxy.
- `docs/antigravity.md`, `docs/network-contract.md`, `CHANGELOG.md` and `docs/validation.md`: record the compatibility guidance, user-visible fix and verification evidence. Rendered guides generated from `hull-core` templates stay unchanged.
- Existing installations require no runtime image rebuild, state migration or policy change; updating the protected installation and requalifying suffices because `agent/launcher.sh` is part of the local qualification code identity.
