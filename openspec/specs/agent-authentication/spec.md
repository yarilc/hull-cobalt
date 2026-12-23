# agent-authentication Specification

## Purpose

Make Antigravity CLI login usable in a container without a host desktop, keeping credentials only in the dedicated application state area.

## Requirements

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

### Requirement: Persistent credentials and logout
The container SHALL retain `agy` account tokens and authentication profiles as files in the selected persistent state with access limited to the user. Documentation SHALL state that these files are protected only by Unix permissions, not by a passphrase, and SHALL respect the CLI's native logout behavior. Keyring files from earlier versions SHALL be left in place, unused, with removal guidance.

#### Scenario: Login reused after restart
- **WHEN** login has completed and the container is removed and restarted with the same state area, in the same or another network mode
- **THEN** the CLI reuses the session while valid, refreshing its token when needed, without accessing external host credentials

#### Scenario: Logout
- **WHEN** the user runs `/logout` in the CLI authenticated with an account
- **THEN** the session is removed according to Google behavior and does not become authenticated again on restart through automatic host imports

#### Scenario: Earlier keyring sign-in
- **WHEN** a user who signed in through the removed keyring starts a session
- **THEN** `agy` asks for a new sign-in, and the old keyring files are not read, changed or deleted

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

### Requirement: Antigravity tools under the outer boundary
The `agy` TUI, its headless mode, tools, language server, subagents and its Bubblewrap terminal sandbox SHALL run under the guard, with or without `HULL_COBALT_YOLO`. Their communication SHALL be limited to own-loopback TCP, pipes and connected socket pairs. A component needing a named Unix socket, a D-Bus bus, a host service or an unapproved endpoint SHALL fail with documented guidance; the guard SHALL NOT be weakened for it.

#### Scenario: Interactive session in a restricted mode
- **WHEN** the `agy` TUI starts in a PTY in offline or provider mode and quits
- **THEN** the interface renders and exits cleanly

#### Scenario: Native terminal sandbox under the guard
- **WHEN** `agy` runs a command through its Bubblewrap terminal sandbox in a restricted mode
- **THEN** the command either runs with both outer enforcement layers still active, or the sandbox fails and the outcome is documented
- **AND** no capability, namespace permission or seccomp relaxation is added

#### Scenario: Component needs an unavailable transport
- **WHEN** an extension, MCP server, remote connector, plugin install or tool requires a named Unix socket, a host service or an unapproved remote host
- **THEN** that component fails while the session and its outer restrictions stay unchanged
- **AND** the README and the validation record name the affected workflows

### Requirement: Separate Google account and Gemini API profiles
Provider mode SHALL require a named protected profile that describes the upstream service rather than the model brand. The base profiles SHALL be:
- `google-account`, allowing only the account hosts that `agy` uses after sign-in, each on port 443;
- `gemini-api`, allowing `generativelanguage.googleapis.com:443`.

Hosts SHALL be measured on the pinned `agy` version. Wildcards such as `*.googleapis.com` or `*.google.com`, and shared cloud storage, SHALL NOT be used.

#### Scenario: API profile
- **WHEN** `gemini-api` is selected
- **THEN** only `generativelanguage.googleapis.com:443` is reachable, and the account hosts, telemetry, update checks and unrelated feature hosts are denied

#### Scenario: Account profile
- **WHEN** `google-account` is selected
- **THEN** only its measured hosts are reachable, and `generativelanguage.googleapis.com`, update hosts and the sandbox Cloud Code variants are denied

#### Scenario: Profile inventory is dated
- **WHEN** a profile is shipped
- **THEN** the policy records the `agy` version, the source documentation date and the measured hosts

#### Scenario: Credential follows the profile
- **WHEN** a provider session uses `google-account` and the host sets `GEMINI_API_KEY`
- **THEN** the key is not passed to the container
- **AND** a `gemini-api` session receives `GEMINI_API_KEY` by name, and offline sessions receive no credential from the wrapper

### Requirement: Other upstreams need named profiles
Vertex AI, enterprise and custom Gemini endpoints, ADC, other model providers and gateways SHALL need separately named, operator-approved profiles. Writable `settings.json`, session `--settings` JSON, `modelProvider` selection, available keys and extensions SHALL NOT add hosts.

#### Scenario: Configuration names another upstream
- **WHEN** settings or an extension configure a provider, base URL or endpoint outside the selected profile
- **THEN** requests to it are denied and no host is added to the session policy

#### Scenario: Provider selection differs from the profile
- **WHEN** `modelProvider: gemini` is selected while the session runs `google-account`, or account sign-in is attempted under `gemini-api`
- **THEN** the requests outside the profile are denied and no direct fallback occurs

#### Scenario: Account sign-in uses the host browser
- **WHEN** a user signs in with a Google account in a restricted session
- **THEN** the URL is opened in a host browser and the code is entered in the terminal
- **AND** no port is published, no host-network exception is added and `accounts.google.com` gets no container rule

### Requirement: Measured Google account hosts
For `agy` 1.6.1, `google-account` SHALL allow exactly these hosts on port 443:
- `oauth2.googleapis.com`;
- `cloudcode-pa.googleapis.com`;
- `daily-cloudcode-pa.googleapis.com`, the CLI's default Cloud Code endpoint;
- `www.googleapis.com`;
- `aicode.googleapis.com`;
- `www.gstatic.com`;
- `play.googleapis.com`.

They were measured by static inventory on 1.6.1 and 1.5.25, and by operator-run authenticated sessions. The auto-updater and the sandbox Cloud Code variants SHALL stay denied in every profile.

#### Scenario: Account eligibility check reaches its hosts
- **WHEN** a signed-in `agy` 1.6.1 session under `google-account` runs its eligibility check (`loadCodeAssist` and user information)
- **THEN** the proxy admits the connections to the measured account hosts, and the TLS destination binding applies as for the other allowed hosts

#### Scenario: Unmeasured endpoint variants stay denied
- **WHEN** a `google-account` session connects to `autopush-cloudcode-pa.sandbox.googleapis.com`, `preprod-daily-cloudcode-pa.sandbox.googleapis.com` or the auto-updater
- **THEN** the proxy denies it, and the sanitized diagnostics name the host as `policy-denied`

### Requirement: Profile-scoped telemetry exception
A telemetry host MAY be allowed only in a base profile whose operator-run authenticated session measured it together with that profile's required hosts. It SHALL be disclosed as telemetry, and other profiles SHALL keep denying it. On `agy` 1.6.1 the exception applies only to `play.googleapis.com` under `google-account`.

#### Scenario: Telemetry follows the profile
- **WHEN** `agy` 1.6.1 sends telemetry to `play.googleapis.com`
- **THEN** it is admitted under `google-account` and denied under `gemini-api`
- **AND** provider help, README and the network contract state that account-mode telemetry reaches Google

### Requirement: Antigravity session settings from the agent part
The agent part SHALL make the core run `/usr/local/bin/hull-cobalt-entrypoint` as the restricted application, while unrestricted `agy` sessions use the image entrypoint. Every session SHALL receive `AGY_CLI_DISABLE_AUTO_UPDATE=true` after forwarded and toolchain variables and SHALL have `DBUS_SESSION_BUS_ADDRESS` removed. `HULL_COBALT_YOLO` SHALL add `--dangerously-skip-permissions` before the user's arguments, never in shell mode or the qualification probe. The profile SHALL declare executable temporary storage.

#### Scenario: Restricted application
- **WHEN** an offline or provider `agy` session starts with `HULL_COBALT_YOLO=1` and the user arguments `-p "a b"`
- **THEN** the guard runs `/usr/local/bin/hull-cobalt-entrypoint --dangerously-skip-permissions -p "a b"` with `a b` as one argument

#### Scenario: Fixed settings win
- **WHEN** a toolchain or `HULL_COBALT_ENV_VARS` supplies `AGY_CLI_DISABLE_AUTO_UPDATE=false` or `DBUS_SESSION_BUS_ADDRESS`
- **THEN** the session has `AGY_CLI_DISABLE_AUTO_UPDATE=true` and no `DBUS_SESSION_BUS_ADDRESS`
- **AND** the forwarding list skips both names with a notice

### Requirement: Antigravity session settings win over toolchain variables

The Antigravity launcher SHALL pass the default toolchain environment before its own session settings, so that the settings it applies itself keep their effect even when a toolchain names them outside the protected set. These include `AGY_CLI_DISABLE_AUTO_UPDATE=true`.

#### Scenario: Toolchain sets an Antigravity setting

- **WHEN** a default toolchain's index entry sets `AGY_CLI_DISABLE_AUTO_UPDATE=false`, and a session starts
- **THEN** the session has `AGY_CLI_DISABLE_AUTO_UPDATE=true`
