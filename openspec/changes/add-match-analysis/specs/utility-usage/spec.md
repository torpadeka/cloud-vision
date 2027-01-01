## ADDED Requirements

### Requirement: Most used utility
The system SHALL count utility per team, player, ability, area and part of the round, and show the most used first.

#### Scenario: Which utility goes where
- **WHEN** a coach opens a team's defense utility
- **THEN** they see rows like "Toxic Screen from B site, before the round, 9 of 12 rounds"

#### Scenario: Open the throws
- **WHEN** the coach clicks a row
- **THEN** its throws open on the heatmap, in the replay or in 3D

#### Scenario: A place without a name
- **WHEN** the map is not built, or the data has no position for a throw
- **THEN** the row says that the place is unknown

### Requirement: Utility damage
The system SHALL show damage dealt by abilities per player, apart from weapon damage.

#### Scenario: Molly damage
- **WHEN** a player's mollies dealt 140 damage over a map
- **THEN** the player's row shows 140 utility damage and opens those moments

### Requirement: No claims about flashes
The system MUST say that the data doesn't record who was flashed.

#### Scenario: Flash row
- **WHEN** a coach looks at a flash ability
- **THEN** they see who used it, where and when, and a note that hits are not recorded
