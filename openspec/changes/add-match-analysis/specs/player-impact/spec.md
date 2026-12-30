## ADDED Requirements

### Requirement: Win chance through the round
The system SHALL estimate each team's chance to win after every kill, plant and defuse, with a model that MUST NOT have learned from the same series.

#### Scenario: Model check
- **WHEN** the model is tested on unseen series
- **THEN** its Brier score is 0.145 or lower and better than counting players alive and the plant
- **AND** every 10-point step with at least 500 moments is within 5 points of what really happened

#### Scenario: Model fails its check
- **WHEN** the check fails
- **THEN** win chance, swing and key rounds are hidden, and the other numbers stay

### Requirement: Round swing
The system SHALL credit each kill, plant and defuse with the change in win chance it caused, and take it from the killed player.

#### Scenario: Nothing gets lost
- **WHEN** all credits of one round are added up with the part nobody caused
- **THEN** the sum equals the change from the start to the end of the round

#### Scenario: Shown with rounds
- **WHEN** a player's average is shown
- **THEN** it reads like "+6 points per round over 22 rounds"

### Requirement: Duels, trades and clutches
The system SHALL count opening duels won and lost, trades within 5 seconds, and clutches with their result for each player.

#### Scenario: Trade
- **WHEN** a player dies at 30 s and a teammate kills the killer at 34 s
- **THEN** the teammate gets one trade

#### Scenario: Clutch
- **WHEN** a player is alone against two and wins
- **THEN** the player gets "1v2 won", and it opens at the moment they were alone

### Requirement: Key rounds
The system SHALL list the rounds with the largest swings and any round won from below a 20% chance.

#### Scenario: Watch first
- **WHEN** a coach opens a match
- **THEN** the key rounds are listed with one line on what happened, and each opens at that moment

### Requirement: No overall score
The system MUST NOT combine the numbers into one rating or call a player good or bad.

#### Scenario: Sorting
- **WHEN** a coach sorts by round swing
- **THEN** the list is sorted, and the page still says it describes this match only
