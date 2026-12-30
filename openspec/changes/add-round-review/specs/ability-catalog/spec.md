## ADDED Requirements

### Requirement: Every ability has a name and a type
The system SHALL give each of the 111 ability IDs in the data a readable name, its agent and one type: smoke, damage, flash, stun, recon, trap, wall, move, heal, ultimate or other.

#### Scenario: Known ability
- **WHEN** a cast has the ID `toxic-screen`
- **THEN** the app shows "Toxic Screen", Viper, wall

#### Scenario: Ability that is never recorded as used
- **WHEN** a kill was made with `blade-storm` or `overdrive`, which only appear in kills and damage
- **THEN** the app still shows "Blade Storm" or "Overdrive" with its agent

#### Scenario: Unknown ability
- **WHEN** a newer file has an ID that isn't in the catalog
- **THEN** the app shows a readable name made from the ID, uses the type "other", and lists it in the import report

### Requirement: No Riot artwork
The catalog MUST use our own shapes and letters, not Riot's icons.

#### Scenario: Utility mark
- **WHEN** a mark is drawn on the map
- **THEN** it uses the shape for its type and the agent's letter
