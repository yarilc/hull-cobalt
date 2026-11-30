# Design

## Context

Antigravity's manifest pins `sandbox-ref-36` at `ce2c9d28873838a4ac541da34edaf7d8b5264be4`. The target `sandbox-ref-37` resolves to `be3756828e78aef03770ad8ad9d273051bfe2311`. The propagation dry run completed against the clean Antigravity checkout and reported 33 updates, 10 additions and zero removals or out-of-scope shared files. The thin Windows wrapper and `.gitattributes` already match the tagged reference byte for byte.

The tagged contract includes the read-only mirror, self-contained proxy and runtime build contexts, Windows drive profile imports and Python 3.9 host verification. The target already carries the engine image capability-label requirement from `sandbox-ref-36`.

## Goals / Non-Goals

Antigravity owns its runtime recipe, wrapper-specific tests, help and documentation, and the deltas to its existing provider-default contract. The reference owns the shared code, release tag, adoption runner and mirror validators. The existing toolchain engine, `agy` pins and Google provider profiles retain their own contracts.

## Decisions

1. **Adopt from the tagged reference using `tools/propagate.py`.** Preserve the planning directory while preparing the clean checkout, use the tool to create the adoption branch and copy the files, then restore the artifacts onto that branch. Verify the manifest against the tagged sibling. Use the tag's current requirements and scenarios for the new mirror capability. Apply the relevant deltas to Antigravity's complete requirement blocks so the existing scenarios, including the default provider behavior and engine capability label, survive synchronization.
2. **Keep mode selection and trust on the host.** The managed launcher and Windows entry use Antigravity's existing environment prefix and admission rules. The shared launcher snapshots installed mirror profiles selected by the operator, workspace names and eligible default toolchains. Mirror-only mode confines dependency reads to the loopback service and approved upstreams. Provider mode keeps the exact-destination CONNECT path and can serve the active mirror routes over the same guarded channel. Set up the mode-specific disclosure and credential behavior using the tagged shared setup.
3. **Update Antigravity's explicit file lists and revision checks.** The runtime `Containerfile` and `.containerignore` must include `network/revisions.py` beside the relay and mux modules. Extend the existing build-context acceptance fixture in `tests/test_runtime.py` to copy and compare the revision module and to keep rejecting unrelated copies. Extend static coverage in `tests/test_image_pins.py` to check both shipped contexts and local imports. Add `setup/mirrors.py`, its catalog and the mirror test modules to the relevant fixtures and `--shared` runner selection. Make the stale-readiness tests mutate the version 2 protocol or remove the current TLS binding marker, and check that each mutation takes effect.
4. **Exercise Antigravity's setup transitions in the same harness.** Extend Antigravity's existing synthetic and runtime setup transcripts with mirror acknowledgement, no provider login or API-key prompt, and private egress runtime input. Cover the saved mirror preference, the empty override that selects the provider default, and the operator's declined acknowledgement. Preserve the credential-free account and Gemini cases and the failed-candidate rollback cases.
5. **Record evidence in the working session and use the host validators after closure.** Use the adoption checklist generated for Antigravity and document each session result or environmental limitation in `docs/validation.md`. Cite the tagged reference's existing mirror validation on Rocky Linux 9, WSL and PowerShell 7 as reference evidence. Update the Antigravity parity row before merge and preserve earlier platform evidence. Run host-specific adoption and mirror checks after closure, including PowerShell 5.1.

## Risks / Trade-offs

- **Mixed installed generations can reject restricted startup.** The transport moves to mux protocol 2 and guard revision `abi3-seccomp-mux-v2`. Operators refresh prepared images through `--container-setup` so setup qualifies a matching runtime, proxy and guard before activation.
- **The working session may lack prepared Antigravity images or a compatible Unix launch service.** Record what the checklist can run here and why an item is unavailable. Use private executable test storage for the host and synthetic suites to verify wrapper behavior independently of the runtime images.
- **Mirror reads expose request paths and timing to approved upstreams.** Explain verified HTTPS upstream connections and the local loopback access in the operator documentation and preserve the distinct provider CONNECT disclosure. Offline mode removes the external channel.

## Migration Plan

Land the verified adoption through the Antigravity OpenSpec workflow. After installing the new release, rerun `antigravity-container --container-setup`, or `antigravity-container.ps1 --container-setup` on Windows, and approve the prepared image refresh. Run the adoption and mirror validators against the resulting installation. Setup keeps the prior activation when candidate preparation or qualification fails. A rollback from an already activated release uses setup from the previous known-good checkout so the prepared components and qualification are restored together.
