## ADDED Requirements

### Requirement: Who holds the Operator
The system SHALL show for each team and side who held an Operator when the barriers dropped, in how many rounds, and how those rounds ended.

#### Scenario: One Operator player
- **WHEN** one player held it in 7 of 12 defense rounds
- **THEN** the page shows the player, "7 of 12 rounds" and the wins, and opens those rounds

#### Scenario: No Operator
- **WHEN** a team never had one
- **THEN** the page says so instead of showing empty charts

### Requirement: Where they hold
The system SHALL show the Operator player's position at 10 s and at each Operator kill, on the 2D and 3D map.

#### Scenario: Holding spots
- **WHEN** a coach opens the holding spots
- **THEN** each spot shows its number of rounds and opens them

#### Scenario: Picked up during the round
- **WHEN** a player picks up an Operator and kills with it
- **THEN** the kill is among the Operator kills, but the round doesn't count as started with one

### Requirement: Opening duels with the Operator
The system SHALL count opening duels won and lost by the Operator player, and what killed them.

#### Scenario: Losing the duel
- **WHEN** the Operator player died first in 2 rounds
- **THEN** both rounds are listed with who killed them, from where and with what

### Requirement: Buys around it
The system SHALL show what the team held in Operator rounds: rifles, SMGs and others, armor, and the total loadout.

#### Scenario: Weapon pattern
- **WHEN** a team plays an Operator round
- **THEN** the coach sees the other four players' weapons for that round
