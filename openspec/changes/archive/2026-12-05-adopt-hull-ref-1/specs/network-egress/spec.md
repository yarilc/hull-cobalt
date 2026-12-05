# Spec Delta

## MODIFIED Requirements

### Requirement: Operator-selected runtime modes

The wrapper SHALL accept `HULL_COBALT_NETWORK=offline|mirror|provider|unrestricted` from explicit operator configuration or the validated managed launcher. An unset or empty mode SHALL select `provider`, and SHALL stop with setup guidance before engine calls, state creation or image operations when the provider settings are missing. Mirror mode SHALL require explicit selection or validated managed preferences. Other values SHALL fail before image operations. Only explicit `unrestricted` SHALL remove the runtime destination boundary. Agent-writable configuration SHALL NOT select or broaden the outer policy.

#### Scenario: Missing and invalid selection

- **WHEN** an ordinary invocation leaves the mode unset or empty without provider settings
- **THEN** it exits nonzero with setup-required guidance naming `--hull-setup` and `HULL_COBALT_NETWORK`, before any engine call or state creation
- **AND** an unknown nonempty mode fails with an invalid-mode diagnostic without image operations or agent startup

#### Scenario: Provider by default

- **WHEN** the mode is unset and the provider settings select a protected installation, policy and proxy image
- **THEN** the session runs in provider mode with all provider requirements

#### Scenario: Policy cannot escalate itself

- **WHEN** workspace settings, `settings.json`, session `--settings` JSON, `modelProvider` changes, application state or commands request a broader policy or remove proxy variables
- **THEN** the running session keeps its operator-selected outer boundary

#### Scenario: Explicit offline operation

- **WHEN** an operator selects offline mode
- **THEN** all restricted platform, protected-installation, guard and qualification requirements apply
- **AND** the session cannot reach external services, including every model provider

#### Scenario: Explicit provider or unrestricted operation

- **WHEN** an operator selects provider or unrestricted mode
- **THEN** the mode keeps its policy, authority, prerequisite and separate maintenance requirements
- **AND** failed restricted preparation never falls back to unrestricted networking

#### Scenario: Unrestricted keeps current behavior

- **WHEN** an operator selects `unrestricted`
- **THEN** the session has direct networking and the common launcher hardening, and gets a private engine if the mounted library holds images

#### Scenario: Unrestricted without a toolchain library

- **WHEN** an operator selects unrestricted mode and disables the library
- **THEN** a session needs no host Python, guard or restricted qualification report

#### Scenario: Qualification is not an ordinary session

- **WHEN** `--hull-qualify` runs with no effective mode
- **THEN** it qualifies the default mode, `provider`, with its protected fixtures, as the launcher and every Python helper resolve it
- **AND** neither the operation nor its internal probe admits an arbitrary application command or bypasses enforcement

#### Scenario: Explicit mirror operation
- **WHEN** the operator selects mirror mode for a qualified protected installation
- **THEN** the session reports mirror mode, requires a private egress runtime and immutable image, and reaches only approved dependency routes through the mirror
- **AND** provider credentials and policy are unnecessary for admission

#### Scenario: Toolchains or workspace request mirror profiles in offline mode
- **WHEN** the effective mode is offline and a workspace or toolchain names mirror profiles
- **THEN** the session starts without the mirror, relay egress descriptor or external access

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

### Requirement: Client compatibility does not establish enforcement
Provider mode SHALL set consistent uppercase and lowercase HTTP/HTTPS proxy values pointing at the loopback relay, with a narrow loopback `NO_PROXY`, and SHALL clear conflicting inherited and image proxy variables. Unsetting or ignoring them SHALL NOT create a direct route. TLS trust SHALL follow the opt-in host CA contract.

#### Scenario: Client bypass and incompatible transport
- **WHEN** a command clears proxy variables, uses a wildcard bypass or requires an unsupported transport
- **THEN** direct egress still fails and no direct fallback or TLS relaxation occurs

#### Scenario: Antigravity client through the relay
- **WHEN** `agy` sends HTTPS requests, streamed responses, OAuth token exchanges or refreshes, gRPC or WebSocket traffic in provider mode
- **THEN** the traffic uses CONNECT through the relay with certificate verification enabled, or the incompatible transport fails closed and is documented

#### Scenario: Host CA off and on
- **WHEN** provider mode runs with host CA trust unset and then enabled with `1`
- **THEN** the first run has no host CA mount or wrapper CA variables
- **AND** the second has only the read-only bundle at `/hull-home/ca/bundle.pem` and the four CA variables pointing there

### Requirement: Session-owned egress resource lifecycle
Proxy resources, setup channels, transport endpoints, configuration and local clients SHALL have unique recoverable session ownership under `io.hull-cobalt.*` labels. Setup failure SHALL stop launch and remove only owned resources. Cleanup SHALL share the launcher's bounded shutdown budget and preserve the primary exit status. Proxy failure SHALL leave outbound attempts closed without changing mode.

#### Scenario: Concurrent sessions and setup interruption
- **WHEN** sessions with different policies start concurrently or setup is interrupted after resource creation
- **THEN** identities remain distinct and cleanup removes only the interrupted session's resources

#### Scenario: Bootstrap fails after proxy setup
- **WHEN** confinement or descriptor validation fails after the session proxy exists
- **THEN** no agent code runs, the failure status is preserved, and only owned resources are removed within the shutdown budget

#### Scenario: Proxy failure
- **WHEN** the proxy becomes unavailable during a mirror or provider session
- **THEN** later outbound attempts fail and the agent receives no alternate network attachment

### Requirement: Credential-free local enforcement qualification
`--hull-qualify` and a protected managed restricted launch that needs fresh evidence SHALL run a bounded credential-free gate through the production launch and guard path and SHALL write a protected report. The qualified code identity SHALL include the shared launcher core and the agent launcher part. Required denial checks SHALL have positive controls or show enforcing syscall rejection. Missing fixtures, unrelated connectivity failure, skipped checks and unavailable transport evidence SHALL fail qualification.

#### Scenario: Mandatory IP and IPC controls
- **WHEN** offline, mirror or provider mode is qualified
- **THEN** the gate verifies direct IPv4/IPv6 denial, no external DNS/UDP path, denial of existing and late external Unix endpoints, host-bind socket publication, alternate socket families and pair retargeting
- **AND** loopback and connected-pair exchange, descendant enforcement and caller-owned file persistence succeed

#### Scenario: Provider boundary qualification
- **WHEN** provider mode is qualified
- **THEN** controlled TLS endpoints exercise matching CONNECT/SNI with certificate verification, zero-byte rejection of mismatched SNI, denied authority and fail-closed channel or proxy loss
- **AND** fixture policies and certificates never modify production inventories or CA defaults

#### Scenario: Probe or smoke check is insufficient
- **WHEN** only an ABI query, socket creation, version query or a smoke check succeeds
- **THEN** no successful report is issued and restricted startup stays blocked

#### Scenario: Documented requalification triggers
- **WHEN** the host reboots, or the active SELinux/AppArmor policy cannot be identified
- **THEN** a protected managed launch qualifies on the new boot before application execution, and a direct manual launch requires explicit qualification for that boot
- **AND** an unidentifiable policy prevents evidence reuse and requires the full gate before restricted application execution
- **AND** the shipped release acceptance inventory is empty and the gate cannot add entries, so no installation reports release-measured

#### Scenario: Host kernel without IPv6
- **WHEN** the engine host has no IPv6 support, observed as a missing `/proc/sys/net/ipv6` and `EAFNOSUPPORT` on `AF_INET6` socket creation
- **THEN** the gate uses an IPv4-only positive-control network and peer
- **AND** the IPv6 denial is evidenced by `EAFNOSUPPORT` on `AF_INET6` socket creation in both the unconfined control and the guarded probe
- **AND** every other required check runs unchanged

#### Scenario: Inconsistent IPv6 evidence
- **WHEN** the detected IPv6 state is neither clearly present nor clearly absent, or the fixture network, peer addresses, control or guarded probe contradict it
- **THEN** qualification fails without a report and without falling back to the other path

#### Scenario: IPv6 state is bound to the report
- **WHEN** a report was issued for one IPv6 state and the host later runs with the other state
- **THEN** the report is stale and restricted startup requires requalification

#### Scenario: Mirror boundary qualification
- **WHEN** mirror or provider mode is qualified
- **THEN** a protected fixture independently demonstrates an approved read through the production guard, relay and trusted service, and denial of writes, disallowed routes and client credentials at the upstream
- **AND** fixture policy and trust inputs remain isolated from production inputs, mirror and offline modes deny provider CONNECT, and loss of the trusted peer fails closed
- **AND** reports bind the installed mirror implementation, protocol and fixture revisions

### Requirement: Single protected agent profile
All Antigravity-specific values used by the shared network, launcher and setup components SHALL come from one data-only `agent/profile.json` and its provider policy file. The agent launcher part SHALL mirror them for the launcher and SHALL be checked against them. They include wrapper and variable names, images, labels, installation files and state names, native home, command, application path (`native.exec`, the entrypoint `/usr/local/bin/hull-cobalt-entrypoint`), executable temporary storage (`native.exec_tmp`, true), configuration variables, authentication methods and policy profiles. The profile SHALL be schema-validated, trusted-path checked and outside agent-writable mounts.

#### Scenario: Invalid or unprotected profile
- **WHEN** the profile is missing, malformed, has duplicate or unknown keys, fails validation, or is reachable through a writable mount or escaped symlink
- **THEN** qualification and restricted startup fail before the agent runs, name the profile and use no built-in defaults

#### Scenario: Profile not taken from the workspace
- **WHEN** the workspace contains a file with the profile's name or layout
- **THEN** the wrapper uses only the profile in its protected checkout

#### Scenario: Profile changed after qualification
- **WHEN** the installed profile or policy differs from the one recorded in the current report
- **THEN** a protected managed launch obtains fresh evidence for the effective profile and policy before starting
- **AND** a direct launch outside managed bootstrap is refused until matching evidence exists

#### Scenario: Obsolete or mistyped launcher fields
- **WHEN** the profile declares `install.runtime_build`, a relative `native.exec` or a non-boolean `native.exec_tmp`
- **THEN** profile validation fails naming the field

### Requirement: Agent-neutral shared sandbox components
The shared `launcher/`, `network/` and `setup/` components and shared tests, including the compiled guard, `tests/test_launcher.py` and `tests/fake_podman.py`, SHALL contain no agent identifiers and SHALL stay byte-identical to the reference copies in `hull-core`, checked by the unchanged `tests/test_alignment.py` and the per-agent SHA-256 manifest. In-container paths, the guard name and the multiplex protocol marker SHALL be agent-neutral. Host-visible images, labels, variables and installation paths SHALL come from the profile.

#### Scenario: Shared component contains an agent identifier
- **WHEN** a shared launcher, network or setup file contains an identifier declared by the profile outside the documented allow-list
- **THEN** the credential-free alignment check fails

#### Scenario: Shared component differs from the reference
- **WHEN** a copied shared file differs from its SHA-256 recorded for the reference tag, or `diff -r` against a sibling `hull-core` checkout at that tag reports a difference
- **THEN** the credential-free alignment check fails

#### Scenario: Unlisted file in a shared directory
- **WHEN** `launcher/` contains a file that the manifest does not list
- **THEN** the reference-copy check fails naming the file

#### Scenario: Two wrappers on the same host
- **WHEN** Antigravity and another wrapper run restricted sessions or qualification concurrently
- **THEN** each creates, inspects and cleans up only resources carrying its own labels and image names

### Requirement: Private runtime hierarchies admit only verified read-only masks
Before agent code runs, the restricted bootstrap SHALL reject every nested mount below `/tmp`, `/run` and `/var/tmp`, except the engine metadata file `/run/.containerenv`, the provider runtime `/run/hull-egress` and `/run/secrets` when it is a `tmpfs` whose per-mount options are read-only. Provider proxies and qualification gate containers SHALL also receive the read-only `/run/secrets` mask.

#### Scenario: Read-only secrets mask
- **WHEN** a restricted session starts with the read-only tmpfs mask at `/run/secrets`
- **THEN** the bootstrap accepts the layout and `agy` starts

#### Scenario: Writable secrets mount
- **WHEN** `/run/secrets` is a writable mount, for example the engine default without the mask
- **THEN** startup stops with the nested private IPC mount diagnostic before agent code runs

#### Scenario: Other nested mount
- **WHEN** any other host or tmpfs mount appears below `/tmp`, `/run` or `/var/tmp`, read-only or not
- **THEN** startup stops before agent code runs
