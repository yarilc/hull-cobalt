## MODIFIED Requirements

### Requirement: Engine containment is qualified
Restricted local qualification SHALL include engine containment checks:
- no route outside the session
- private procfs and UTS for nested containers
- a read-only image store
- no secrets
- workspace-only mounts
- unwritable limit files of the engine's cgroup root
- on an eligible engine, nested cgroups below the engine's.

A restricted session SHALL NOT start an engine on an installation whose current qualification lacks them.

#### Scenario: Qualified installation

- **WHEN** qualification runs on an installation with the engine image
- **THEN** the report records the engine containment results and the engine's eligibility, bound to the engine image identity

#### Scenario: Qualification without engine checks

- **WHEN** a restricted session would start an engine and the installation's qualification predates the engine checks or failed them
- **THEN** the managed bootstrap requires a successful fixed gate including engine containment before starting the application, if the installed engine prerequisites are eligible
- **AND** missing or ineligible prerequisites, a failed gate, or a manual launch lacking matching evidence stops before application startup

#### Scenario: Ineligible engine host

- **WHEN** qualification runs where the engine is ineligible
- **THEN** the report records the engine as ineligible, the delegation check is not required, and the other engine checks still apply
