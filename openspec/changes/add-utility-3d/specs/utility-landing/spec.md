## ADDED Requirements

### Requirement: One landing label for every throw
The system SHALL give every cast exactly one label: confirmed, estimated line, near the player, estimated area, not known yet, not possible to know, or not tracked.

#### Scenario: Viper wall
- **WHEN** a cast is `toxic-screen`
- **THEN** its label is "estimated line" and a line follows the aim

#### Scenario: Omen smoke
- **WHEN** a cast is `dark-cover`
- **THEN** its label is "not possible to know"

#### Scenario: Recon bolt
- **WHEN** a cast is `recon-bolt` and nobody confirmed it
- **THEN** its label is "not known yet"

### Requirement: Never draw an unknown landing
The system MUST NOT draw a landing for the labels "not known yet", "not possible to know" and "not tracked".

#### Scenario: Unknown smoke
- **WHEN** a Viper smoke with an unknown landing is opened in 3D
- **THEN** only the thrower and the aim are drawn, and the card says the landing is not recorded

### Requirement: Show where a throw hurt someone
When a throw dealt damage, the system SHALL show an estimated area around the victims, with the label "estimated area" and the reason "it hurt someone here".

#### Scenario: Molly that hurt two players
- **WHEN** a `snake-bite` damages two players within 12 seconds of the throw
- **THEN** a 5 m circle is drawn around the middle of their positions

#### Scenario: Molly that hurt nobody
- **WHEN** no damage is recorded
- **THEN** the label is "not known yet", and the card says it may have been destroyed, avoided or never used

### Requirement: Estimates look like estimates
An estimated landing MUST be drawn as an area or a line with soft edges, never as a point.

#### Scenario: Zoom in
- **WHEN** the coach zooms in on an estimated area
- **THEN** it stays an area with its size in meters
