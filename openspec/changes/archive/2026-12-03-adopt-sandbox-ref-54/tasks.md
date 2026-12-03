# Tasks

## 1. Adopt the tagged shared files

- [x] 1.1 Run `python3 -IB tools/propagate.py <Antigravity checkout> sandbox-ref-38 sandbox-ref-54` from the reference against a clean target. Confirm the old manifest, target commit, planned 36 edits, three additions, 12 deletions, and the adoption checklist. Apply the plan on `adopt-sandbox-ref-54` and verify the resulting manifest with `tests.test_reference_copy`.
- [x] 1.2 Copy the tagged Bash entry under Antigravity's name, including Darwin dispatch. Compare both thin entry scripts with the tag and run `bash -n` on the Bash entry.

## 2. Migrate the wrapper guides and tests

- [x] 2.1 Preserve Antigravity's operator and pin-maintenance guidance in the rendered guides, existing contracts, and `agent/readme-notes.md`. Record where the old README sections moved. Update `AGENTS.md` and stale links. Verify with `python3 -IB ../sandbox-container/tools/render_docs.py --target . --tag sandbox-ref-54 --check` and the wrapper's documentation and image-pin checks where present.
- [x] 2.2 Restrict `--wrapper` to the wrapper test module and remove `--shared`. Align the retained network cases with `docs/launcher-test-map.md` and preserve the provider harness method used by the guard suite. Build the restricted fixture from `SHARED_CODE` and Antigravity's required install inputs. Verify its inventory with the wrapper's network installation test or equivalent fixture assertion, and verify runner selection with `--wrapper`.
- [x] 2.3 Give runtime workspaces unique names, scope cleanup assertions to their run, and set `TMPDIR` to the native test volume for unrestricted sessions. Apply the qualification scratch or runner socket migration where the existing fixture needs it. Verify the default runtime, network runtime, and qualification-probe wrapper cases on the new layout.
- [x] 2.4 Validate all Antigravity deltas with `openspec validate adopt-sandbox-ref-54 --strict`. Review the merged requirements for the Antigravity provider default, authentication, and disposable test state.

## 3. Verify and record the adoption

- [x] 3.1 Prepare the pinned Antigravity runtime and guard toolchain images. Follow the generated checklist for the engine image when the session supports nested rootless Podman. Record the prepared image IDs, build-inputs hash, and any unavailable prerequisite.
- [x] 3.2 Run the checklist from `tools/propagate.py <Antigravity checkout> sandbox-ref-38 sandbox-ref-54 --checklist`. Use GPT Luna for independent suites and log checks when that model is available. Run host unit tests with private executable scratch storage, static and render checks, and `--setup-runtime`, `--qualification`, `--wrapper`, the default mode, and `--network`. Parallelize independent checks according to the design, confirm results from the logs, and rerun shared-engine contention failures alone. Record the actual model, shared-engine groups, selected checklist and map digest, command results, unavailable checks, and follow-up in `docs/validation.md`.
- [x] 3.3 Update Antigravity's own contract adoption and enforcement row with the observed results. Copy the reference row as prescribed by the propagation procedure. Verify the parity entry against the manifest and dated validation record. Complete the Antigravity adoption through its repository workflow so the reference change can use its final row.

## Follow-up after closure

- On WSL or the native Linux host, from `sandbox-container`, run `bash tools/adoption-run.sh ../antigravity-container sandbox-ref-38 sandbox-ref-54`.
- Run `tools/windows-validate.ps1` on Windows PowerShell 5.1 from the reference checkout and the Antigravity checklist in `docs/macos.md` on Apple Silicon.
- Record the operator-run Google account and Gemini API-key acceptance according to Antigravity's validation guide.
- Apply `refresh-wrapper-parity-ref-54` in the reference repository using Antigravity's completed adoption record.
