# Design

## Context

Antigravity adopts `sandbox-ref-37` (`be37568`) through `tests/test_reference_copy.py`. Its local `main` is clean and one commit ahead of `origin/main`. That commit, `3f721d6`, records Claude on `sandbox-ref-38` and copies the reference's `sandbox-ref-38` parity row. See proposal.md for the motivation.

The dry run of `python3 -I tools/propagate.py ../antigravity-container sandbox-ref-37 sandbox-ref-38` from `sandbox-container` accepts the checkout as an unforked adopter. It reports:

- 13 modified, 4 added, 0 removed and 0 not adopted files;
- tag rewrites in `README.md` (1), `AGENTS.md` (2), `docs/setup.md` (2) and `docs/network-contract.md` (3, 12 kept);
- one reference change, `fix-go-mirror-and-toolchain-catalog`, with specs `dependency-mirror`, `toolchain-library` and the reference-only `mirror-validation`;
- the checklist `--shared`, `--setup`, `--setup-runtime` and `--qualification`, which needs the images `localhost/antigravity-cli:latest` and `localhost/antigravity-guard-toolchain:development`.

Observations that shape the approach:

- The tagged shared files contain none of Antigravity's identifiers (`antigravity`, `agy`, `gemini`), so the literal scan in `tests/test_alignment.py` stays clean.
- `network/revisions.py` and `network/mux.py` are outside the range, so mux protocol 2 and guard revision `abi3-seccomp-mux-v2` stay as they are.
- The runtime `Containerfile` copies no `setup/` file. The proxy image comes from the shared `network/Containerfile`, which already copies `network/mirror*.py`.
- The installer reads the new catalog files from `setup/common.py` `MANIFEST`, which is shared.
- `tests/test_network_runtime.py` copies `setup/mirror-catalog/` with `shutil.copytree`.
- The `--shared` list in `tests/run-runtime.sh` already names `test_dependency_mirror`, `test_mirror_profiles` and `test_toolchains`.
- Antigravity's `dependency-mirror` requirements match the reference's `sandbox-ref-37` text byte for byte. In `toolchain-library`, the three affected requirements match in content but differ in style: they have blank lines after headings, and one scenario uses the command `antigravity-container`.
- The session's image store holds `localhost/docgen:1.0.0` (Python 3.12.3), Rocky Linux 9 `c7307cfbcff9` (Python 3.9.25) and the two systemd toolchain images. It does not hold the Antigravity runtime, guard-toolchain or analyzer images. Host Python is 3.11.2.

## Goals / Non-Goals

**Goals:**

- Adopt the 17 shared files byte for byte through `tools/propagate.py --apply`, with no Antigravity code or build-context edits.
- Keep every published tag statement true after the rewrite, and describe the new mirror and toolchain behavior in Antigravity's own wording.
- Close the change in the working session, with every session-supported check recorded.

**Non-Goals:**

- Propagating `sandbox-ref-38` to the other wrappers, which are handled by their own changes and sessions.
- Copying the reference-only `tools/mirror-validate.{sh,ps1}`, `tests/test_mirror_validate.py` or the `mirror-validation` spec into Antigravity.
- Running the pending `sandbox-ref-37` host follow-ups; they stay listed in `docs/validation.md`.

## Decisions

1. **Path-limited stash around `--apply`.** `propagate.py --apply` refuses a dirty tree and creates the branch `adopt-sandbox-ref-38` from the current `HEAD`. The steps are:
   - stash only `openspec/changes/adopt-sandbox-ref-38/`;
   - apply from `sandbox-container`;
   - pop the stash on the new branch.

   The branch starts from local `main`, so it includes `3f721d6`.

   Alternative rejected: copying files onto a hand-made branch. That bypasses the tool's fork, manifest and document guards. The same procedure served the `sandbox-ref-37` adoption.

2. **No wrapper code, build or runner edits.** The facts in Context show that every new file reaches the installation, the proxy image and the synthetic installation without wrapper changes. `tests.test_image_pins` and `tests.test_alignment` confirm this after the apply.

   Alternative rejected: adding the catalog files to Antigravity fixtures explicitly. That would duplicate the shared `MANIFEST`.

3. **Keep the tool's tag rewrites and review each one.** After the move to `sandbox-ref-38`, each rewritten statement stays true:
   - `docs/setup.md` "`sandbox-ref-38` uses mux protocol 2 …": the revisions are unchanged;
   - `AGENTS.md` "`sandbox-ref-38` requires matching mux protocol 2 …": the revisions are unchanged;
   - `README.md` "When upgrading to `sandbox-ref-38`, rerun `--container-setup` and approve the image refresh": the proxy image changes;
   - the shared-file lists in `AGENTS.md` and `docs/setup.md`.

   A rewrite that turned false would be corrected in Antigravity's own prose, not by reverting the tool's edit.

4. **Port the reference's operator guidance into Antigravity's condensed style.** Antigravity's `docs/setup.md` "Dependency mirror profiles" section is shorter than the reference's.

   The section gains:
   - the optional Go `sumdb` origin and why `https://proxy.golang.org/` needs it;
   - the local `supported` answer and strict-ancestor `404` probes;
   - the sample `proxy.golang.org` + `sum.golang.org` profile from the reference;
   - the four opt-in profiles;
   - the warning rule: warnings for `.sandbox-mirrors.json` only;
   - refreshing installed catalog toolchains with `--container-toolchain add <name>`.

   `README.md` lists the new catalog profiles next to `al2023`.

   The reference-only RPM fixture and Molecule paragraphs are not ported, and no `SANDBOX_CONTAINER_` name enters Antigravity prose.

5. **Spec deltas follow the reference text with Antigravity's form.**
   - `dependency-mirror` uses the reference delta verbatim.
   - `toolchain-library` takes the reference's `sandbox-ref-38` requirement text. It keeps Antigravity's heading spacing and the `antigravity-container` command in the Windows scenario.
   - Every existing scenario survives, and each description stays at or under 500 characters.
   - The sync is checked against `openspec archive --yes` in a scratch copy.

6. **Validation sweeps follow the reference's `sandbox-ref-38` session.**
   - **Host Python 3.11.2:**
     - `test_reference_copy`, `test_alignment`, `test_image_pins` and `test_dependency_mirror`, including the real `npm` case;
     - a protected temporary release check that lists and installs the four new catalog profiles with `default: false`.
   - **`localhost/docgen:1.0.0`:** full unit discovery as UID 1000 on a private `0700` tmpfs, with the HOME under it.
   - **Rocky 9:** the host-side modules. For `test_dependency_mirror`, run only `RequestTests`, `UpstreamTests`, `VerifiedUpstreamTests` and `CacheTests`, because `ConfinedTransportTests` uses Python 3.11 `asyncio.timeout` APIs that only the runtime has.

## Risks / Trade-offs

- **[Risk] Forward incompatibility of the `sumdb` field.** A `sumdb`-bearing Go profile in the shared mirror library is rejected by installations still on `sandbox-ref-37`, including other wrappers not yet adopted. → **Mitigation:** document the setup refresh. Rollback to the retained release requires removing such profiles.
- **[Risk] Stale toolchain metadata.** Installed catalog toolchains keep their old notes and empty `registries`. → **Mitigation:** document `--container-toolchain add <name>` as the refresh.
- **[Risk] Runner modes cannot run in the session.** The Antigravity runtime and guard images are absent, so the checklist modes cannot run here. → **Mitigation:** record them as unavailable with the reason, cover their credential-free modules in the unit sweeps, and list `tools/adoption-run.sh` and `tools/mirror-validate.{sh,ps1}` as follow-up after closure.
- **[Risk] Parallel work on the same tag.** Other sessions may adopt `sandbox-ref-38` in sibling wrappers at the same time. → **Mitigation:** this change edits only `antigravity-container`. Parity rows are copied to other repositories only after merge, as a separate step.

## Migration Plan

1. Apply the shared delta and the documentation, spec and validation updates on `adopt-sandbox-ref-38`.
2. Close in the session.
3. Archive and sync the specs, commit, and merge `--no-ff` into `main` when the operator asks.
4. Operators pull `main` and rerun `--container-setup` on Linux or WSL, or `--container-install` and `--container-setup` on Windows, approving the image refresh so the proxy image and the release catalogs update.
5. Rollback uses the retained previous release with its matching proxy image, after removing any Go profile that declares `sumdb`.
