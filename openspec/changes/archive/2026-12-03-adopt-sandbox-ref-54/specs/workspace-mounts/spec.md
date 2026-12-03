# Spec Delta

## MODIFIED Requirements

### Requirement: Explicit parent directory for worktrees

With `--container-git-worktree`, the wrapper SHALL mount the immediate parent of the physical current directory at the same absolute path and retain the original working directory. `docs/security.md` SHALL document that the entire parent, including siblings, is writable and that it does not automatically search for a Git root.

#### Scenario: Shared metadata in parent

- **WHEN** the wrapper starts from `/projects/repo/main` with shared Git metadata under `/projects/repo` and the worktree flag
- **THEN** it mounts `/projects/repo`, works in `/projects/repo/main`, and Git can access shared metadata and create sibling worktrees

#### Scenario: Metadata outside selected parent

- **WHEN** a worktree points to metadata outside the selected parent
- **THEN** the wrapper adds no other mounts and documents the limitation instead of implicitly expanding access

#### Scenario: Session engine uses the same worktree scope

- **WHEN** the session has a private engine and the worktree option is active
- **THEN** the engine gets the selected parent at the same absolute path and the session still starts in the original project directory
