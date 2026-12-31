## REMOVED Requirements

### Requirement: Same look as the prototype
**Reason**: The team chose one new look for the whole app.
**Migration**: "One look for the whole app" below replaces it.

## ADDED Requirements

### Requirement: One look for the whole app
Every page SHALL use the colors, type and spacing in this change's `design.md`, in light and dark, and follow the computer's setting.

#### Scenario: Dark mode
- **WHEN** the computer is set to dark mode
- **THEN** the app opens in the dark colors, and all text has a contrast of at least 4.5 to 1

#### Scenario: No internet
- **WHEN** the app starts without an internet connection
- **THEN** it looks the same, because fonts and libraries are stored with the app

### Requirement: Blue and orange always mean a team
Blue and orange MUST only stand for the two teams. Buttons, links and selections MUST use the text color.

#### Scenario: Grayscale
- **WHEN** a page is viewed in grayscale
- **THEN** circles and squares, letters and names still tell the teams apart

#### Scenario: Heatmap
- **WHEN** a heatmap is shown
- **THEN** it uses the text color in steps of strength, and its legend says how many each step stands for

### Requirement: Same navigation on every page
The system SHALL show one navigation bar on every page: Matches, Scouting and Settings, plus Summary, Replay, Lineups and Utility while a match is open. The current page is marked. Where space is short, Settings MAY be an icon with its name as a label for screen readers. On a phone the bar scrolls sideways.

#### Scenario: From a match to its replay
- **WHEN** a coach is on a match's Summary and chooses Replay
- **THEN** the replay of the same match opens

#### Scenario: A page isn't available
- **WHEN** a page can't be shown for this match
- **THEN** its name stays in the bar, turned off, and says why

#### Scenario: Open the settings
- **WHEN** a coach is on any page and chooses Settings
- **THEN** the settings page opens, and going back returns to the page they came from

#### Scenario: The app runs as plain files
- **WHEN** there is no server behind the page
- **THEN** Settings isn't in the bar, as `ai-settings` asks

### Requirement: A match opens on its Summary
Opening a match SHALL show its Summary, with every round one click away from the replay. When a match has more than one map, the map's name SHALL let the coach switch maps on Summary, Replay, Lineups and Utility, and the chosen map SHALL stay when they move between these pages.

#### Scenario: From the match list
- **WHEN** the coach opens the second map of a match from the match list
- **THEN** the Summary of that map opens, and choosing Replay stays on that map

#### Scenario: Switch map
- **WHEN** the coach is on the Summary of the first map and picks the second
- **THEN** the Summary of the second map opens, and a map that isn't imported yet starts importing with progress

#### Scenario: Go to another page while a map is importing
- **WHEN** the second map is importing and the coach opens Utility
- **THEN** Utility shows that this map is importing, not the numbers of the first map

#### Scenario: Open round 8
- **WHEN** the coach clicks round 8 in the Summary's round timeline
- **THEN** round 8 opens in the replay

### Requirement: Page width
Reading pages SHALL keep their content within 1132px, with every section starting at the same edge. Backgrounds and the map in Scouting MAY be wider. The replay SHALL use the whole window.

#### Scenario: Small laptop
- **WHEN** the window is 1280 by 630
- **THEN** the map, the side panel and the playback bar are all visible without scrolling the page

#### Scenario: Phone
- **WHEN** the window is 390 wide
- **THEN** the parts are stacked, the page doesn't scroll sideways, and charts stay lined up with the rounds they describe

### Requirement: Shared parts look and act the same
A count that opens rounds SHALL be bold and underlined on every page. An estimate SHALL carry its label and be drawn as an area or a line, never as an exact point, and MUST NOT look like the dashed line used for a recorded aim. Text written by AI SHALL say so. Anything turned off SHALL say why in one sentence.

#### Scenario: Count
- **WHEN** a coach clicks "5 of 8 gun rounds"
- **THEN** those 5 rounds open in the replay

#### Scenario: Estimate next to an aim
- **WHEN** a throw has a recorded aim and an estimated area
- **THEN** the aim is a dashed line, the area has soft edges and the label "estimated area", and the two can be told apart in grayscale

#### Scenario: Text written by AI
- **WHEN** a page shows lines written by AI
- **THEN** it says next to them that AI wrote them

#### Scenario: Turned off
- **WHEN** the app runs with its server and no AI service is set up
- **THEN** the place for the AI summary says in one sentence why it is off and links to Settings

#### Scenario: Turned off without a server
- **WHEN** the app runs as plain files and a match has no saved AI text
- **THEN** the same place says why there is no AI text, without a link to Settings, and the rest of the page is complete

### Requirement: Empty, loading and error states
Every page SHALL have a state for no data, loading and errors. Empty and error states SHALL offer a next step. When only a part of a page is missing, the rest MUST stay usable, and one sentence in the place of that part SHALL say why.

#### Scenario: Only a part is missing
- **WHEN** 3D is turned off for a map
- **THEN** the replay and the flat heatmap still work, and the place for 3D says why it is off

#### Scenario: One of several games can't be read
- **WHEN** one of four chosen games is damaged
- **THEN** the page counts the other three, says which game is missing and offers to import it again

#### Scenario: Nothing found
- **WHEN** a search finds no matches
- **THEN** the page says so and offers to clear the search

#### Scenario: Still loading
- **WHEN** a match takes longer than a moment to load
- **THEN** the page says what it is loading, and the navigation still works

#### Scenario: Loading fails
- **WHEN** a match can't be loaded
- **THEN** the page says which match failed and offers to try again
