## ADDED Requirements

### Requirement: Import one map
The system SHALL import one map of a series by reading its GRID and ability files as a stream and keeping only that map's `game_id`.

#### Scenario: Series with several maps
- **WHEN** a coach opens map 2 of a best of three
- **THEN** the import holds only the rounds of map 2

#### Scenario: Time limit
- **WHEN** a map is opened for the first time on the team's PC
- **THEN** progress is shown and the import finishes within 15 seconds

#### Scenario: Opening it again
- **WHEN** the same map is opened later
- **THEN** it loads from disk within 1 second

### Requirement: Round facts
Every round SHALL have its number, sides, winner, start, end, and one of four end reasons: all enemies eliminated, spike defused, spike exploded, or time ran out.

#### Scenario: Report set
- **WHEN** the six FlyQuest Red games on Haven are imported (series 2934512, 2934536, 2934538, 2934566, 2934574, 2972883)
- **THEN** there are 143 rounds for team 52324: 76 on defense with 49 won, and 67 on attack with 31 won

#### Scenario: Incomplete round
- **WHEN** a round has no winner or the barriers never dropped
- **THEN** it is left out and named in the import report

#### Scenario: Cancelled round
- **WHEN** a round was started and cancelled, and the score adds up without it
- **THEN** later rounds are numbered without it, so the second pistol round is always round 13

#### Scenario: Round played again
- **WHEN** GRID takes back events because a round was rolled back
- **THEN** only the second try counts, and the import report names the round

### Requirement: Only real players
The system MUST keep only the players who take part in a round.

#### Scenario: Team lists a substitute
- **WHEN** a team's list has six players and one is marked `inactive`
- **THEN** the round has five players for that team

### Requirement: Time zero
All times in a round SHALL be seconds from the moment the barriers drop, and earlier events SHALL be negative.

#### Scenario: Utility before the round starts
- **WHEN** a player sets up a trap 12 seconds before the barriers drop
- **THEN** the cast is stored at -12

### Requirement: Round types
The system SHALL label each team's round in this order: `pistol` for round 1 or 13, `gun` when the team's `loadoutValue` is 10,000 or more, otherwise `low`.

#### Scenario: Report set
- **WHEN** the six FlyQuest Red games are imported
- **THEN** defense has 63 gun, 7 low and 6 pistol rounds, and attack has 57 gun, 4 low and 6 pistol rounds

### Requirement: Positions without inventing movement
The system SHALL store each living player's recorded 2D positions, and SHALL answer "where was this player at time T" with one fixed rule: a straight line between two samples up to 6 seconds apart, otherwise the last known position.

#### Scenario: Samples close together
- **WHEN** samples exist at 10 s and 12 s and the question is 11 s
- **THEN** the answer is the middle point

#### Scenario: Samples far apart
- **WHEN** samples exist at 10 s and 20 s and the question is 15 s
- **THEN** the answer is the position at 10 s, marked as last known

#### Scenario: Player already dead
- **WHEN** the question is after the player's death
- **THEN** the answer is where they died

#### Scenario: Iso's ultimate
- **WHEN** Iso's ultimate has taken a player to its arena, which GRID records about 500 m from the map
- **THEN** the answer is where they were last seen on the map, marked as last known, and no line leads to or from the arena
- **AND** if they die there, the answer is that same spot

#### Scenario: No earlier sample
- **WHEN** no sample exists yet
- **THEN** the answer is "no position yet"

### Requirement: Casts with their exact 3D position
The system SHALL store each cast with its time, player, ability, 3D position, aim and speed from the ability file, and a precision label.

#### Scenario: Normal cast
- **WHEN** the ability file marks a cast as `ok`
- **THEN** the interpolated position and aim are stored

#### Scenario: Gap in the recording
- **WHEN** the quality is `gap_exceeded`
- **THEN** the closer of the two recorded frames is used and the precision is `rough`

#### Scenario: Movement recorded once per second
- **WHEN** the two frames around a cast are about 1,000 ms apart
- **THEN** the precision is `rough`

### Requirement: Kills, damage, plants and defuses
The system SHALL store kills with weapon or ability, assists and positions, damage with source and victim position, and plants and defuses with player and time.

#### Scenario: Killed by an ability
- **WHEN** GRID names no weapon for a kill, but the killer hurt the victim with `shock-bolt` within the second before it
- **THEN** the kill is stored with `shock-bolt`

#### Scenario: Kill without a named weapon
- **WHEN** GRID names no weapon and no damage right before the kill
- **THEN** the kill is stored as "weapon not recorded"

#### Scenario: Player comes back
- **WHEN** a player dies and is revived later in the round
- **THEN** both moments are stored, and the player has positions again after the revive

### Requirement: Import report
Every import SHALL write a report with counts and every gap it found.

#### Scenario: File format changes
- **WHEN** the app's file format is newer than an imported file
- **THEN** the map is imported again before it opens

### Requirement: Import many maps
The system SHALL import every usable game of one map, or of all maps, in parallel, and MUST be able to continue after being stopped.

#### Scenario: Stopped halfway
- **WHEN** a bulk import is stopped and started again
- **THEN** finished maps are skipped and no half-written file remains
