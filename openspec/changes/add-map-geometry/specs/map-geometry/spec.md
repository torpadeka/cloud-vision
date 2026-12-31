## ADDED Requirements

### Requirement: Maps come from recorded positions only
The system SHALL build each 3D map from player positions in the GRID and ability files. It MUST NOT use game files, minimap images or 3D models from other projects. A flat map MAY show Riot's minimap behind the players, see `round-review`.

#### Scenario: Build a map
- **WHEN** someone runs `uv run cloudvision build-map ascent`
- **THEN** a map file with floor, ramps, ledges, boxes, upper floors and outline is written without any manual step

#### Scenario: Build the made-up map
- **WHEN** the made-up sample matches are used
- **THEN** the result has the ramp, the box and the upper floor that the generator placed

### Requirement: Heights hold up on unseen games
The system SHALL test each map by building it from 80% of its games and comparing it with the other 20%. A map MUST NOT be shown in 3D unless at least 90% of those ability positions are on measured floor, and at least 93% of these are within 30 cm in height.

#### Scenario: Map passes
- **WHEN** 98% of the unseen positions are on measured floor and 95% of these are within 30 cm
- **THEN** the 3D view is switched on for that map

#### Scenario: Too few games
- **WHEN** a map has very few games, like Summit with 3
- **THEN** too little floor is measured, the map stays 2D, and the app says there are too few games for 3D

### Requirement: Rebuilt maps have one file per version
The system SHALL build a separate map file for each known version of a map, and SHALL give each match the file that fits its date. Features that combine several games MUST NOT mix versions.

#### Scenario: Match on the older Abyss
- **WHEN** a match was played on Abyss on 2 November 2025
- **THEN** it uses the older map file, and the list of matches still says Abyss

#### Scenario: Scouting across a rebuild
- **WHEN** a team's games on Abyss lie before and after the rebuild
- **THEN** old and new games are not counted together

#### Scenario: An unknown rebuild
- **WHEN** players used an area of at least 15 square meters in many games before some day and never after it, or the other way around
- **THEN** `build-map` reports the size and the day

### Requirement: Guessed heights are marked
The system MUST mark every square whose height was copied from a neighbor, and SHALL store the share of guessed floor per map.

#### Scenario: Rarely used corner
- **WHEN** no ability was ever cast on a square
- **THEN** the square is marked as guessed in the map file

### Requirement: Map files hold no match content
A finished map file MUST NOT hold player positions, names, times or match IDs. It holds only the shape, the sites, the areas and the check results.

#### Scenario: Look inside a map file
- **WHEN** someone opens the finished Haven file
- **THEN** they find no player, no time and no match ID, and can't rebuild any match from it

### Requirement: Boxes and upper floors need proof
The system SHALL add a box or upper floor only where players stood at least 4 times in at least 3 different games.

#### Scenario: One player on a box once
- **WHEN** a height was seen in a single game
- **THEN** it is not added to the map

### Requirement: Ramps are smooth and ledges are sharp
The system SHALL join squares whose heights differ by 45 cm or less, and SHALL draw a vertical face for bigger steps.

#### Scenario: Ramp
- **WHEN** neighboring squares rise by 20 cm each
- **THEN** the floor between them is one smooth slope

### Requirement: Straight outlines
The system SHALL turn the outline into straight segments that stay within 50 cm of the measured edge.

#### Scenario: Diagonal wall
- **WHEN** a wall runs diagonally across the squares
- **THEN** it is drawn as a straight line, not as stairs

#### Scenario: Haven outline check
- **WHEN** the Haven outline is compared with the real minimap on a developer's PC
- **THEN** they overlap by at least 95%

### Requirement: Floor height for any 2D position
The system SHALL return the floor height for a 2D position, and SHALL say if it is measured or guessed.

#### Scenario: Two floors on one spot
- **WHEN** a spot has two floors and the player was on the upper one a moment ago
- **THEN** the upper floor is returned

#### Scenario: Position just outside the outline
- **WHEN** a position is up to 1 m outside the outline
- **THEN** the nearest floor square is used
