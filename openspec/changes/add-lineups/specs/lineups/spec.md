## ADDED Requirements

### Requirement: Choose the games
The system SHALL find lineups for one team on one map, from games the coach can choose.

#### Scenario: Open from a match
- **WHEN** a coach opens lineups from a match on Haven
- **THEN** that match and the team's five latest other Haven games are selected, with dates and opponents

#### Scenario: Only one game
- **WHEN** the team has one usable game on that map
- **THEN** the page says that lineups need at least 2 games

### Requirement: Find repeated lineups
The system SHALL group casts with the same side, player, agent and ability that are within 100 cm in 3D and 4 degrees of aim, and keep groups from at least 3 rounds and 2 games. Ultimates are left out. For `high-gear`, `fast-lane`, `relay-bolt`, `paranoia` and `shrouded-step` the limits are 150 cm and 8 degrees.

#### Scenario: Report set
- **WHEN** the six FlyQuest Red games on Haven are used
- **THEN** there are 81 lineups: 38 on defense and 43 on attack

#### Scenario: Known lineups
- **WHEN** the defense lineups of the report set are listed
- **THEN** Viper's `toxic-screen` from B site shows 57 of 76 rounds, and her `poison-cloud` from C Link shows 47 of 76

#### Scenario: Same answer every time
- **WHEN** the same games are used twice
- **THEN** both runs give the same lineups in the same order

### Requirement: Show what a team needs to prepare
Each lineup SHALL show the player, ability, place, typical time, rounds out of all rounds on that side, number of games and landing label. It SHALL open in the replay, in 3D and with all its rounds together.

#### Scenario: Open a lineup
- **WHEN** the coach clicks "57 of 76 rounds"
- **THEN** those 57 rounds open together at the lineup's typical time

### Requirement: Fixed spots or mixed up
The system SHALL compare the rounds where an ability came from a repeated lineup with all rounds where it was used. Abilities used in fewer than 15 rounds are skipped.

#### Scenario: Few fixed spots
- **WHEN** 65% or more of the rounds come from 4 lineups or fewer
- **THEN** the label is "Prepare for these spots"

#### Scenario: Some habits
- **WHEN** 35% or more of the rounds come from lineups, but the first label doesn't fit
- **THEN** the label is "Know the common spots"

#### Scenario: No habit
- **WHEN** less than 35% of the rounds come from lineups
- **THEN** the label is "They mix it up"

### Requirement: Mark rough recordings
A lineup whose throws were all recorded roughly MUST carry the label "rough position".

#### Scenario: Event with one sample per second
- **WHEN** every throw of a lineup has the precision `rough`
- **THEN** the lineup shows "rough position" in the list and in 3D
