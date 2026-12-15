# Proposal

## Why

`hull-core` released `hull-ref-18` (merge commit `6f3611f`). Since `hull-ref-17`, it completed the four-class storage program:

- `storage-classes-foundation` separates session storage into `persistent` (host), `cache` (native Linux guest, isolated per canonical project and state scope at `/hull-cache`, `HULL_CACHE_DIR`), `scratch` (native Linux guest, per session and crash-reconciled, at `/hull-scratch`, `HULL_SCRATCH_DIR`, and the ephemeral `/hull-home`), and bounded `memory` `tmpfs` (`/tmp` 128 MiB, `/var/tmp` 64 MiB, `/run` 32 MiB). It adds the profile fields `native.cache_dirs` and `native.scratch_dirs`, isolated-mode `.cache` and `.npm` guest overlays, and the centralized read-only `<P>_AGENTS_DIR=1` opt-in.
- `trusted-mirror-cache` backs the egress proxy cache on native Linux guest storage, mounted only in the proxy container.
- `guest-storage-hygiene` adds `--hull-cache list|prune` (`setup/cache.py`) and launcher-only cache metadata outside container mounts.

This wrapper copies the shared code byte for byte from the adopted tag, so its wrapper-owned agent part, guides, runtime tests and specifications must follow.

## What Changes

- Adopt `hull-ref-18` from `hull-ref-17` with `tools/propagate.py`. It copies the shared files, adds `setup/cache.py`, `tests/test_cache.py` and the fixture `help/cache.txt` files, updates `tests/test_reference_copy.py`, and re-renders `README.md`, `docs/{linux,macos,windows,mirrors,security,toolchains}.md` and `help/{main,cache}.txt`.
- Declare `AGENT_CACHE_DIRS=()` and `AGENT_SCRATCH_DIRS=()` in `agent/launcher.sh`: the Antigravity profile declares neither field. It keeps `native.exec_tmp`, which `agy`'s native components need.
- Replace the short SELinux paragraph of `docs/setup.md` with the reference's paragraph, keeping the sentence that points to the macOS guide, and describe the executable guest-scratch ephemeral home in `docs/antigravity.md`.
- Update `tests/test_runtime.py` for the new `tmpfs` sizes and for the executable, private `0700` guest-scratch `/hull-home`, which is no longer a `tmpfs`.
- Keep the guest cache and scratch of `tests/test_wrapper.py` on native storage when `HULL_TEST_TMPDIR` lies on a host share, and keep the qualification probe's guest storage below its fixture home, as the reference's tests do.
- Sync the wrapper specifications with the reference and add the `storage-classes` and `guest-cache-management` capabilities.

## Capabilities

### New Capabilities

- `storage-classes`: the four storage classes, project- and state-scoped guest cache, per-session guest scratch with crash reconciliation, profile guest cache and scratch directories, the read-only global skills opt-in, the trusted mirror cache and launcher-only cache metadata.
- `guest-cache-management`: the `--hull-cache list|prune` host command.

### Modified Capabilities

- `container-isolation`: `Launch inputs on SELinux hosts`, `Ephemeral home disables image copy-up` and `Terminal-compatible device mounts` move to the scratch and cache labels, the guest-scratch home and the new `tmpfs` sizes.
- `container-setup`: `Protected complete installation`, `Persistent non-secret managed launch preferences` and `Setup labels wrapper-owned directories on SELinux hosts` cover `shared/acl/`, `shared/.agents`, `--hull-cache` and the guest cache roots.
- `dependency-mirror`: `Bounded mirror cache` is modified; `Bounded metadata rewrite concurrency and strict route/header parsing` is added.
- `macos-launcher`: `Protected managed installation in the guest`, `Workspace mapping and entry protection`, `Host data directory handoff on macOS` and `Local machine selection` follow the reference.
- `network-egress`: `Single protected agent profile` lists the new profile fields; `Qualification preflight resolves host-backed state and guest storage` is added.
- `shared-launcher`: `Antigravity agent launcher part` and `Bounded agent hooks` are modified; `Guest storage in the shared core` is added.
- `windows-launcher`: `Host-verified Windows NTFS sandbox data directory`, `State mounts stay clear of machine and shared data` and `Windows management command help` follow the reference.
- `workspace-mounts`: `Read only system and temporary storage` moves to the new sizes and the guest storage mounts; `Dedicated executable scratch and noexec cache` is added.

## Impact

- **Changed by tag:** the shared `launcher/`, `network/`, `setup/` and test files listed by the propagation plan, `tests/test_reference_copy.py`, the rendered guides and help, the new `setup/cache.py`, `tests/test_cache.py` and fixture `help/cache.txt` files, and the reference mentions in `AGENTS.md`.
- **Changed locally:** `agent/launcher.sh`, `docs/setup.md`, `docs/antigravity.md`, `tests/test_runtime.py`, `tests/test_wrapper.py`, `docs/network-contract.md`, `docs/validation.md` and `openspec/specs/`.
- Sessions keep the executable ephemeral home on per-session guest scratch instead of RAM, and the temporary `tmpfs` mounts shrink to 128, 64 and 32 MiB.
