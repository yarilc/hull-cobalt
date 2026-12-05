# Design

## Context

`tests/test_reference_copy.py` pins `antigravity-container` to `sandbox-ref-57`. A propagation preview against the resource change's merge, `6a2f4f1`, found eight modified shared files, five rendered guide changes and no added or removed shared files. The Bash and PowerShell entries already match the reference. See [the proposal](proposal.md) for the adoption scope.

## Goals / Non-Goals

- Keep the adopted launcher, setup, budget verification and shared tests byte-identical to the release. Limit wrapper-specific changes to documentation, integration tests and the local OpenSpec contract.
- Verify Antigravity's own profile, wrapper, setup and runtime against the reference behavior. Use the reference release results for shared fixture-only tests.

## Decisions

### Pin one validated release

Use `6a2f4f1` as the source for `sandbox-ref-58` across the three adoptions. In `sandbox-container`, run the tag-tier selection on the explicit range with `python3 -I tools/select-tests.py --tag sandbox-ref-57 6a2f4f1`. This excludes the in-progress `choose-provider-in-basic-setup` work. Validate runnable modes in full and document session limitations together with the existing Apple Silicon measurement. Record the release and update the reference parity row in a release documentation commit descended from `6a2f4f1`. Create the annotated tag once on the release merge, with the six changed runner modes and the default mode accounted for. The tagged code and spec payload must match `6a2f4f1`.

### Use the reference propagation tool

Run the tagged dry run and `--apply` from `sandbox-container`. The tool requires a clean target checkout, so temporarily move this change's planning directory outside the target checkout only for the propagation commands. Restore it on both success and failure. Compare the dry run to the preview and verify the exact copies, updated manifest and rendered guides. Keep current validation results in this wrapper's record and copy the matching release row from the reference.

### Verify setup and the two runtime budgets

Use the existing wrapper tests. `tests/test_setup_wrapper.py` covers the default answers, plan text and startup fallback notices for the agent. Update `tests/test_runtime.py` where it checks the default cgroup values. Keep an explicit 512-task sandbox limit in the engine fallback test with the existing 520-task neighboring container. Check the agent's `512 512` process rlimit, the engine's derived 460-task fallback diagnostic and a successful nested run. This keeps the original per-container isolation check meaningful after the default rises to 1024.

### Verify desktop behavior on the target hosts

The reference's synthetic tests cover macOS machine prompts and the read-only WSL capacity display. A Windows follow-up is still needed for each adopted wrapper because the capacity logic resides in shared `setup/setup.py` and the dry-run checklist only printed the macOS step for this range. On Apple Silicon, exercise the sizing refusal before taking any manual VM action. The dedicated `sandboxes` VM is shared by the desktop wrappers.

## Risks / Trade-offs

- A saved preference can retain the previous sandbox limits. Use fresh or explicit budgets for default measurements and cover saved values separately.
- The combined 6 GiB sandbox and 4 GiB engine limits exceed the default macOS VM capacity when both workloads use their full allowance. The VM sizing guidance and the per-sandbox limits describe these two levels separately.
- Some live modes require rootless Podman and prepared images. Record the exact unavailable prerequisites in `docs/validation.md` and carry the live checks into the native-host follow-up.

## Migration Plan

Apply the copy on `adopt-sandbox-ref-58`, align this wrapper's documentation and tests, then validate the pin, guides and OpenSpec deltas. Synchronization, archival, commit and merge follow the normal adoption workflow. Upgraded installations use their saved or explicitly exported budgets. A rejected macOS sizing change leaves the existing VM available for another setup run with its inspected values.
