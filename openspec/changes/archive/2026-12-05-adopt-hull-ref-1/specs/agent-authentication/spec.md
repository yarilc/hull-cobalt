# Spec Delta

## MODIFIED Requirements

### Requirement: Desktop independent account login
The container SHALL support Google's remote authentication flow with a URL and manual code. It SHALL start no D-Bus session, Secret Service or keyring, in any network mode, so that `agy` uses its file token storage. It SHALL avoid dependencies on the host browser, bus and keyring, and SHALL add no port, host-network or Unix-socket exception for sign-in. Advanced setup SHALL be able to start this sign-in through the installed wrapper, and basic setup SHALL name the command that starts it.

#### Scenario: First interactive login
- **WHEN** a user starts the CLI with empty state in a terminal without a host display or desktop services
- **THEN** they receive a URL usable in an external browser and can complete login by entering the code in the terminal

#### Scenario: No bus or keyring in the session
- **WHEN** an account session starts in any mode
- **THEN** no D-Bus or keyring process runs, `DBUS_SESSION_BUS_ADDRESS` is unset, and no keyring passphrase is requested

#### Scenario: Sign-in in provider mode
- **WHEN** a user signs in under the `google-account` profile in provider mode
- **THEN** token exchange reaches only the profile's hosts through the relay, and the browser step stays on the host

#### Scenario: Sign-in started from setup
- **WHEN** the operator selects the `account` method in `--hull-advanced-setup` and accepts the sign-in offer
- **THEN** the installed wrapper starts `agy` interactively with the saved mode and policies, and the operator completes the URL and code flow there
- **AND** the tokens are stored in the selected state as for any other interactive sign-in

#### Scenario: Sign-in after basic setup
- **WHEN** `--hull-setup` completes with the `account` method
- **THEN** it starts no `agy` session and names the command that opens `agy` for sign-in: the managed command, the Mac command or `hull-cobalt.ps1`
- **AND** the first interactive session started with that command offers the URL and code flow unless the selected state already holds a sign-in

#### Scenario: Sign-in from the Windows entry
- **WHEN** a user starts `hull-cobalt.ps1` from a project folder on a Windows drive, with no sign-in in the selected state of the Podman machine
- **THEN** `agy` shows the sign-in URL in the PowerShell window, the user opens it in a Windows browser and enters the code in that window
- **AND** the tokens are stored in the selected state in the machine distribution, separate from any Antigravity or Gemini state on Windows, and a later session from Windows reuses them

### Requirement: Explicit API key forwarding
The wrapper SHALL forward `GEMINI_API_KEY` only if present in the caller's environment, without reading it from host files or printing its value: in provider mode only with the `gemini-api` profile, and in offline or unrestricted mode only when `HULL_COBALT_ENV_VARS` lists it. It SHALL document the native `modelProvider: gemini` selection in dedicated configuration and SHALL NOT change it implicitly.

#### Scenario: API key configured
- **WHEN** `modelProvider` is `gemini`, the caller exports `GEMINI_API_KEY`, and the mode is provider with `gemini-api`, or unrestricted with `HULL_COBALT_ENV_VARS=GEMINI_API_KEY`
- **THEN** the CLI receives the key and uses the native provider without starting account login

#### Scenario: Incomplete native configuration
- **WHEN** `modelProvider: gemini` is selected but the key is missing
- **THEN** native CLI diagnostics remain visible without falling back to host credentials or printing secrets

#### Scenario: Key withheld by mode
- **WHEN** the caller exports `GEMINI_API_KEY` in provider mode with `google-account` (also when `HULL_COBALT_ENV_VARS` lists it), or in offline or unrestricted mode without listing it
- **THEN** the key does not reach the container
