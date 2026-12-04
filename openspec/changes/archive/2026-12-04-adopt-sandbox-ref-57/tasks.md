# Tasks

## 1. Adopt the tagged qualification fix

- [x] 1.1 Run the propagation dry run from `sandbox-container`, then apply `sandbox-ref-56 -> sandbox-ref-57`. Temporarily move the planning directory out of the checkout for the clean-tree check and restore it on success or failure. Verify that branch `adopt-sandbox-ref-57` contains the exact tagged copies of `network/qualification_records.py` and `tests/test_qualification.py`, and that the manifest pins `f09d90b3e4d3a397a811429db69a77bbf476b805`. Run the listed host tests `tests.test_reference_copy`, `tests.test_alignment`, and `tests.test_agent_profile` with private workspace scratch storage.
- [x] 1.2 Review the current references in `AGENTS.md`, `docs/setup.md`, and `docs/network-contract.md`. Describe the qualification CA staging in setup guidance, copy the reference parity row, and retain prior validation history. Verify the generated README with `python3 -I ../sandbox-container/tools/render_docs.py --target . --tag sandbox-ref-57 --check`.

## 2. Verify Antigravity qualification

- [x] 2.1 Read the adopted propagation checklist and run `bash tests/run-runtime.sh --qualification`. Where the live prerequisites are unavailable, verify the Antigravity `google-account` and `gemini-api` identities with simulated engine replies. Check the digest from the private read-only mount, cleanup after the probe, and the absence of a CA mount when trust is disabled. Record the commands, checklist map digest, results, environment limits, and [reference release evidence](../../../../../sandbox-container/docs/validation.md#release-sandbox-ref-57-2026-12-04) in `docs/validation.md`. Update Antigravity's parity row and verify `git diff --check` and `openspec validate adopt-sandbox-ref-57 --strict`.

## Follow-up after closure

- On the enforcing Apple Silicon Podman Machine, repeat Antigravity setup with host CA import enabled and verify a cold managed launch. Record the result against the `sandbox-ref-56` failure at `/qualification-ca`.
- On WSL or native Linux, run `bash tools/adoption-run.sh ../antigravity-container sandbox-ref-56 sandbox-ref-57` from `sandbox-container` with the prepared images.
- Include Antigravity's updated row in the cross-repository parity sync after the wrapper adoptions.
