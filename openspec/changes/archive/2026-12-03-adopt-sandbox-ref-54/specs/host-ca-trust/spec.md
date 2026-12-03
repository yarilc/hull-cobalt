# Spec Delta

## MODIFIED Requirements

### Requirement: Read-only bundle mount
When host CA trust is enabled, the wrapper SHALL expose only a private, read-only `0400` staged copy of the selected bundle file to the container at the fixed path, and SHALL pass a private `0400` staged copy for `build-ca` image build secrets (in both the wrapper and setup builds). It SHALL NOT mount the host certificate directory, SHALL NOT make the host trust store writable from the container, and SHALL NOT relabel or modify the operator's host CA bundle file. Staged copies SHALL be removed when the session or build ends.

#### Scenario: Bundle mounted read-only
- **WHEN** host CA trust is enabled
- **THEN** the container sees the selected bundle at the fixed path with read-only access, and the image's own certificate directory remains in place

#### Scenario: Bundle is staged without relabeling the host file
- **WHEN** host CA trust is enabled with a custom bundle file on an SELinux engine
- **THEN** the session stages a private `0400` copy of the bundle's bytes inside the labeled session directory and mounts that copy read-only at the fixed path (and into the session container engine when active)
- **AND** the original host bundle file is never relabeled or modified, and the staged copy is removed when the session ends

#### Scenario: Build secret uses a staged private copy
- **WHEN** host CA trust is enabled during `--container-build`, an on-demand runtime build, or setup's guard-toolchain build
- **THEN** the build stages a private `0400` copy of the selected bundle in a temporary stage directory (labeled `container_file_t` at `s0` on SELinux engines), passes that copy as `--secret id=build-ca,src=<staged>`, and removes the stage directory after the build ends or fails
- **AND** the original host bundle file is never relabeled or modified
