# Proposal

## Why

`hull-core` released the shared components as `hull-ref-13` (commit `48971b7`).
This Antigravity wrapper adopts that tag on `adopt-hull-ref-13` with
`tools/propagate.py`, together with its manifest, rendered guides and current-state
references. Eight reference changes fall in the range. Five change capabilities
this wrapper declares (`dependency-mirror`, `macos-launcher`, `shared-launcher`,
`windows-launcher`, `container-isolation`, `runtime-image`, `toolchain-library`);
`align-openspec-toolchain-docs`, `prepare-hull-ref-13` and
`trim-wrapper-readme-notes` change no capability declared here and need no delta.

Two migrations are owned by the wrapper and must ship with the shared code.
OpenSpec is no longer a pinned image input: it comes from the operator-managed
toolchain library, and the image and its tests must assert its absence. The
`agent_help` hook is gone: its exact text becomes the static `agent/help.txt`
that the documentation renderer prints in every entry's help.

## What Changes

- Adopt `hull-ref-13` from `hull-ref-12`: copy the changed and added shared
  files (`network/hull-fetch`, `setup/acl.py`, `setup/netlog.py`,
  `setup/family-paths.json`, the help fixtures and tests), move the
  `tests/test_reference_copy.py` manifest and tag references, and re-render the
  README, guides and help from the reference templates.
- Move the `HULL_COBALT_YOLO` and `GEMINI_API_KEY` help text verbatim from
  `agent_help()` in `agent/launcher.sh` into the LF/ASCII `agent/help.txt`,
  delete the hook, and render `help/` again with `tools/render_docs.py`.
- **BREAKING** Remove the bundled OpenSpec CLI from the image: drop
  `ARG OPENSPEC_VERSION`, the `NODE_EXTRA_CA_CERTS` export used only by that npm
  step, the `@fission-ai/openspec` install and the `openspec --version` build
  check from `Containerfile`. Keep the pinned base digest, the Debian HTTPS
  bootstrap and package list, the optional `build-ca` secret for the agy
  download, and the pinned agy release artifact and SHA-512 values. Update
  `tests/test_image_pins.py`, `tests/image-smoke.sh` and `tests/test_runtime.py`
  to assert that `openspec` is absent.
- Refresh wrapper-owned lists and expectations made stale by the added shared
  files: skip the cross-product family-paths table in the per-wrapper literal
  scan, update the image-input rule in `AGENTS.md` and the help section label
  expected by `tests/test_setup_wrapper.py`.
- Take the applicable deltas from `add-project-egress-acls` (project ACL `web`
  routes use the read-only mirror rules), `expand-hull-help` (help without a
  machine, management-command help, bounded hooks and static agent help),
  `move-openspec-to-toolchain` (the image installs no OpenSpec, schema 3 recipes
  with state and `check`), `use-notmpcopyup-for-ephemeral-home` (ephemeral home
  starts empty) and `use-powershell-toolchain-and-fix-pssa` (offline PowerShell
  image selection and analyzer checks).
- Record the checklist, its reference evidence, the unavailable runner modes and
  the pending host/Apple Silicon/Windows follow-ups in `docs/validation.md`.

## Capabilities

### New Capabilities

None. The reference-only capabilities (`project-egress-acl`,
`egress-traffic-log`, `wrapper-help`, `toolchain-state`, `reference-propagation`)
are not declared by this wrapper; the adopted shared code and rendered guides
carry their behavior here.

### Modified Capabilities

- `container-isolation`: an ephemeral home starts empty with `notmpcopyup`; no
  capability is added for an optional tool.
- `dependency-mirror`: approved read-only routes include active project ACL
  `web` routes.
- `macos-launcher`: help without a machine, management-command help and a bare
  `--help` reaching the session command.
- `runtime-image`: no OpenSpec CLI or other npm package in the image; the agy
  artifact and base digest stay pinned and verified over HTTPS.
- `shared-launcher`: bounded hooks, static agent help text and the PowerShell
  toolchain analyzer check.
- `toolchain-library`: schema 3 recipes, `check` before `add`, and state in saved
  recipes.
- `windows-launcher`: help without a machine and management-command help.

## Impact

Shared code and tests, the manifest and rendered docs, `Containerfile`, the
image and wrapper tests, `agent/`, `AGENTS.md` and `docs/validation.md`.
Existing installations, images and state are untouched; the operator rebuilds
the image and refreshes the protected release through setup. The runner modes
need absent local images and cannot be exercised in this session; they remain
pending on WSL/native Linux.
