# Design

## Context

The wrapper owns its CLI inputs, provider policy and evidence. The existing narrower traffic policy covers `google-account` and `gemini-api`. Upgrading the CLI also changes the build and qualification identity. See `proposal.md` for the affected input.

## Goals / Non-Goals

**Goals**

- Select and verify an admitted release of Antigravity CLI.
- Preserve the existing acceptance contracts that the updated input serves.

**Non-Goals**

- Unrelated pin changes or publication outside the existing release procedure.

## Decisions

1. **Admission and evidence.** Use the family update admission policy in `hull-core/docs/propagation.md` before editing the pin. The December 19 availability check is a baseline for review. Record the check time, source publication times, any exclusions, package and advisory findings, and the decision in the owning repository's `docs/validation.md`. Verify 1.5.32 from the GitHub release or 1.6.1 and later from the official manifests when both Linux artifacts and checksums match. Recheck 1.6.0 against younger fixes in 1.6.1, including startup and headless behavior. Review potential emergency applicability to the current pin.
2. **Update scope.** Compare Google Cloud default catalog endpoints, MCP and plugin behavior, and the new local hub/server against the restricted profiles. Leave the local hub unpublished and newly surfaced endpoints denied unless the required evidence supports a proposed policy change. Use the existing pin and policy sources as the source of truth for version checks.
3. **Integration and rollout.** Use the wrapper's existing image maintenance flow. Refresh version-bound setup evidence after a rebuild and distinguish session checks from the later host follow-up.

## Risks / Trade-offs

- A new host, runtime requirement or regression can invalidate the qualification evidence → keep the old pin when compatibility cannot be established, or revise the scope with a reviewed spec delta before allowing new traffic.

## Migration Plan

1. Verify the source and artifact identity before selecting the candidate.
2. Stage the scoped changes and run the applicable session checks before treating the candidate as usable.
3. If validation finds a regression, retain the previous pin and record the failure. If a candidate image or kit was already installed for a smoke run, revert to the last verified installation through its existing rollback or registration procedure.

## Upstream Sources

- [Google changelog](https://github.com/google-antigravity/antigravity-cli/blob/main/CHANGELOG.md) and [Antigravity releases](https://github.com/google-antigravity/antigravity-cli/releases)
