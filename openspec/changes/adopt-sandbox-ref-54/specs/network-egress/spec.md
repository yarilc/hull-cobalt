# Spec Delta

## ADDED Requirements

### Requirement: Architecture-bound guard identity
Restricted startup SHALL verify the native static guard binary and its filter identity against the verified Linux engine architecture. Qualification and proxy readiness SHALL use the matching guard identity.

#### Scenario: Matching guard
- **WHEN** a native aarch64 guest presents a native aarch64 guard with the expected digest and filter identity
- **THEN** the guard is eligible for the selected mode's local qualification with the matching runtime and proxy inputs

#### Scenario: Mismatched binary or qualification
- **WHEN** the guard binary, ready proxy or saved qualification report does not match the active architecture and guard identity
- **THEN** restricted launch fails or requires a fresh protected preparation and gate before any session-controlled code executes
- **AND** no unrestricted or emulated launch is selected

### Requirement: Offline qualification with enforcing SELinux
Offline qualification SHALL run its full credential-free gate on eligible rootless engines with SELinux enforcing. The gate SHALL confine any relabeling to disposable gate-owned or launch-owned inputs and preserve the permissions and labels of the managed release, real workspace and persistent state. Positive-control endpoints SHALL run confined, at a label the confined control client can reach.

#### Scenario: Offline qualification with enforcing SELinux
- **WHEN** an eligible rootless engine has SELinux in enforcing mode and offline qualification starts with a prepared runtime and native guard
- **THEN** the peer, positive controls and production guarded probes run with SELinux confinement active
- **AND** the gate verifies all existing required controls in both shared and isolated qualification state layouts and publishes a report only after the required evidence and cleanup succeed

#### Scenario: Unix positive controls with enforcing SELinux
- **WHEN** offline qualification runs the Unix positive controls on an engine with SELinux in enforcing mode
- **THEN** the stream, seqpacket and datagram controls exchange bytes with a disposable confined fixture endpoint that shares only the gate-owned synthetic project
- **AND** the guarded probe checks the same socket paths, including the path aliases and the late socket
- **AND** no fixture or control runs with SELinux labeling disabled

#### Scenario: Qualification with SELinux disabled
- **WHEN** the gate runs on an eligible engine with SELinux disabled
- **THEN** the gate applies the same checks and report criteria

#### Scenario: Peer exits before readiness
- **WHEN** the controlled peer or Unix fixture exits or fails to report readiness within the gate deadline
- **THEN** qualification reports the failed fixture stage and, when available, a bounded and sanitized diagnostic from that fixture
- **AND** the gate cleans up only its own resources and issues no successful report

### Requirement: Egress sessions and qualification with enforcing SELinux
Mirror and provider sessions and their qualification SHALL run with SELinux confinement active on eligible rootless engines with SELinux enforcing. The proxy and the agent SHALL use only session files the launch labeled. The gate SHALL label only the scratch directory it creates, and its fixtures SHALL run staged copies of release files. The release, real workspace and persistent state SHALL keep their labels.

#### Scenario: Mirror qualification with enforcing SELinux
- **WHEN** an eligible rootless engine has SELinux enforcing and mirror qualification runs from a release in a home that confined containers cannot read
- **THEN** the gate's shared, isolated and TLS phases run their proxies, fixtures and guarded probes with confinement active
- **AND** each proxy reads its configuration, writes its readiness, socket and logs, and the guarded probe reaches it through the transport

#### Scenario: Provider qualification and sessions
- **WHEN** a profile with authentication methods runs provider qualification or a provider session on such an engine
- **THEN** the proxy, the TLS fixture and the agent use the same labeled session and gate files as in mirror mode

#### Scenario: Gate scratch on an engine without SELinux
- **WHEN** the gate runs on an engine with SELinux disabled
- **THEN** it labels nothing and applies the same checks and report criteria

### Requirement: Proxy exit before readiness is reported
Session start SHALL detect an egress proxy container that exits before readiness and stop without waiting for the readiness deadline. The report SHALL give the proxy's exit status and a bounded tail of its output, with control characters removed. A proxy still running at the deadline SHALL keep the deadline report. Each engine query during the wait SHALL be bounded, and the proxy SHALL be removed by the owned cleanup as today.

#### Scenario: Proxy exits during startup
- **WHEN** the proxy exits with status 1 after failing to read its configuration
- **THEN** session start fails within a second of the exit with `egress proxy exited before readiness (status 1)` and the last lines of the proxy's output
- **AND** no agent container is created

#### Scenario: Proxy still running at the deadline
- **WHEN** the proxy keeps running without publishing readiness
- **THEN** session start fails at the deadline with the readiness deadline report

#### Scenario: Hostile proxy output
- **WHEN** the proxy's output holds control characters, terminal escapes or very long lines
- **THEN** the report removes the control characters, keeps at most a fixed number of lines and characters, and cannot inject log records

## MODIFIED Requirements

### Requirement: Mandatory inherited IPC enforcement
Restricted sessions SHALL admit qualifying native Linux and WSL2 x86_64 installations and Linux aarch64 guests on Apple Silicon Podman Machine, with usable Landlock ABI >= 3, using filesystem confinement plus an additional restrictive in-process seccomp filter before agent code. Restrictions SHALL survive descendants. The standard OCI seccomp profile and any active SELinux/AppArmor policy SHALL remain active. Compatibility with SELinux/AppArmor SHALL NOT be guaranteed; their enabled status alone SHALL NOT reject preparation. No ABI-9 feature or kernel upgrade SHALL be required.

#### Scenario: Target WSL kernel
- **WHEN** the measured WSL x86_64 target provides usable ABI 3 and permits both required enforcement layers
- **THEN** restricted preparation does not reject it solely for lacking newer Landlock IPC rights
- **AND** local qualification requires the installation enforcement gate, while measured release support requires separately recorded real-rootless acceptance

#### Scenario: Unsupported or blocked kernel features
- **WHEN** ABI is below 3, required Landlock rules or the additional filter cannot install, or the syscall architecture is unsupported
- **THEN** startup fails before Antigravity, Bash, relay or application initialization
- **AND** no privilege addition, replacement/weakened OCI profile, automatic kernel change or unrestricted retry occurs

#### Scenario: Native approvals cannot remove confinement
- **WHEN** a session forks, execs, creates threads or uses native permission bypass
- **THEN** all agent-controlled descendants retain both enforcement layers and cannot acquire unfiltered external peers
- **AND** another session sharing file state does not gain access to its IPC

#### Scenario: Active security modules
- **WHEN** an eligible native Linux or WSL2 x86_64 installation or a Linux aarch64 guest on Apple Silicon reports SELinux or AppArmor enabled
- **THEN** preparation evaluates actual enforcement and local qualification without rejecting the enabled status alone
- **AND** any policy denial stops preparation without disabling security modules, changing labels or adding privileges

#### Scenario: Native Apple Silicon guest
- **WHEN** a Linux aarch64 guest on Apple Silicon provides usable Landlock ABI 3 or later and permits both enforcement layers
- **THEN** the guard applies both enforcement layers before starting agent code
- **AND** descendants retain confinement and the existing OCI and Linux security policies remain active

### Requirement: Full platform support requires transport evidence
Successful installation of both enforcement layers SHALL be necessary but insufficient for restricted startup. A protected installation gate SHALL verify IP, Unix IPC and enabled alternate host-facing transports under the actual kernel, bootstrap, engine/backend and security policy. An uncontained or unassessable path SHALL keep startup unavailable. Local qualification SHALL NOT imply an exhaustively measured platform. Socket creation or absence of a listening peer SHALL NOT prove containment.

#### Scenario: Alternate host transport or incomplete evidence
- **WHEN** a platform exposes a non-IP transport such as AF_VSOCK or lacks controlled evidence for a required boundary
- **THEN** local qualification fails until required denial is established with syscall tests and controlled positive controls
- **AND** restricted startup remains unavailable until the installation gate passes; an unavailable required check is not a pass

#### Scenario: New combination qualifies locally
- **WHEN** an eligible native Linux, WSL2 or Apple Silicon Podman Machine installation passes every required local check but lacks full release acceptance for its combination
- **THEN** ordinary restricted startup can proceed with a visible locally-qualified, not-release-measured notice
- **AND** no exhaustive distribution matrix, authenticated-provider verification or SELinux/AppArmor compatibility guarantee is claimed

#### Scenario: Podman Machine host-facing transports
- **WHEN** a restricted installation in the guest is qualified
- **THEN** the gate verifies the guest-visible host-facing paths, including Podman Machine networking and any reachable alternate socket transports
- **AND** required denials have enforcing syscall evidence or controlled positive controls as applicable to the path

### Requirement: Capability-based restricted platform prerequisites
Restricted preparation SHALL require Linux x86_64 or a native Linux aarch64 Podman Machine guest on Apple Silicon, rootless Podman server >= 4.9 with Netavark over a verified same-host Unix service, host Python 3, usable Landlock ABI >= 3 and standard OCI seccomp. Exact kernel/server pins and upper version bounds SHALL NOT determine admission. Effective enforcement, protected assets and the local qualification gate SHALL remain mandatory.

#### Scenario: Different kernel and Podman versions
- **WHEN** an installation satisfies the prerequisites with a native Linux kernel or WSL2 release and a parseable stable Podman server version at or above 4.9
- **THEN** preparation does not reject it because its version differs from the recorded WSL/4.9.3 target
- **AND** actual guard installation and qualification still determine readiness

#### Scenario: Missing or unverifiable prerequisite
- **WHEN** architecture, rootless status, service identity, version, backend, ABI or seccomp is unsupported, missing or malformed
- **THEN** preparation fails before ordinary agent execution with the failed prerequisite identified
- **AND** no local-engine, rootful, different-backend or unrestricted fallback occurs

#### Scenario: Apple Silicon architecture and prerequisites
- **WHEN** the installed launcher and verified guest engine report native Linux aarch64 and the other prerequisites are met
- **THEN** restricted preparation can proceed to local qualification for the selected mode
- **AND** host-side platform claims or emulated x86_64 binaries cannot satisfy the native architecture check
