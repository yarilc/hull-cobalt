# Design

## Context

`hull-ref-13` is `48971b7ecd5998328dcd66708fbf36cf75eba4d7`. The release adds
project egress ACLs and a traffic log, schema 3 toolchain recipes with persistent
state, a new common help layout and a mux/guard refresh; it moves OpenSpec out
of every image and removes the `agent_help` hook. The propagation plan's
checklist map is `tools/test-areas.json sha256
1eb6b04bd0d60a1f72a7dbbddc6e905662c040f3b5a92f2ec66002c7365dbbd4`.

## Goals / Non-Goals

**Goals:** adopt the tag with the shared files byte-identical to the reference,
keep the wrapper-owned migrations on the same branch, and synchronize the
applicable capability deltas into the main specs through the archive.

**Non-Goals:** changing the runner or reintroducing `--shared`; forking a shared
file; touching `hull-core` or another wrapper; rewriting history in
`docs/validation.md`, `CHANGELOG.md`, archived changes or parity history cells;
running the credentialed operator checks in this session.

## Decisions

- **Plan first, then wrap.** Run `tools/propagate.py` as a dry run, compare it
  with the recorded plan, apply it on `adopt-hull-ref-13`, then review every
  `review:` line. Only hand-written lists that added shared files make stale
  are edited: the literal scan skips the cross-product `setup/family-paths.json`,
  the image-input rule in `AGENTS.md` drops the OpenSpec pin, and the setup
  wrapper help assertion follows the new `Session options:` heading.
- **Help text stays verbatim.** The `printf` text of `agent_help` becomes
  `agent/help.txt` with real LF newlines and no escapes. `render_docs.py` puts
  it into every `help/*.txt` after the common variables; the alignment test
  rejects any remaining hook. Agent-specific names stay native (`agy`,
  `HULL_COBALT`, `.gemini`, `GEMINI_API_KEY`).
- **OpenSpec leaves the image.** `OPENSPEC_VERSION`, the npm install, its
  `NODE_EXTRA_CA_CERTS` export and the build-time version check are removed.
  The Debian package list, HTTPS bootstrap, base digest and optional `build-ca`
  secret are unchanged; `agy` is still installed from its SHA-512-verified
  release artifact. Image-pin, image-smoke and runtime tests assert absence.
- **Spec deltas.** Take only the capabilities present in this wrapper's
  `openspec/specs/`. `Bounded agent hooks` and `Static agent help text` are
  ADDED because the target shared-launcher spec has no such requirement;
  `agent/help.txt` is the single rendered source. The reference's
  `project-egress-acl`, `egress-traffic-log`, `wrapper-help`, `toolchain-state`
  and `reference-propagation` capabilities are skipped. The agy CLI has no
  command sandbox, so that scenario is replaced by `agy` running without
  capabilities and without a bus or keyring.
- **Evidence before closure.** Shared checks and the credential-free image,
  wrapper and setup-wrapper suites run in the working session. Failures that
  reproduce on `main` are pre-existing platform limits: the restricted platform
  lacks a usable Landlock ABI/rootless engine and the host kernel denies
  `AF_UNIX` sockets. Images are absent and `podman` cannot pull from
  `localhost`, so the five runner modes are unavailable, not change failures.

## Risks / Trade-offs

- [An adopted shared file mentions a product name] → The literal scan excludes
  `setup/family-paths.json` by name; the alignment test still compares it with
  the sibling checkouts.
- [A sibling wrapper is mid-adoption] → The family-table test can transiently
  report Amber's legacy `.config/openspec`; no sibling checkout is modified.
- [Image-dependent checks cannot run here] → Record them as unavailable and
  keep the native Linux, Apple Silicon and Windows checks pending after closure.
