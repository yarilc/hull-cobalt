# Spec Delta

## ADDED Requirements

### Requirement: Qualification stages the CA bundle on SELinux
With host CA trust enabled on an SELinux engine, restricted qualification SHALL hash the selected bundle from a private, read-only staged copy in the confined identity probe. It SHALL preserve the source bytes and label, remove the stage after success or failure, and fail qualification if staging or the probe fails.

#### Scenario: Imported or custom CA bundle on SELinux
- **WHEN** restricted setup or a managed launch qualifies with host CA trust enabled on an SELinux engine
- **THEN** the probe mounts a private `0400` copy of the selected bundle from its labeled stage as read-only
- **AND** the qualification identity contains the digest of the bytes read by the probe

#### Scenario: Failed CA staging
- **WHEN** qualification cannot create, label or write the probe's CA stage
- **THEN** it refuses to publish a successful report and removes any stage it created

#### Scenario: Host CA trust disabled
- **WHEN** restricted qualification runs with host CA trust disabled
- **THEN** the probe runs without a host CA mount or CA stage
