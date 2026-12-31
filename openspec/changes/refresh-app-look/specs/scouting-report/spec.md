## ADDED Requirements

### Requirement: Flat map in Scouting
The report SHALL show where the opponent's players stood on the replay's flat map, not in 3D.

#### Scenario: Pick a plan
- **WHEN** the coach picks a plan
- **THEN** the flat map shows where the players stood 10 seconds after the barriers dropped in those rounds, and a button opens the rounds in the replay

### Requirement: Readable marks in Scouting
A player's positions within 4 m of each other SHALL become one mark at their average, with the number of rounds. Marks that would cover each other SHALL be moved apart by at most 4 m from that average and MUST stay on the map's floor. Marks that still don't fit SHALL become one group that says how many players it holds. The page SHALL say that marks can be moved.

#### Scenario: Same player in several rounds
- **WHEN** a player stood within 4 m of the same place in 5 rounds
- **THEN** there is one mark with their letter and a 5

#### Scenario: Players close together
- **WHEN** marks would cover each other and there is room within 4 m
- **THEN** every mark can be read, and none is more than 4 m from its average

#### Scenario: No room to move apart
- **WHEN** marks can't be separated within 4 m, such as five players in a narrow hallway
- **THEN** they become one group with the number of players, and pointing at it or reaching it with the keyboard lists each player and their rounds
