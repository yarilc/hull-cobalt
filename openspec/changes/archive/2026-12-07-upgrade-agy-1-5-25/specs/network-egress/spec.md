# Spec Delta

## MODIFIED Requirements

### Requirement: Measured Google account hosts
For `agy` 1.5.25, `google-account` SHALL allow exactly these hosts on port 443:
- `oauth2.googleapis.com`;
- `cloudcode-pa.googleapis.com`;
- `daily-cloudcode-pa.googleapis.com`, the CLI's default Cloud Code endpoint;
- `www.googleapis.com`;
- `aicode.googleapis.com`;
- `www.gstatic.com`;
- `play.googleapis.com`.

They were measured by static inventory on 1.5.25 and operator-run authenticated sessions. The auto-updater and the sandbox Cloud Code variants SHALL stay denied in every profile.

#### Scenario: Account eligibility check reaches its hosts
- **WHEN** a signed-in `agy` 1.5.25 session under `google-account` runs its eligibility check (`loadCodeAssist` and user information)
- **THEN** the proxy admits the connections to the measured account hosts, and the TLS destination binding applies as for the other allowed hosts

#### Scenario: Unmeasured endpoint variants stay denied
- **WHEN** a `google-account` session connects to `autopush-cloudcode-pa.sandbox.googleapis.com`, `preprod-daily-cloudcode-pa.sandbox.googleapis.com` or the auto-updater
- **THEN** the proxy denies it, and the sanitized diagnostics name the host as `policy-denied`

### Requirement: Profile-scoped telemetry exception
A telemetry host MAY be allowed only in a base profile whose operator-run authenticated session measured it together with that profile's required hosts. It SHALL be disclosed as telemetry, and other profiles SHALL keep denying it. On `agy` 1.5.25 the exception applies only to `play.googleapis.com` under `google-account`.

#### Scenario: Telemetry follows the profile
- **WHEN** `agy` 1.5.25 sends telemetry to `play.googleapis.com`
- **THEN** it is admitted under `google-account` and denied under `gemini-api`
- **AND** provider help, README and the network contract state that account-mode telemetry reaches Google
