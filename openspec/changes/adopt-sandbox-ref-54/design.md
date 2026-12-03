# Design

## Context

The read-only propagation plan from `sandbox-ref-38` to `sandbox-ref-54` found 36 shared files to modify, three to add, and 12 bundled catalog files to remove. The manifest covers every shared path at the old tag. The new tag adds the Darwin entry and changes the files bound into qualification.

Antigravity's runner still offers `--shared` and runs the shared launcher suite under `--wrapper`. Its network fixture copies the old catalogs and a hand-written shared file list. Its ordinary runtime suite creates launch temporary files without explicitly setting `TMPDIR` to the runner's shared native path.

## Goals / Non-Goals

- Keep the wrapper a byte-identical adoption of the selected reference, with Antigravity's own agent hooks, policy profiles, image inputs, and state semantics.
- Verify the wrapper's image, profile, and runtime cases. Use the reference release's results for fixture-only shared tests.
- Limit the scope to the platforms and Landlock contract shipped by the tag. Raspberry Pi qualification and alternative guards are outside the design.

## Decisions

### Adopt the release through the propagation tool

Run the dry run and `--apply` from the reference against a clean Antigravity checkout at `sandbox-ref-38`. Use a clean worktree for the apply if the planning artifacts are uncommitted, then bring only this change's artifacts into the adoption branch. The tool creates `adopt-sandbox-ref-54` and verifies the old copy before writing. Copy the tagged thin shell entry under Antigravity's name and verify both entries byte for byte.

Use the programmatic copy because it tracks additions, removals, hashes, and the documentation plan together. Keep the existing Antigravity test and profile code as the source for wrapper behavior. The Claude pilot helps identify migration points, while `sandbox-ref-54` is the source for shared files and requirements.

### Preserve Antigravity guidance in generated documentation

Map the old README to the new README, six guides, setup and network contracts, and `agent/readme-notes.md`. The notes carry Antigravity-specific account and Gemini API-key instructions, `.gemini` state and keyring migration, `AGY_CLI_DISABLE_AUTO_UPDATE`, optional traffic and `ANTIGRAVITY_YOLO` controls, agy's internal sandbox limitation, image pin updates, and how to inform the agent about toolchains. Render from the tag with the existing profile. Update any affected references to README sections, including the image recipe comment if its target moves.

### Exercise the adopted code with Antigravity's own runner

- Limit `--wrapper` to `tests/test_wrapper.py` and remove `--shared`. Keep the wrapper-specific modes and agent tests required by the adoption checklist.
- Build the restricted test installation from `qualification_records.SHARED_CODE` and the profile's install inputs. Drop copies of the deleted catalogs. Replace any mirror fixture that depends on a bundled catalog with an explicit test profile.
- Retain the Antigravity credential and optional-controls case, synthetic Gemini API tool case, guarded TUI case, agent arguments/stdin/TTY case, policy-specific TLS binding case, and legacy delegation coverage kept by the pilot. Keep `test_provider_uses_real_proxy_and_cleans_resources` because `test_guard.py` instantiates it by name. Use the reference's case map for redundant tests and repair any links to moved coverage.
- Give each runtime run a unique workspace name and scope cleanup assertions to that run. Use the native runner volume for `TMPDIR` where the engine must resolve a staged CA path. Check the qualification probe's scratch tree and the runner's Podman endpoint handling against the pilot fixes. Carry an endpoint fix only if the existing path fails in this session.

### Run independent checks concurrently

After image preparation, run static checks and host unit checks in parallel with the runtime modes. Assign independent suites or log review to GPT Luna when the apply environment exposes it. Check the actual model selection and record any fallback. Run independent processes directly if the model is unavailable so verification can proceed.

Run the five runtime modes in parallel where their engines, mutable image tags, and scratch paths are independent. If the modes share one engine, keep setup and image mutations apart from competing work on the same tags. Run the remaining modes in waves sized to the session's resources. Verify subagent reports against their logs, record which modes shared an engine, and rerun any contention failure alone.

## Risks / Trade-offs

- Missing qualified installation inputs can stop every restricted test. Verify the fixture inventory against `SHARED_CODE` and the profile's installation paths before running runtime modes.
- A session without nested rootless Podman or delegated controllers can leave engine and budget cases unavailable. Record the observed failure or skip, plus the host follow-up, and fix failures attributable to this adoption.
- A documentation row can overstate support. Record only the tag, environment, and results supported by the validation log. The central table is updated by the dependent reference change.

## Migration Plan

Once deployed, rerun guided setup to prepare the updated guard and images and obtain a fresh local qualification for restricted modes. Use reviewed standalone recipes and operator-registered mirror profiles where a bundled catalog was previously used. If release rollback is needed, select the previous protected installation and artifacts together so its guard, policy, and qualification match.
