## ADDED Requirements

### Requirement: Every plant gets a site
The system SHALL find the plant sites of a map from plant positions, label them A, B or C, and give every plant one site.

#### Scenario: Number of sites
- **WHEN** Haven, Lotus and Ascent are built
- **THEN** they have 3, 3 and 2 sites

#### Scenario: Report set
- **WHEN** the lost rounds of the six FlyQuest Red games are sorted by plant
- **THEN** defense shows A 14, C 10, B 2 and no plant 1, and attack shows no plant 21, C 10, A 4 and B 1

### Requirement: Haven uses the hand-drawn areas
On Haven the system MUST use the exact area rules in section 14.5 of the prototype document.

#### Scenario: Player on B site
- **WHEN** a position falls in Haven's B box
- **THEN** its area is B

### Requirement: Other maps learn their areas
On other maps the system SHALL learn the attackers' areas from where players stood 10 seconds in and which site was planted later. For defenders it SHALL use the nearest site on foot.

#### Scenario: Spot that leads to A
- **WHEN** attackers on a spot plant at A at least 1.15 times as often as usual
- **THEN** that spot belongs to A

#### Scenario: Spot that says nothing
- **WHEN** no site stands out for a spot
- **THEN** its area is "between"

### Requirement: Areas must pass a test before use
The system SHALL learn areas on the oldest 70% of a map's games and test them on the newest 30%. Plans and tips MUST stay off for a map until its areas point to the planted site at least 10 points more often than always guessing the most common site.

#### Scenario: Map passes
- **WHEN** Lotus scores 59% against 41%
- **THEN** plans and tips are available on Lotus

#### Scenario: Map fails
- **WHEN** a map misses the mark
- **THEN** replay and 3D still work, and the plans page says why plans are off

#### Scenario: Haven comparison
- **WHEN** learned areas are tested on Haven
- **THEN** they score within 5 points of the hand-drawn areas

### Requirement: Walking distance
The system SHALL measure distance to a site along the floor, never straight through walls.

#### Scenario: Wall in between
- **WHEN** a player stands next to a site but behind a wall
- **THEN** the distance is the length of the way around

### Requirement: Place names
The system SHALL name a position after the nearest known place by walking distance, and MUST still work without the name list.

#### Scenario: Name list available
- **WHEN** a player stands in Haven's C Lobby
- **THEN** the place is "C Lobby"

#### Scenario: No name list
- **WHEN** the list was never downloaded
- **THEN** the place is given by area, like "near C"
