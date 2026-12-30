## ADDED Requirements

### Requirement: Meter for attack rounds
The system SHALL show in the replay how likely each site is, every 5 seconds from 0 to 60 seconds, with the words "if they plant".

#### Scenario: Sure enough
- **WHEN** one site reaches 70% or more
- **THEN** the meter names that site

#### Scenario: Not sure
- **WHEN** no site reaches 70%
- **THEN** the meter says "Can't tell yet"

#### Scenario: Spike is planted
- **WHEN** the replay reaches the plant
- **THEN** the meter shows the real site and stops

### Requirement: No look into the future
A value MUST use only what was recorded before its moment, and MUST come from a model that never learned from that series.

#### Scenario: Later data removed
- **WHEN** everything after 20 seconds is deleted from a round
- **THEN** the value at 20 seconds stays the same

### Requirement: Better than counting players
The meter MUST stay off for a map unless, on unseen series at 20 seconds, it beats a model that only counts players near each site, with the whole 95% range above zero. When it is sure, it MUST be right at least 70% of the time.

#### Scenario: Haven
- **WHEN** the test runs on Haven
- **THEN** it is right about 65% of the time at 20 seconds, against about 61% for counting players

#### Scenario: No better
- **WHEN** a map fails the test
- **THEN** the replay has no meter on that map
