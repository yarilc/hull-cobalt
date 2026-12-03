# Spec Delta

## ADDED Requirements

### Requirement: A released name is created once more
When create fails without publishing a container ID and the engine then reports the name absent, the wrapper SHALL create the same name once more within its bounded attempts. A second such failure for that name SHALL be reported with that attempt's diagnostics and status. A name the engine cannot confirm absent, because the lookup timed out or failed, SHALL NOT be retried. A name whose ownership lookup fails SHALL count as released only when a second existence lookup reports it absent.

#### Scenario: Colliding container removed before the lookup
- **WHEN** create fails because another session's container holds the name, and that container is removed before the wrapper's existence lookup
- **THEN** the wrapper creates the same name once more and starts the session, without deleting another container

#### Scenario: Failure unrelated to the name
- **WHEN** create fails for the same name twice without publishing an ID, and the name is absent after each failure
- **THEN** the wrapper has run create exactly twice and reports the second attempt's diagnostics once, with its status

#### Scenario: Name taken again before the retry
- **WHEN** the second create of a released name fails and the name now holds another session's container
- **THEN** the wrapper tries the next numeric name

#### Scenario: Existence lookup fails
- **WHEN** create fails and the existence lookup times out or exits with an engine error
- **THEN** the wrapper reports the create failure with its status after one create

#### Scenario: Name removed between the lookups
- **WHEN** create fails, the existence lookup finds the name, its ownership lookup fails, and a second existence lookup reports the name absent
- **THEN** the wrapper creates the same name once more
