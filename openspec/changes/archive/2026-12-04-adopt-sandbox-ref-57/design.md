# Design

## Context

Antigravity pins `sandbox-ref-56` and uses the reference qualification probe for both `google-account` and `gemini-api`. In that release the identity probe mounts the selected CA bundle directly. The Antigravity validation record identifies that mount as the point of failure with imported host CAs. See [the proposal](proposal.md) and [the qualification contract](specs/host-ca-trust/spec.md).

## Goals / Non-Goals

**Goals**

- Keep the shared qualification code and regression tests byte-identical to the reference tag.
- Verify that Antigravity's two provider identities use the tagged behavior with the configured CA inputs.

**Non-Goals**

- Provider policy changes, dependency upgrades, and a cross-repository parity rollout.

## Decisions

1. **Use the reference propagation workflow.** The clean-checkout dry run selected two modified shared files, the reference manifest, current tag references, and a regenerated README. Keep the two shared files byte-identical to the tag so the copy check can detect drift.
2. **Scope the CA copy to the confined probe.** The tagged implementation labels a private directory beside the protected release with `container_file_t:s0`, then creates and mounts a `0400` copy read-only. This leaves the source label and bytes intact. The identity uses the hash measured inside the probe. The stage is removed after the probe succeeds or fails. Qualification without host CA trust omits the mount, and qualification on a non-SELinux engine uses the existing read-only mount.
3. **Use the release record and verify wrapper-specific inputs.** Cite the reference results for shared regressions. Use the Antigravity checklist for manifest and alignment checks and the qualification runner. If the live runner is unavailable, exercise both provider identities with simulated engine replies and record the coverage limit.

## Risks / Trade-offs

- A simulated engine can verify the staged mount, digest, and cleanup contract. The enforcing Apple Silicon guest is needed to reproduce the original failure condition and verify the fix there.
- Existing protected installations may need a setup refresh to pick up the new qualification code identity. Record the session checks separately from the macOS and native host follow-ups.

## Migration Plan

After adoption, refresh restricted Antigravity setup with `--container-setup` to install the new protected release. On macOS, enable host CA import and verify setup and a cold launch on the enforcing guest. Use setup's existing candidate activation checks so an unsuccessful qualification preserves the previous active release.
