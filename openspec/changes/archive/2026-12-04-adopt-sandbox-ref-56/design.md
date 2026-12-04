# Design

## Context

The read-only propagation dry run from `sandbox-ref-55` to `sandbox-ref-56` accepted Antigravity's manifest at `22391588aaca1e6d65092c23850324059a534f8a`. It found 24 modified shared files, two machine helpers, seven generated guides, and current-state adoption markers. Antigravity's Bash entry already dispatches Darwin and its PowerShell entry already loads the shared shim. The profile uses `.gemini` inside `/antigravity-home` and declares no additional shared configuration directories.

## Goals and scope

Deliver one traceable adoption of `sandbox-ref-56` with the existing Antigravity image pins, auth methods and runtime state mapping inside the container. Use the wrapper's existing OpenSpec capability boundaries and its own setup and network fixtures.

## Decisions

1. **Apply the reference tag as a unit.** From `sandbox-container`, run `python3 -I tools/propagate.py ../antigravity-container sandbox-ref-55 sandbox-ref-56`. The dry run is also the pre-adoption checklist. Give `--apply` a clean target by safely staging the active planning directory outside the checkout for the duration of the command and restoring it on success or failure. It creates `adopt-sandbox-ref-56`, updates the manifest, and renders the guides. Run the separate `--checklist` command after the tag is adopted, because it verifies the new manifest first. Confirm the thin entry dispatch, installed-file inventory, and manifest with the adoption and runtime-install checks.

2. **Maintain Antigravity guidance in its owned source files.** Update `agent/readme-notes.md`, `AGENTS.md`, `docs/setup.md` and `docs/network-contract.md` for the desktop data paths, CA prompt, machine management, recovery and boot qualification. Render against `sandbox-ref-56` after adjusting the agent notes. Native Linux keeps `~/.gemini` as its default. On desktop, the verified sandbox root supplies `antigravity-container/config` or `antigravity-container/state`. The latter contains a full isolated home. Preferences and saved recipes remain separate from application mounts. Document the existing `ANTIGRAVITY_CONTAINER_CONFIG_DIR` override where shared state is selected.

3. **Carry the reference requirements into Antigravity's established specs.** Apply runtime qualification to `container-session`. Address profile and launcher evidence in the existing separate `network-egress` requirements and keep the session engine evidence requirement consistent. Antigravity's shared and isolated state contract lives in `workspace-mounts`, which is where the desktop path, Windows NTFS verification and read-only state behavior belong. The remaining deltas use their current capability paths. Use the exact tagged launcher behavior and the wrapper's existing policy names.

4. **Exercise qualification through the managed wrapper.** Reuse the setup PTY and real-engine acceptance fixtures. Cover first setup with `account`/`google-account`, recovery of a saved `gemini`/`gemini-api` choice, the host CA handoff, acknowledgement reuse, and candidate failure with existing working state. Start with one profile's protected evidence and select the other with no matching report. Verify a successful gate, report reuse where the security policy permits it, application input after qualification, and refusal before application startup on failure. The opt-in engine case should drive the real guarded launch without contacting Google. If the engine or images are unavailable, use synthetic engine responses to verify the identity and gate behavior within the session and record the real-engine gap.

## Risks and trade-offs

- **Fresh desktop default** → Existing guest-local configuration may be absent from the new host-backed directory. Document fresh setup, the available configuration override, and review of existing state before switching or recreating a machine.
- **A stopped guest triggers a new boot** → The managed wrapper holds its session lease throughout qualification and launch. The fixed gate uses the effective boot and policy identity and rejects ineligible or unsafe state before application execution. Standalone qualification remains available for manual installations.
- **Restricted synthetic fixtures on ARM64** → The previous Antigravity record documents an `amd64` fake-engine response and Unix socket path length failures. Compare with `main` when either recurs and use private, short, native fixture paths and existing fake-engine overrides where applicable.
- **Unavailable runtime images or registry** → The `sandbox-ref-55` Antigravity and `sandbox-ref-56` Claude records show runner attempts stopped by missing images and registry access. Record this session's actual outcomes. The reference's macOS and Windows smoke and Claude's macOS smoke support the shared lifecycle. Native Antigravity and authenticated sessions get their own evidence after closure.

## Migration plan

Adopt the tag, verify the generated guides and staged release, then run setup from the updated desktop checkout. Setup can prepare `sandboxes` when the older machine is stopped. On later recreation, rerun setup to validate and load the host preferences and optionally restore saved toolchains. A failed setup candidate retains the previous working release through the existing rollback mechanism.
