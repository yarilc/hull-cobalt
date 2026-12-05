# Proposal

## Why

Antigravity pins `sandbox-ref-57`, where the private engine and agent use the same resource limits. Adopting the reference sizing change lets container-based tests use a budget derived from the operator's sandbox configuration and makes the desktop VM capacity visible during setup.

## What Changes

- Adopt the validated `sandbox-ref-58` reference and raise the default sandbox limits to 4 CPUs, 6 GiB and 1024 tasks. Managed launches use the effective saved or exported values for each session.
- Size the engine from those values by subtracting 2 CPUs and 2 GiB and taking 90% of the task limit rounded down. Apply the reference minima and report adjustments as warnings.
- **BREAKING** Both macOS setup modes ask for VM CPU and memory. When the selected values differ from an existing machine's current sizing, setup exits with manual removal and rerun instructions, including the loss of guest-resident data.
- Both Windows setup modes show the live WSL 2 machine CPU and memory and explain the global WSL 2 sizing settings.

## Capabilities

### New Capabilities

### Modified Capabilities

- `container-isolation` updates the sandbox defaults and default process fallback.
- `container-setup` updates the budget defaults in both setup questionnaires.
- `session-container-engine` defines and verifies the derived limits for the engine and its nested containers.
- `macos-launcher` defines machine sizing, replacement guidance and operator documentation.
- `windows-launcher` adds live guest capacity reporting and WSL 2 configuration guidance.

## Impact

The adoption updates the shared files and reference pin in `antigravity-container`, regenerates user guides from the reference templates and aligns Antigravity's setup documentation and wrapper-owned tests. The release tag depends on the archived `scale-session-engine-resources` change merged at `6a2f4f1`.
