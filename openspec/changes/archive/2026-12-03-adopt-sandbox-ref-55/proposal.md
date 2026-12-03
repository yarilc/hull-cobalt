# Proposal

## Why

`antigravity-container` pins `sandbox-ref-54` (`c712cd3`), where every `--container-setup` run walks through the full questionnaire, asks the provider or mirror acknowledgement again, and on Windows and macOS asks for Linux machine paths. `sandbox-ref-55` (`2239158`) makes routine setup a short basic workflow, moves the full questionnaire to `--container-advanced-setup`, and keeps per-mode acknowledgements in the protected installation. Antigravity needs this adoption, plus its own contract, tests and guide, because the change moves its interactive Google sign-in offer out of routine setup and turns on `agy` permission bypass by default.

## What Changes

- **Shared files and manifest.** Adopt the 9 shared files that `sandbox-container` tag `sandbox-ref-55` (`22391588aaca1e6d65092c23850324059a534f8a`) changes, through `tools/propagate.py --apply`: `launcher/core.sh`, `launcher/macos/entry.py`, `launcher/macos/guest.py`, `launcher/windows/core.ps1`, `setup/launch.py`, `setup/setup.py`, `tests/test_macos_launcher.py`, `tests/test_setup.py` and `tests/windows/shim_tests.ps1`. The adoption adds, removes and leaves unadopted no shared files. Move `tests/test_reference_copy.py` and the current-state references in `AGENTS.md`, `docs/setup.md` and `docs/network-contract.md` to `sandbox-ref-55`.
- **BREAKING** `--container-setup` becomes the basic setup workflow:
  - It selects `provider` mode with the `account` method (`google-account`), or keeps a saved `gemini` method.
  - It enables `ANTIGRAVITY_YOLO`, so managed launches add `agy --dangerously-skip-permissions`.
  - It asks only for the agent memory, CPU and process limits (`4g`, `2`, `512`) and for optional host CA trust (default `no`, bundle `/etc/ssl/certs/ca-certificates.crt`).
  - On a fresh install it uses the shared `~/.gemini`, the current workspace and the default paths.
  - It requires a verified same-host Unix Podman service and stops with guidance when there is none.
  - It applies the displayed plan with an artifact refresh, without separate refresh or apply questions.
  - It does not offer the interactive sign-in. It reports authentication as pending and names the command to start for sign-in inside `agy`: the managed command, the Mac command or `antigravity-container.ps1`.
- Add `--container-advanced-setup` on Linux, macOS and Windows. It keeps the full questionnaire, the saved mode, budget and lifetime proposals, the optional `podman.socket` activation or explicit unrestricted fallback, the separate refresh and apply questions, and the `Run Antigravity account sign-in now?` offer. Both commands record the explicit `provider` and `mirror` acknowledgements independently in `<installation>/network-acknowledgements.json` and share them. Windows `--container-install` runs basic setup, and the installed copy keeps both setup commands.
- **Documentation.** Re-render `README.md`, `docs/macos.md` and `docs/windows.md` from the `sandbox-ref-55` templates. Update Antigravity-owned `docs/setup.md` for basic and advanced setup, `ANTIGRAVITY_YOLO`, persistent acknowledgements, where sign-in is offered and the Windows install flow. Update the new-user line in `AGENTS.md`. Record the verification in `docs/validation.md` and Antigravity's parity row in `docs/network-contract.md`.
- **Antigravity-owned setup tests.**
  - `tests/test_setup_wrapper.py`: route the full-questionnaire PTY tests to `--container-advanced-setup`. Restructure the Antigravity-only mirror acknowledgement test for persistent acceptance. Cover both flags in the standalone, mixed-argument and help checks. Add basic PTY coverage for Antigravity's `provider`/`account`/`google-account`/YOLO plan, acknowledgement reuse after a failed refresh, refusal without a service, and the pending sign-in instruction without a prompt on Linux and Windows.
  - `tests/test_setup_runtime.py`: drive `--container-advanced-setup`, and answer the acknowledgement only while it is not recorded.
  - `tests/test_runtime.py` keeps its native-volume `TMPDIR`, which already satisfies `fix-runtime-ca-staging-path`.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `container-setup`: basic and advanced workflows, fixed basic resource and CA defaults, persistent per-mode provider and mirror acknowledgements, a verified service for basic setup, `ANTIGRAVITY_YOLO` in basic setup, automatic refresh and apply in basic setup, and the `account` sign-in offer limited to advanced setup.
- `agent-authentication`: guided sign-in starts from `--container-advanced-setup`, and basic setup names the command that starts it.
- `container-launcher`: the wrapper handles `--container-advanced-setup` as a container option.
- `macos-launcher`: both setup commands are dispatched into the selected Apple Silicon Podman Machine guest and described in help, and the managed Mac command is installed after either one succeeds.
- `windows-launcher`: both setup commands are dispatched into the selected WSL distribution's systemd namespaces, advanced setup identifies machine paths, and Windows help lists both.
- `windows-installation`: `--container-install` runs basic setup, and both setup commands work from `%LOCALAPPDATA%\Programs\antigravity-container`.

## Impact

**Changed:**
- 9 shared files (`launcher/`, `setup/`, `tests/`) and `tests/test_reference_copy.py`;
- rendered `README.md`, `docs/macos.md` and `docs/windows.md`;
- Antigravity-owned `docs/setup.md`, `AGENTS.md`, `docs/network-contract.md` and `docs/validation.md`;
- Antigravity-owned `tests/test_setup_wrapper.py` and `tests/test_setup_runtime.py`;
- the six capability specifications listed above.

**Unchanged:**
- `antigravity-container.sh` (already the `sandbox-ref-55` Bash entry, Darwin dispatch included) and `antigravity-container.ps1`;
- `Containerfile`, `container-entrypoint.sh`, `.containerignore`, `agent/profile.json`, `agent/policies/default.json`, `agent/launcher.sh` and `agent/readme-notes.md`;
- `tests/test_runtime.py`, `tests/run-runtime.sh`, `tests/test_wrapper.py` and `tests/test_network_runtime.py`;
- `sandbox-container` and the sibling wrappers. Copying the parity row to them stays follow-up after the wrapper adoptions.
