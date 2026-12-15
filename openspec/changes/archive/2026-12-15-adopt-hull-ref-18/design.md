# Design

## Decisions

1. **Shared code stays byte-identical to `hull-ref-18`:**
   - `python3 -I tools/propagate.py ../hull-cobalt hull-ref-17 hull-ref-18 --apply` creates `adopt-hull-ref-18`, copies the shared files, adds `setup/cache.py`, `tests/test_cache.py` and the fixture `help/cache.txt` files, updates the manifest and the reference mentions, and re-renders the guides and help.
2. **The Antigravity profile declares no guest cache or scratch directory and keeps executable temporary storage:**
   - Antigravity keeps its state in `.gemini`, which stays persistent shared or isolated state, so `agent/profile.json` gains neither `native.cache_dirs` nor `native.scratch_dirs`.
   - `agent/launcher.sh` declares `AGENT_CACHE_DIRS=()` and `AGENT_SCRATCH_DIRS=()` explicitly, as the alignment test requires.
   - `native.exec_tmp` stays true because `agy` runs native components from temporary storage. With `hull-ref-18` it drops `noexec` from `/tmp` and the guest-scratch ephemeral home only; `/var/tmp`, `/run` and `/hull-cache` stay `noexec`.
3. **Wrapper-owned guides and tests follow the reference:**
   - `docs/setup.md` takes the reference's SELinux labeling paragraph and keeps its sentence pointing to the macOS guide; `docs/antigravity.md` describes the executable guest-scratch ephemeral home instead of the 512 MiB `tmpfs`.
   - `tests/test_runtime.py` checks the 128, 64 and 32 MiB `tmpfs` sizes and that `/hull-home` is an executable, private `0700` guest-scratch mount and not a `tmpfs`.
   - `tests/test_wrapper.py` points `XDG_CACHE_HOME` and `XDG_STATE_HOME` at a native temporary directory when its base lies on `virtiofs`, `drvfs`, `9p`, `vboxsf` or `fuse.osxfs`, as the reference's `tests/test_wrapper.py` does. The core refuses guest cache and scratch on host shares, and this session's `HULL_TEST_TMPDIR` must sit on the `virtiofs` workspace mount because `/tmp` is `noexec`.
   - The qualification probe test clears `XDG_CACHE_HOME` and `XDG_STATE_HOME`, as the reference's probe test does, because the offline gate accepts guest cache and scratch only below the probe's fixture home.
4. **Delta specs merge the reference changes into the wrapper's tailored requirements:**
   - Each requirement that `storage-classes-foundation`, `trusted-mirror-cache` or `guest-storage-hygiene` touched is merged three ways: base is the reference at `hull-ref-17`, ours is this wrapper, theirs is the reference at `hull-ref-18`.
   - Where the merge conflicts, the wrapper's wording stays and the reference's additions are applied to it. Antigravity-specific statements stay: the entrypoint, `native.exec_tmp`, the provider default and schema 3 preferences.
   - The reference's `Ephemeral constrained temporary storage` maps to `Terminal-compatible device mounts` and to `workspace-mounts`' `Read only system and temporary storage`, plus the added `Dedicated executable scratch and noexec cache`. Its `One shared launcher core`, `Common launcher interface` and `Agent launcher part consistent with the profile` additions map to the new `Guest storage in the shared core` requirement and to `Antigravity agent launcher part`.
   - The new `storage-classes` and `guest-cache-management` specs copy the reference's requirements. `storage-classes` keeps the reference's `<P>` placeholder for the variable prefix, explained in its Purpose, so its text stays comparable with the reference. Elsewhere `<P>_` becomes `HULL_COBALT_`, except in `windows-launcher`, whose Purpose already defines the placeholder.
   - No requirement added or modified here exceeds OpenSpec's 500-character text limit unless the wrapper's version already did.
5. **Session-limited checks and packaging dry-run:**
   - `localhost/hull-cobalt:latest` is absent in this session, so the runner modes are probed and recorded as unavailable. The reference's `hull-ref-18` record holds the shared fixture evidence.
   - `tests/test_wrapper.py` also runs in `localhost/docgen:1.0.0` with `HULL_TEST_TMPDIR` on the container's native root filesystem, where the restricted cases are not blocked by the session's `AF_UNIX` denial. The wrapper's `main` at `hull-ref-17` runs the same way as the baseline.
   - Because shipped guides and help change, the CI-equivalent release packaging dry-run (`--verify-archives`) runs on the adoption commit.
