# Spec Delta

## ADDED Requirements

### Requirement: Windows setup reports WSL machine capacity
Both setup modes SHALL display the online logical CPUs and total memory visible inside the selected running WSL 2 machine. They SHALL explain where to configure `processors` and `memory` globally for WSL 2 and how to restart WSL for the changes to take effect. Setup SHALL read the values without changing WSL settings or invoking a WSL shutdown.

#### Scenario: Either Windows setup reports machine resources
- **WHEN** basic or advanced setup runs in the selected WSL 2 machine
- **THEN** setup reports that machine's guest-visible CPU count and memory with units, separately from the per-sandbox budgets
- **AND** it points to WSL Settings or `%USERPROFILE%\.wslconfig` and explains that the settings apply to all WSL 2 distributions
- **AND** any restart guidance explains that `wsl --shutdown` stops all running WSL distributions

#### Scenario: Resource readings are unavailable
- **WHEN** setup cannot determine one or both guest resource values
- **THEN** it identifies each unavailable value and still shows the WSL configuration guidance
