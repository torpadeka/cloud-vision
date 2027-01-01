## ADDED Requirements

### Requirement: Match page with every round
The system SHALL show each map of a match with its score and a strip of all rounds. Each round shows the winner, the side, how it ended and the round type.

#### Scenario: Open a round
- **WHEN** a coach clicks round 7
- **THEN** round 7 opens in the replay at the moment the barriers drop

#### Scenario: Switch map
- **WHEN** a match has three maps
- **THEN** the coach can switch between them, and a map that isn't imported yet starts importing with progress

### Requirement: 2D replay
The system SHALL show both teams on Riot's minimap at any moment of the round, using the position rule from `match-import`.

#### Scenario: Old position
- **WHEN** a player's last recorded position is more than 5 seconds old
- **THEN** their dot fades and the tooltip says how old it is

#### Scenario: Dead player
- **WHEN** a player has died
- **THEN** a cross stays where they died

#### Scenario: No minimap
- **WHEN** a map has no minimap image on this computer
- **THEN** the replay shows our own drawing of the map, and everything else works the same

#### Scenario: Riot's images stay private
- **WHEN** the repo or the public demo is published
- **THEN** it holds no minimap image, unless Riot has allowed it

#### Scenario: Map without 3D
- **WHEN** a map such as Summit has no 3D shape
- **THEN** the 2D replay still works

### Requirement: Closer look at the map
The coach SHALL be able to zoom into any part of the map and move it, with the mouse, by touch, with buttons and with the keyboard. Dots and signs MUST keep their size on screen. The map SHALL stay close when another round of the same map opens, until the coach shows the whole map again.

#### Scenario: Crowded site
- **WHEN** the coach turns the wheel over B
- **THEN** B gets larger under the pointer, and the players and signs on it move apart

#### Scenario: Drag over a sign
- **WHEN** the coach drags the map and lets go over a sign
- **THEN** the map has moved, and the time and the filter stay as they were

#### Scenario: Event somewhere else
- **WHEN** the coach looks closely at B and clicks a kill on A in the list
- **THEN** the map moves so that the killer and the victim are both in view

### Requirement: Same time, same picture
The replay MUST show the same picture for the same time, no matter if the coach played forward, dragged back or jumped there.

#### Scenario: Forward and back
- **WHEN** the replay goes to 20 s, on to 60 s and back to 20 s
- **THEN** both pictures at 20 s are identical

### Requirement: Round timer
The timer SHALL count down from 1:40 when the barriers drop and from 0:45 after a plant.

#### Scenario: After a plant
- **WHEN** the spike is planted at 0:52 on the timer
- **THEN** the timer switches to 0:45 and counts down

#### Scenario: Before the barriers drop
- **WHEN** the coach moves to before time zero
- **THEN** the timer shows the time left until the barriers drop

### Requirement: Playback controls
The system SHALL offer play, pause, four speeds (0.5x, 1x, 2x, 4x), a bar to drag, and jumps to the next and previous event, all with the keyboard too.

#### Scenario: Keyboard
- **WHEN** the coach presses the space bar
- **THEN** the replay starts or pauses

### Requirement: Event list
The system SHALL list kills, plants, defuses and utility in order, and MUST jump to the exact moment when one is clicked.

#### Scenario: Click a kill
- **WHEN** the coach clicks a kill at 18.2 s
- **THEN** the replay goes to 18.2 s and marks both players

### Requirement: Utility on the map
Each cast SHALL appear where the player stood, with its type, its agent's letter and an arrow for the aim. It MUST NOT look like a landing spot. Its sign SHALL be at most twice as wide as a player's dot, and signs of different casts MUST NOT cover each other while there is room behind the player.

#### Scenario: Smoke thrown
- **WHEN** a Viper throws her smoke
- **THEN** a mark with an arrow appears at Viper's position, and its card says "thrown from here"

#### Scenario: Smoke placed on the map screen
- **WHEN** an Omen uses Dark Cover
- **THEN** a mark without an arrow appears at Omen's position, and its card says "used from here" and that the data does not record where it went

### Requirement: Player and team filter
The system SHALL let the coach show one player, one team, or everyone.

#### Scenario: One player
- **WHEN** the coach clicks a player
- **THEN** only that player, their utility and their events are shown until the filter is cleared

### Requirement: Money and gear
The system SHALL show each team's round type and loadout value, and what each player held when the barriers dropped.

#### Scenario: Operator in play
- **WHEN** a player holds an Operator when the barriers drop
- **THEN** their name shows it for that round

### Requirement: All together
The system SHALL show many rounds at the same moment on one map, for any list of rounds from the same map.

#### Scenario: Ten rounds at 10 seconds
- **WHEN** a coach opens ten rounds together and stops at 10 s
- **THEN** all players from those rounds are shown, and clicking a dot opens its round

#### Scenario: Compare matches on the same map
- **WHEN** the rounds come from different matches on the same version of a map
- **THEN** they share the clock and each dot opens the match and round it came from
- **AND** the coach can preview any one round from the list at that same time

#### Scenario: Match with a different map version
- **WHEN** the link includes rounds played on different versions of a map
- **THEN** the page explains that the rounds must be from the same version

#### Scenario: Speed
- **WHEN** 20 rounds are shown together on a normal laptop
- **THEN** playback stays at 30 frames per second or more

### Requirement: Round links
Any count shown in the app MUST be able to open the exact rounds behind it, and the address MUST bring back the same match, round, time and selection.

#### Scenario: Open from a number
- **WHEN** a coach clicks "10 of 57 rounds"
- **THEN** those 10 rounds open in the replay

#### Scenario: Reload
- **WHEN** the page is reloaded
- **THEN** the same round and time are shown

#### Scenario: Copy a comparison link
- **WHEN** a coach copies the address of a comparison and opens it again
- **THEN** the same round list opens at the saved time

#### Scenario: Go through the list
- **WHEN** a coach opens a round from a list and goes to the next round
- **THEN** the next round of that list opens at the same moment, also from another match, until the list ends

#### Scenario: One player in many rounds
- **WHEN** the coach chooses a player or a team in a comparison
- **THEN** only they are shown in all rounds, and a round opened from there keeps the choice

#### Scenario: Round that can't be opened
- **WHEN** a list has rounds that can't be opened on this computer
- **THEN** the others are shown, the page says how many are missing, and going through the list skips them

### Requirement: Usable without color and motion
Teams MUST differ in shape as well as color, every player MUST have a letter, and nothing SHALL play by itself when the computer asks for reduced motion.

#### Scenario: Colorblind coach
- **WHEN** the page is viewed in grayscale
- **THEN** teams and players can still be told apart
