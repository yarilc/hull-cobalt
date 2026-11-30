# container-launcher Delta

## MODIFIED Requirements

### Requirement: Restricted forwarding and secret controls
Secret values SHALL NOT appear in wrapper-generated argv or diagnostics. Offline, mirror and provider modes SHALL forward no host proxy or CA variable. Provider mode SHALL forward only the selected policy profile's credential; offline and mirror modes SHALL forward none unless `ANTIGRAVITY_CONTAINER_ENV_VARS` lists it. Unrestricted mode SHALL forward the host proxy variables but no credential unless `ANTIGRAVITY_CONTAINER_ENV_VARS` lists it.

#### Scenario: Restricted forwarding
- **WHEN** offline, mirror or provider mode runs with `HTTPS_PROXY`, `no_proxy`, `SSL_CERT_FILE` and `GEMINI_API_KEY` set on the host
- **THEN** none of the host proxy or CA values reaches the session, offline and mirror forward no key unless `ANTIGRAVITY_CONTAINER_ENV_VARS` lists it, and provider forwards `GEMINI_API_KEY` only with `gemini-api`

#### Scenario: Unrestricted forwarding
- **WHEN** unrestricted mode runs with `HTTPS_PROXY` and `GEMINI_API_KEY` set on the host
- **THEN** the session receives `HTTPS_PROXY`, and receives `GEMINI_API_KEY` only when `ANTIGRAVITY_CONTAINER_ENV_VARS` names it

#### Scenario: Secret values stay out of argv
- **WHEN** a session forwards a dummy `GEMINI_API_KEY`
- **THEN** recorded engine arguments contain the variable name without its value
