## ADDED Requirements

### Requirement: Made-up matches in GRID's format
The system SHALL generate at least six made-up maps with four made-up teams on one made-up map, in the same file formats as the GRID and ability files.

#### Scenario: Same result every time
- **WHEN** the generator runs twice with the same settings
- **THEN** both runs give identical files

#### Scenario: Same import
- **WHEN** the sample matches are imported
- **THEN** they pass through the same code as real matches and give no gaps in the report

### Requirement: Generated, not stored
The repo MUST hold only the generator. The system SHALL create the sample files in the output folder when they are missing.

#### Scenario: First start
- **WHEN** the app starts for the first time
- **THEN** the sample matches are created and imported within 30 seconds, with progress shown

#### Scenario: The generator changed
- **WHEN** a newer version of the generator starts
- **THEN** the old sample matches are replaced

### Requirement: Never mistaken for real matches
Every view of a sample match MUST show the label "Made-up match", and sample matches MUST NOT use real team or player names.

#### Scenario: Opening a sample
- **WHEN** someone opens a sample match
- **THEN** the label stays visible on every page

### Requirement: Tests use only made-up matches
Automated tests in the repo MUST run without GRID data.

#### Scenario: Fresh clone
- **WHEN** a judge clones the repo and runs the tests without the GRID data
- **THEN** all tests pass, and the checks that need real matches are skipped with a message
