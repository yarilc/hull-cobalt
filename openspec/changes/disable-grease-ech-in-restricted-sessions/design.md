# Design

## Context

See `proposal.md` for motivation and observed failure diagnostics (`tls-ech` on `www.googleapis.com`, `daily-cloudcode-pa.googleapis.com` and `play.googleapis.com` with `agy` 1.6.1).

The shared launcher core `launcher/core.sh` sources `agent/launcher.sh` and applies container environment variables in Podman's last-wins order:

1. toolchain variables (`toolchain_env`);
2. core forwarding, `agent_environment`, and `HULL_COBALT_ENV_VARS`;
3. core-set variables (`HOME`, `EDITOR`, CA paths, etc.);
4. `AGENT_SESSION_ENV` (all modes);
5. `AGENT_RESTRICTED_ENV` (`offline`, `mirror`, `provider`);
6. `AGENT_PROVIDER_ENV` (`provider` only).

In `launcher/core.sh`, `reserved_name()` treats names from **both** `AGENT_RESTRICTED_ENV` and `AGENT_PROVIDER_ENV` as reserved in all restricted modes (`offline`, `mirror`, `provider`), skipping them with a notice if listed in `HULL_COBALT_ENV_VARS`.

The trusted proxy (`network/tls_client_hello.py`, shared from `hull-core`) inspects plaintext initial and retried TLS ClientHellos before forwarding bytes upstream and rejects `0xfe0d` (RFC 9849 ECH / GREASE ECH) plus retired draft codes with `tls-ech`. The runtime image (`Containerfile`) and `container-entrypoint.sh` are bypassed when a session runs `--hull-shell` (used both by operators and by `tests/test_network_runtime.py::test_actual_agy_tool_with_synthetic_gemini_api`).

## Goals / Non-Goals

**Goals:**

- Restore `agy` 1.6.1 TLS connectivity in `hull-cobalt` restricted sessions (`provider` and `mirror` tunnel grants, including `--hull-shell`) with zero relaxation of the trusted proxy's ECH rejection.
- Keep the fix confined to `hull-cobalt` with no shared-file edits, no `hull-ref-*` cycle, no runtime image rebuild and no change to `unrestricted` sessions.
- Verify the environment setting in credential-free wrapper tests and real-proxy runtime tests, and document the compatibility guidance clearly in wrapper-owned docs.

**Non-Goals:**

- Relaxing `network/tls_client_hello.py` to accept or strip extension `0xfe0d`, or introducing TLS interception.
- Changing `hull-core` or sibling wrappers (`hull-opal`, `go-toolchain`, etc.) before another Go 1.28+ runtime actually triggers the issue there.
- Merging arbitrary caller-supplied `GODEBUG` keys in restricted sessions (would require new logic in shared `launcher/core.sh`).
- Modifying files rendered from `hull-core` templates (`README.md`, `docs/setup.md`, `docs/security.md`, `docs/mirrors.md`, `docs/toolchains.md`, `help/*.txt`).

## Decisions

### D1. Configure the client (`GODEBUG=tlsechgrease=0`) rather than relaxing the proxy

`network/tls_client_hello.py` stays completely untouched. By RFC 9849 section 6.2 design, GREASE ECH is cryptographically indistinguishable on the wire from a real ECH outer ClientHello concealing an arbitrary inner SNI, and stripping `0xfe0d` in a non-MITM proxy breaks the TLS 1.3 handshake transcript hash. Disabling GREASE ECH in the Go 1.28 client satisfies `network-egress`'s requirement to use a supported non-ECH client configuration without weakening destination binding.

### D2. Set `AGENT_RESTRICTED_ENV=(GODEBUG=tlsechgrease=0)` in `agent/launcher.sh`

`agent/launcher.sh` declares:

```bash
# agy 1.6.1 (Go 1.28) sends TLS 1.3 GREASE ECH (0xfe0d) by default, which the
# trusted CONNECT proxy rejects with tls-ech. Disable GREASE ECH in restricted
# sessions (provider and mirror tunnel grants); unrestricted sessions keep Go's
# default.
AGENT_RESTRICTED_ENV=(GODEBUG=tlsechgrease=0)
```

Alternatives considered and rejected:

- **`AGENT_PROVIDER_ENV=(GODEBUG=tlsechgrease=0)`:** Because `launcher/core.sh`'s `reserved_name()` reserves both `AGENT_RESTRICTED_ENV` and `AGENT_PROVIDER_ENV` in all restricted modes while only applying `AGENT_PROVIDER_ENV` in `provider`, using `AGENT_PROVIDER_ENV` would leave `GODEBUG` unset in `mirror` mode *and* block `HULL_COBALT_ENV_VARS=GODEBUG` there, breaking `agy` or Go 1.28+ calls over `--hull-acl add --tunnel` grants in `mirror` mode. `AGENT_RESTRICTED_ENV` covers `provider` and `mirror` consistently and is harmless in `offline`.
- **`container-entrypoint.sh`:** Bypassed by `--hull-shell` (breaking `test_actual_agy_tool_with_synthetic_gemini_api` and manual `agy` runs from shell mode), forces a runtime image rebuild, applies to `unrestricted` too, and still propagates `GODEBUG` to child commands spawned by `agy`.
- **`Containerfile` `ENV`:** Forces a runtime image rebuild, applies to `unrestricted` too, and would be overwritten if an operator forwarded `GODEBUG` via `HULL_COBALT_ENV_VARS`.
- **Family-wide in `hull-core` (`network/session.py` / `launcher/core.sh`):** Would alter `GODEBUG` inside non-Go wrapper sessions (potentially affecting Go TLS tests developers run inside those sandboxes) and require a `hull-ref-*` release and six wrapper adoptions before fixing `hull-cobalt`. Can still be revisited later if `hull-opal` or `go-toolchain` moves to Go 1.28+.

### D3. Keep `agent/profile.json` unchanged

`GODEBUG` is not added to `native.protected_env` in `agent/profile.json`. `launcher/core.sh` applies `AGENT_RESTRICTED_ENV` after `toolchain_env` and `HULL_COBALT_ENV_VARS`, so `GODEBUG=tlsechgrease=0` already wins in every restricted session while leaving `unrestricted` sessions and toolchains untouched. `tests/test_alignment.py` checks `AGENT_RESTRICTED_ENV` as a declared array without tying its contents to `agent/profile.json`.

### D4. Verification coverage

- **Synthetic wrapper tests (`tests/test_wrapper.py`):**
  - Assert `GODEBUG` is absent in `unrestricted` mode by default and can be forwarded by name via `HULL_COBALT_ENV_VARS=GODEBUG` without leaking the host value into the command line.
  - Assert `GODEBUG=tlsechgrease=0` is present in `offline`, `mirror` and `provider` (`google-account` and `gemini-api`), including `--hull-shell`.
  - Assert `GODEBUG=tlsechgrease=0` wins over a toolchain setting `GODEBUG` and skips `HULL_COBALT_ENV_VARS=GODEBUG` with the expected notice in restricted modes.
- **Real-proxy runtime tests (`tests/test_network_runtime.py`):**
  - Extend `test_cli_credentials_and_optional_controls_both_state_modes` to assert `test "$GODEBUG" = tlsechgrease=0` across profiles and state modes (with a conflicting host `GODEBUG` ignored).
  - Run `test_actual_agy_tool_with_synthetic_gemini_api` (or record as unavailable if the session lacks the images/engine for 3-container `--network` runs, with host follow-up), which exercises the real `agy` 1.6.1 binary through the real guard, relay and `tls_client_hello.py` proxy.
- **Static & alignment checks:** `tests.test_wrapper`, `tests.test_alignment`, `tests.test_reference_copy`, `tests.test_agent_profile`, `tests.test_image_pins`, `tests.test_release_packaging`, `bash ../hull-core/tools/shellcheck.sh .`, `render_docs.py --check --target . --tag hull-ref-23`, `legacy-names.py .`, `openspec validate --strict`, and `privacy.py check`.

### D5. Wrapper-owned documentation only

Update only `hull-cobalt`'s own documentation (`docs/antigravity.md`, `docs/network-contract.md`, `CHANGELOG.md`, `docs/validation.md`). Specifically:

- `docs/network-contract.md`: update the "Optional traffic and client behavior" section (noting the 1.6.1 Go 1.28 GREASE ECH finding and `GODEBUG=tlsechgrease=0` in restricted sessions) without altering the parity table row unless synced via parity.
- `docs/antigravity.md`: add a brief compatibility note explaining `tls-ech` with Go 1.28 GREASE ECH and why restricted sessions set `GODEBUG=tlsechgrease=0` without weakening proxy enforcement.
- `CHANGELOG.md`: add a `Fixed` entry under `## [Unreleased]`.
- `docs/validation.md`: record all actual checks, unavailable checks with reasons, requalification impact, and host/real-account follow-ups.

## Risks / Trade-offs

- **Child Go processes inside restricted `hull-cobalt` sessions inherit `GODEBUG=tlsechgrease=0`** → Expected and beneficial for any Go 1.28+ tool contacting a tunnel-granted host; if a developer specifically needs default Go TLS GREASE ECH behavior for a local test inside the sandbox, they can override `GODEBUG=tlsechgrease=1` per command (or use `unrestricted`).
- **Operator cannot forward extra `GODEBUG` flags via `HULL_COBALT_ENV_VARS` in restricted modes** → Accepted for simplicity and consistency with `launcher/core.sh`'s reservation contract; callers needing custom `GODEBUG` flags for a command inside the container can still set them inside the session shell, and `unrestricted` stays unaffected.
- **Future Go releases could remove or rename `tlsechgrease`** → `test_actual_agy_tool_with_synthetic_gemini_api` exercises the real pinned `agy` binary against the real `tls_client_hello.py` proxy and will fail on any future `agy` update that re-introduces `0xfe0d`.
- **Other wrappers (`hull-opal`, `go-toolchain`) may hit the same Go 1.28 GREASE ECH rejection later** → Out of scope here; the `hull-cobalt` fix keeps the change minimal and reversible, and can be promoted to `hull-core` if a second product requires it.

## Migration Plan

- No runtime image rebuild, container engine rebuild, policy change or persistent state migration is required.
- Because `agent/launcher.sh` is part of the protected code identity verified by local qualification, existing installations refresh their protected installation (`--hull-setup` or managed update) and requalify before the next restricted launch; managed desktop launches requalify automatically.
- Rollback restores the prior release (or reverts the one-line edit in `agent/launcher.sh`) and requalifies.
