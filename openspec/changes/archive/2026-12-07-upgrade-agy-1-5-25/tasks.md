# Tasks

## 1. Pin `agy` 1.5.25 and align policy metadata

- [x] 1.1 Update `Containerfile` in `hull-cobalt` to set `AGY_VERSION=1.5.25`, `AGY_URL_AMD64=https://storage.googleapis.com/antigravity-public/antigravity-cli/1.5.25-4542227695927296/linux-x64/cli_linux_x64.tar.gz`, `AGY_SHA512_AMD64=b14aeb6be86ba4111ed327e18c6b7b624bb17d34dbf9d72b9e3abb77af7caf1108a45fe6f480764f1e95adeb684bc4112642bc0ce4d5a7637a6eef74edf85e0a`, `AGY_URL_ARM64=https://storage.googleapis.com/antigravity-public/antigravity-cli/1.5.25-4542227695927296/linux-arm/cli_linux_arm64.tar.gz`, `AGY_SHA512_ARM64=dc0b974affde9623b159eec34d72fd48f0d220538a7fa60c68ff78615e65b732a3e02069f0c46c3c7d25493a19f9a6da6fe60dd71d35dc3eb1dc5718b747d446`, and refresh the manifest date comment to `2026-12-07`. Keep base digest, `OPENSPEC_VERSION=2.3.0`, and `AGY_CLI_DISABLE_AUTO_UPDATE=true` unchanged. Verify with `git diff -- Containerfile`.
- [x] 1.2 Update `agent/policies/default.json` to set `revision` to `antigravity-2026-12-07-v1`, `source_date` to `2026-12-07`, and `tested.cli` to start with `1.5.25` (documenting static inventory parity with 1.5.3 while keeping both profile destination lists unchanged). Verify with `python3 -B -m unittest tests.test_image_pins tests.test_network_policy tests.test_agent_profile tests.test_alignment tests.test_reference_copy`.

## 2. Update runtime test and documentation

- [x] 2.1 Update `tests/test_network_runtime.py` so the `--version` assertion parses `AGY_VERSION` from `Containerfile` instead of hardcoding `'1.5.3'`. Verify with `python3 -B -m py_compile tests/test_network_runtime.py` and `git grep "1\.5\.3" tests/`.
- [x] 2.2 Update `docs/network-contract.md` and `CHANGELOG.md` to record `agy` `1.5.25` and its `antigravity-2026-12-07-v1` policy revision while preserving accurate historical notes on 1.5.3 operator measurements. Verify `../hull-core/tools/render_docs.py --target . --tag hull-ref-5 --check` passes.
- [x] 2.3 Add a dated (`2026-12-07`) entry in `docs/validation.md` recording the `agy` `1.5.25` pin, verified `amd64`/`arm64` SHA-512 checksums, static endpoint inventory parity, credential-free test results, and any host-side maintenance build / live session smoke-test follow-up. Verify `git diff --check` and `openspec validate upgrade-agy-1-5-25 --strict`.
