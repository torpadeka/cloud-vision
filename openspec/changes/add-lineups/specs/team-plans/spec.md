## ADDED Requirements

### Requirement: Early signs
The system SHALL show lineups that came before a plan as early signs. A sign counts gun rounds only, has a typical time of 8 seconds or earlier, and was followed by the same plan at least 4 times and at least 60% of the time. A plan shows 3 signs at most.

#### Scenario: Viper smoke before C
- **WHEN** the report set is used
- **THEN** Viper's `poison-cloud` from C Lobby is a sign for "Group up toward C", 10 of 13 times

#### Scenario: Omen teleport before A
- **WHEN** the report set is used
- **THEN** Omen's `shrouded-step` from A Lobby is a sign for "Group up toward A", 8 of 9 times

#### Scenario: No sign
- **WHEN** no lineup passes the rule for a plan
- **THEN** the plan says "no early sign found"
