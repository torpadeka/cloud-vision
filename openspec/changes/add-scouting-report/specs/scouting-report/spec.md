## ADDED Requirements

### Requirement: Report for any opponent and map
The system SHALL build a report for a team, a map and a list of games the coach can change.

#### Scenario: Create a report
- **WHEN** a coach picks FlyQuest Red, Haven and their six games
- **THEN** the report opens with 143 rounds: 76 on defense and 67 on attack

#### Scenario: Who played
- **WHEN** a report is open
- **THEN** each of its games has its date, opponent, score and players, and the page says if it wasn't the same five in all of them

#### Scenario: Remove a game
- **WHEN** the coach removes one game
- **THEN** every number in the report is counted again without it

#### Scenario: Map without tested areas
- **WHEN** plans are off for the map
- **THEN** the report shows lineups, utility and Operator, and says why the plan pages are missing

### Requirement: Playbook
The system SHALL show for every plan how often it was used, its early signs, where and when they planted, and how it lost.

#### Scenario: Group up toward C
- **WHEN** the coach opens "Group up toward C" in the FlyQuest Red report
- **THEN** it shows 10 of 57 gun rounds and 4 won, with 5 plants on C, 1 on A and 4 without a plant

#### Scenario: Compare with the teams they faced
- **WHEN** a plan is shown
- **THEN** the same plan of the teams they faced is next to it, with rounds and total

#### Scenario: Planted on another site
- **WHEN** a plan groups up toward a site
- **THEN** the page shows how many of the plants that followed were on another site, next to the same count of the teams they faced, and doesn't call it a fake

#### Scenario: Plant without a position
- **WHEN** the spike was planted and the data has no position
- **THEN** the round counts as planted with an unknown site, and never as a round without a plant

#### Scenario: Open a count
- **WHEN** the coach clicks any count in the report
- **THEN** exactly those rounds open in the replay

### Requirement: What changed
With at least 3 games, the system SHALL show each habit game by game and mark habits that are gone or new in the latest game.

#### Scenario: Habit is gone
- **WHEN** the FlyQuest Red report is open
- **THEN** Viper's smoke near C Link is marked as gone, because it was in all five earlier games and not in the latest one

#### Scenario: Almost the same is not gone
- **WHEN** a lineup was in every earlier game, and in the latest one somebody on the team stood and aimed nearly the same
- **THEN** it is not marked as gone, and the page shows those rounds

#### Scenario: Player was not there
- **WHEN** a habit is gone and its player sat out or played another agent in the latest game
- **THEN** the page says so next to the mark

#### Scenario: Fewer than 3 games
- **WHEN** two games are chosen
- **THEN** nothing is marked, and the page says that it needs at least 3 games

#### Scenario: One game proves little
- **WHEN** a habit is marked
- **THEN** the page says that one game can't show if it's a new plan or a one-off

### Requirement: Describe, don't predict
The report MUST describe what the team did, with counts, and MUST NOT say what it will do.

#### Scenario: Most used plan
- **WHEN** the most used plan is shown
- **THEN** the text reads like "they did this in 19 of 57 gun rounds"
