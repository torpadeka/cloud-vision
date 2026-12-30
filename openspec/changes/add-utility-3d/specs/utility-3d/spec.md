## ADDED Requirements

### Requirement: Open any utility in 3D
The system SHALL open a 3D view for any cast that has a 3D position, from the replay map, the event list, a heatmap or any list of casts.

#### Scenario: From a running replay
- **WHEN** the coach clicks a Viper smoke at 21 s
- **THEN** the replay pauses and the 3D view opens beside it, at 21 s, with the camera on that throw

#### Scenario: Close it
- **WHEN** the 3D view is closed
- **THEN** the replay is at the same moment with the same selection

#### Scenario: Cast without a 3D position
- **WHEN** a cast has the precision `none`
- **THEN** its card says that no exact position was recorded, and 3D isn't offered

### Requirement: Same moment in 2D and 3D
Both views MUST use one clock.

#### Scenario: Move the time
- **WHEN** the coach drags the time bar with 3D open
- **THEN** players and utility move in both views

### Requirement: Show the throw
The 3D view SHALL show the thrower at the recorded position, the aim as a line, the other living players, and the map. It MUST say that the line shows the aim and not the flight path.

#### Scenario: Other players
- **WHEN** other players are alive at that moment
- **THEN** they stand on the floor at their 2D position, on the right level if there are two

### Requirement: Camera
The system SHALL let the coach orbit, move, zoom and reset the camera with mouse, touch and keyboard.

#### Scenario: Lost the view
- **WHEN** the coach presses reset
- **THEN** the camera returns to the selected throw

### Requirement: See what the thrower saw
The system SHALL offer a view from the thrower's eyes along the recorded aim, with a note that wall heights are not real.

#### Scenario: Thrower's view
- **WHEN** the coach picks "Thrower's view"
- **THEN** the camera sits at eye height at the recorded position and looks along the recorded aim

### Requirement: Honest about the map
Guessed floor SHALL look paler than measured floor, walls SHALL be see-through, and the app MUST NOT say that a throw clears or misses a wall.

#### Scenario: Throw from a guessed floor
- **WHEN** the floor around the thrower is guessed
- **THEN** it is paler, and the thrower still stands at the exact recorded height

### Requirement: 2D keeps working without 3D
The replay MUST work fully when 3D can't start or isn't available for a map.

#### Scenario: No 3D support
- **WHEN** the browser can't start 3D
- **THEN** a message explains it, and the 2D card shows the same facts

### Requirement: Fast to open
The 3D view SHALL open within 2 seconds the first time and within half a second after that, on the team's PC.

#### Scenario: Second throw
- **WHEN** another throw on the same map is opened
- **THEN** it shows within half a second
