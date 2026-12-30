## ADDED Requirements

### Requirement: Lost rounds by plant site
The system SHALL sort lost rounds by side and plant site, with a separate row for rounds without a plant.

#### Scenario: Report set
- **WHEN** the FlyQuest Red report is open
- **THEN** defense shows A 14, C 10, B 2 and no plant 1, and attack shows no plant 21, C 10, A 4 and B 1

### Requirement: Mark fair rounds
Each row SHALL show how many of its rounds had both teams at 20,000 or more in loadout value.

#### Scenario: Report set
- **WHEN** the lost defense rounds are shown
- **THEN** 9 of the 14 A rounds and 5 of the 10 C rounds are marked as both full buy

### Requirement: Open the rounds
Every row MUST open its rounds in the replay, one by one or all together.

#### Scenario: Watch the A losses
- **WHEN** the coach clicks "14 rounds"
- **THEN** those 14 rounds open together
