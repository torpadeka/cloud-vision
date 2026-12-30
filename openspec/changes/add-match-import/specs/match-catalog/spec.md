## ADDED Requirements

### Requirement: List every usable match
The system SHALL list all VALORANT series from `meta/games.csv` with teams, date, maps and scores, newest first.

#### Scenario: Usable map
- **WHEN** a map is valid, finished and has an ability file
- **THEN** it can be opened from the list

#### Scenario: Counts match the data
- **WHEN** the list is built from the data as of 30 December 2026
- **THEN** it holds 857 series and 1,983 maps that can be opened

### Requirement: Explain matches that can't be opened
The system MUST show unusable maps as disabled, with the reason.

#### Scenario: Invalid series
- **WHEN** a coach looks at series 2934546
- **THEN** its map is disabled and says GRID marked it as not valid

### Requirement: Find a match quickly
The system SHALL filter the list by team, map and date, and search by team name while typing.

#### Scenario: Filter by team and map
- **WHEN** a coach picks FlyQuest Red and Haven
- **THEN** only their series with Haven stay in the list

#### Scenario: Nothing found
- **WHEN** no match fits the filters
- **THEN** the list says so and offers to clear them

### Requirement: Follow teams by ID
The system MUST use GRID's team ID to connect a team's matches, because names change between events and two teams can share one.

#### Scenario: Team with two names
- **WHEN** a team appears as "MIBR" in one event and "MIBR (2)" in another with the same ID
- **THEN** both matches belong to the same team

#### Scenario: Two teams with one name
- **WHEN** two teams share a name but have different IDs
- **THEN** they are listed apart
