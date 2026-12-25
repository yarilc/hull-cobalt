## ADDED Requirements

### Requirement: Restricted sessions disable Go GREASE ECH
Every restricted Antigravity session (`offline`, `mirror` and `provider`, including `--hull-shell`) SHALL set `GODEBUG=tlsechgrease=0` after toolchain and forwarded variables so `agy` connects without TLS GREASE ECH while the trusted proxy keeps rejecting ECH unchanged. Unrestricted sessions SHALL NOT set `GODEBUG`.

#### Scenario: Provider session disables GREASE ECH
- **WHEN** a provider session starts under `google-account` or `gemini-api` (including `--hull-shell`)
- **THEN** the container receives `GODEBUG=tlsechgrease=0`
- **AND** the trusted proxy still rejects TLS ClientHellos carrying ECH or GREASE ECH extensions

#### Scenario: Mirror and offline sessions disable GREASE ECH
- **WHEN** a `mirror` or `offline` session starts
- **THEN** the container receives `GODEBUG=tlsechgrease=0` so tunnel-granted HTTPS connections from `agy` do not send GREASE ECH

#### Scenario: Restricted setting wins over toolchain and forwarded variables
- **WHEN** a restricted session starts with a toolchain setting `GODEBUG` or with `HULL_COBALT_ENV_VARS` listing `GODEBUG`
- **THEN** the session keeps `GODEBUG=tlsechgrease=0`
- **AND** `HULL_COBALT_ENV_VARS` skips `GODEBUG` with a notice naming the variable

#### Scenario: Unrestricted session leaves GODEBUG unset
- **WHEN** an `unrestricted` session starts
- **THEN** the launcher does not set `GODEBUG`
- **AND** listing `GODEBUG` in `HULL_COBALT_ENV_VARS` forwards the caller's value by name
