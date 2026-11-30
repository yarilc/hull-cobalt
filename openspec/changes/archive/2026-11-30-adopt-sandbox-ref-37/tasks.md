# Tasks

Run the checks supported by the working session and record their results in `docs/validation.md`. Record environmental exclusions with their reasons and move them to post-closure verification. Use private executable test storage and credential-free fixtures.

## 1. Adopt the shared reference

- [x] 1.1 Preserve the planning directory, for example with a path-limited stash, while preparing the clean Antigravity checkout. From `sandbox-container`, rerun `python3 -I tools/propagate.py ../antigravity-container sandbox-ref-36 sandbox-ref-37` and then run it with `--apply`. Restore the artifacts on the branch created by the tool. Verify 33 shared updates, 10 additions and zero removals, the manifest's tag and commit `be3756828e78aef03770ad8ad9d273051bfe2311`, and byte equality of the thin Windows entry and `.gitattributes`. Run `tests.test_reference_copy` and `tests.test_alignment`.

## 2. Align Antigravity's build and runtime fixtures

- [x] 2.1 Include `network/revisions.py` in the runtime `Containerfile` and `.containerignore`. Apply the reference build-context checks to Antigravity's `tests/test_image_pins.py` and extend `test_build_context_allows_only_required_inputs` in `tests/test_runtime.py` to copy and verify the revision module and exclude unrelated inputs. Run the image-pin suite and the build-context runtime case when its engine and image are available.
- [x] 2.2 Extend the synthetic installation in `tests/test_network_runtime.py` with `setup/mirrors.py` and `setup/mirror-catalog/`. Change its readiness protocol mutation from `mux=2` to `mux=1`. In `tests/test_setup_runtime.py`, update both guard revision assertions to `abi3-seccomp-mux-v2` and strip the tagged ` tls={ENFORCEMENT}` readiness marker in the stale-proxy test. Assert the mutations alter the inputs. Check discovery and run the affected readiness and rollback cases when supported.
- [x] 2.3 Add `test_dependency_mirror` and `test_mirror_profiles` to the explicit `--shared` module list in `tests/run-runtime.sh`. Verify the script with `bash -n` and run the mirror and profile suites, including their local fixture checks for read-only routes and multiple approved prefixes.

## 3. Update setup acceptance and operator guidance

- [x] 3.1 Update the answer helpers in `tests/test_setup_wrapper.py` and `tests/test_setup_runtime.py` for mirror acknowledgement and a private runtime directory without provider authentication prompts. Exercise acknowledgement and refusal in the setup fixtures. Extend the saved-mode matrix to cover mirror and verify that an empty override selects the provider default, while an invalid override lists all four modes. Run `tests.test_setup_wrapper` and the supported wrapper and setup runtime cases. Keep the existing account, Gemini and failed-activation assertions.
- [x] 3.2 Update `README.md`, `docs/setup.md`, `AGENTS.md` and `docs/network-contract.md` for the mode and disclosure, provider coexistence, protected catalog and custom profile import, `.sandbox-mirrors.json`, toolchain selection, client settings and image refresh on Linux and Windows. Compare the published management examples with wrapper help and the tagged setup behavior. Verify the descriptions retain the provider default, Google profiles and Antigravity state and permission controls.

## 4. Verify and record the integration

- [x] 4.1 Run the propagation checklist supported in the session. It selects `--shared`, `--setup`, `--setup-runtime`, `--qualification`, `--wrapper`, the default runtime suite, `--network-policy`, `--mux`, `--guard` and `--network` in `tests/run-runtime.sh` and names `localhost/antigravity-cli:latest` and `localhost/antigravity-guard-toolchain:development`. Run host or private-storage unit checks for affected suites when their runner is unavailable, and run the supported ShellCheck and PowerShell checks. Verify `git diff --check`, strict OpenSpec validation and a projected spec sync against the Antigravity baseline. Check that the full existing requirement scenarios and the engine capability label survive.
- [x] 4.2 Fill the adoption record in `docs/validation.md` with the tag, actual results, counts, skips, limitations and pending host checks. Copy the reference row and update Antigravity's row in `docs/network-contract.md`, retaining the historic results. Verify the parity table shape and that its new claims match the validation record.

## Follow-up after closure

- After the adoption is merged into `main`, copy Antigravity's updated parity row to the reference and sibling wrappers through the cross-repository parity workflow.
- After refreshing prepared images on WSL or native Linux, run `bash tools/adoption-run.sh ../antigravity-container sandbox-ref-36 sandbox-ref-37` and `bash tools/mirror-validate.sh ../antigravity-container` from `sandbox-container`. Include provider and mirror coexistence, and require nested coverage when the systemd toolchains are prepared.
- After refreshing prepared images on Windows, run the reference's `.\tools\windows-validate.ps1 -Checkout <Windows checkout>` on Windows PowerShell 5.1 and `.\tools\mirror-validate.ps1 -Checkout <Windows checkout>` on Windows PowerShell 5.1 and PowerShell 7. Record the Windows drive import and the real mirror and nested results exercised on each host.
- Record each host result in the validation record and parity table. Track any defect found in post-closure runs in a separate change.
