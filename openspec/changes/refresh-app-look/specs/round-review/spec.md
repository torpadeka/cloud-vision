## MODIFIED Requirements

### Requirement: Event list
The system SHALL list kills, plants and defuses in order, and utility too once the coach turns on "Show utility". It MUST jump to the exact moment when an event is clicked. The button SHALL say how many times utility was used, and the choice SHALL stay when the coach opens another round.

#### Scenario: Click a kill
- **WHEN** the coach clicks a kill at 18.2 s
- **THEN** the replay goes to 18.2 s and marks both players

#### Scenario: Show utility
- **WHEN** the coach turns on "Show utility"
- **THEN** each use of utility joins the kills, plants and defuses in order

### Requirement: Playback controls
The system SHALL offer play, pause, four speeds (0.5x, 1x, 2x, 4x), a bar to drag, and jumps to the next and previous event, all with the keyboard too. Deaths and revives on the bar SHALL also be reachable with the keyboard and show the same text as when the coach points at them.

#### Scenario: Keyboard
- **WHEN** the coach presses the space bar
- **THEN** the replay starts or pauses

#### Scenario: Read a death and a revive with the keyboard
- **WHEN** the coach moves through the bar's marks with the keyboard in the made-up round 17
- **THEN** hemline's death shows "died at 0:59" with who killed them, and the revive shows "revived at 0:45", on the lifelines and on the slim bar

### Requirement: 2D replay
The system SHALL show both teams on the game's official minimap, in the app's own colors, at any moment of the round, using the position rule from `match-import`. Without a picture for a map, the system SHALL use its own drawing.

#### Scenario: Old position
- **WHEN** a player's last recorded position is more than 5 seconds old
- **THEN** their dot fades and the tooltip says how old it is

#### Scenario: Dead player
- **WHEN** a player has died
- **THEN** a cross stays where they died

#### Scenario: Map without 3D
- **WHEN** a map such as Summit has no 3D shape
- **THEN** the flat replay still works

#### Scenario: No picture
- **WHEN** the map pictures were never downloaded, or the match is on the made-up map
- **THEN** the replay shows our own drawing, and everything else works the same

## ADDED Requirements

### Requirement: Map pictures stay on this computer
The system SHALL download the official minimaps into the output folder. They MUST NOT be in the repo, and the repo check SHALL fail if one is. Public builds, screenshots and videos MUST use our own drawing, and public builds MUST NOT download the pictures, until Riot agrees or a Riot license clearly covers them. Every page SHALL say that the pictures belong to Riot Games and that Riot does not endorse the project.

#### Scenario: Look through the repo
- **WHEN** someone searches the repo for official map pictures
- **THEN** there are none

#### Scenario: Add a picture by mistake
- **WHEN** someone stages a downloaded map picture, also under another name
- **THEN** the repo check fails and names the file

#### Scenario: Public demo
- **WHEN** someone opens the public demo and Riot has not agreed
- **THEN** it shows our own drawing and loads no official picture

#### Scenario: Picture and positions
- **WHEN** less than 95% of a map's recorded player positions are on the picture's floor or within 50 cm of it
- **THEN** that map uses our own drawing

### Requirement: One side panel in the replay
The replay SHALL have one panel next to the map with three tabs: Findings, Events and Players.

#### Scenario: From a finding to its moment
- **WHEN** the coach clicks a finding
- **THEN** the replay goes to its start, and brackets on the playback bar mark where it starts and ends

### Requirement: Lifelines
When one round is open and the bar isn't slim, the playback bar SHALL show one line per player from the moment the barriers drop. A line ends in a cross where the player dies, with their name, and starts again with a ring after a revive. The played part is solid and the rest is faded.

#### Scenario: Revived player
- **WHEN** a player dies and is revived later in the round
- **THEN** their line stops at the death and continues from the revive, and pointing at either says when it happened

#### Scenario: How someone died
- **WHEN** the coach points at a line that ended
- **THEN** it says when the player died, who killed them, with what and from how far

#### Scenario: Deaths close together
- **WHEN** several players die within a few seconds
- **THEN** no name covers a cross

### Requirement: Slim playback bar
The coach SHALL be able to collapse the lifelines into one line with a cross for every death and a ring for every revive, and open them again. With one round open, the bar SHALL start slim in windows from 800 to 1300 wide and with lifelines in all others, until the coach chooses. With several rounds together, the bar SHALL always be slim.

#### Scenario: Small laptop
- **WHEN** the replay opens one round in a window 1280 wide
- **THEN** the bar is slim, and pointing at a cross says who died

#### Scenario: The coach's choice stays
- **WHEN** the coach opens the lifelines in a window 1280 wide and goes to another round
- **THEN** the lifelines stay open

#### Scenario: Many rounds together and back
- **WHEN** the coach has the lifelines open, shows several rounds together, and then opens one round again
- **THEN** the bar is slim while the rounds are together, and the lifelines are open again after

### Requirement: Loadout at a glance
The Players tab SHALL show each team's side, round type and loadout value, with a bar that has a mark labeled 10k. The round type MUST come from the rule in `match-import`, so rounds 1 and 13 are pistol rounds at any value, and the mark only separates gun from low in the other rounds.

#### Scenario: Low round
- **WHEN** a team's loadout is under 10,000 in a round that isn't a pistol round
- **THEN** its bar ends before the mark and the round type is low

#### Scenario: Exactly 10,000
- **WHEN** a team's loadout is 10,000 in round 5
- **THEN** its bar reaches the mark and the round type is gun

#### Scenario: Pistol round above the mark
- **WHEN** a team's loadout is above 10,000 in round 13
- **THEN** the round type is still pistol
