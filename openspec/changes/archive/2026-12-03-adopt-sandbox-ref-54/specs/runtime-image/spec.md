# Spec Delta

## MODIFIED Requirements

### Requirement: Version updates follow explicit maintenance
The Antigravity notes in `README.md` SHALL describe the update procedure:
- read the official release manifest for each supported architecture;
- record the new `agy` version, artifact URLs and SHA-512 values, the OpenSpec version or the base digest in the recipe;
- rebuild explicitly with `--container-build`;
- rerun the credential-free and real-engine checks, including the keyring checks;
- record the tested versions with the date in the validation record.

#### Scenario: Maintainer updates agy
- **WHEN** a maintainer follows the documented procedure to move to a new `agy` release
- **THEN** the procedure requires recorded per-architecture URLs and checksums, an explicit rebuild, a rerun of the checks and a dated validation entry naming the tested versions
