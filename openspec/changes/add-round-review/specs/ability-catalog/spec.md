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

### Requirement: Signs and icons
Every utility mark SHALL have one sign: Riot's icon of the ability where it is on this computer, and otherwise our own shape for its type with the agent's letter. The event list and the map use the same one, and the card on the map SHALL always say the type and the agent. Riot's icons MUST stay out of the repo, and the app SHALL say that they belong to Riot Games.

#### Scenario: Utility mark
- **WHEN** a mark is drawn on the map
- **THEN** it shows only the ability's icon, on the side away from the aim, in the color and shape of the team

#### Scenario: No icon
- **WHEN** an ability has no icon on this computer
- **THEN** our own shape is shown alone, and everything else works the same

#### Scenario: Add an icon by mistake
- **WHEN** someone stages a downloaded icon, also under another name
- **THEN** the repo check fails and names the file
