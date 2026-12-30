## ADDED Requirements

### Requirement: Learn from throws that hurt someone
The system SHALL learn landings from damage: the middle of the victims' positions in the first 0.8 seconds. It SHALL pair damage with a throw by the same player, ability and round, within 12 seconds for `snake-bite`, 8 for `shock-bolt` and 90 for `nanoswarm`.

#### Scenario: Several throws fit
- **WHEN** two `nanoswarm` throws could have caused the damage
- **THEN** the one aimed closest to the victim is used, and it is dropped if the victim is more than 12 degrees away from its aim

#### Scenario: Victim far from the aim
- **WHEN** the only throw that fits was aimed more than 25 degrees away from the victim
- **THEN** the example is dropped

### Requirement: Show an estimate only with enough proof
The system SHALL show an estimated area only with at least 4 similar throws from at least 4 other games, a typical distance between them of 4.35 m or less, and a model result within 4 m of them.

#### Scenario: Enough proof
- **WHEN** 11 similar throws from 10 games agree
- **THEN** a circle with a 5 m radius is drawn, with "based on 11 similar throws in 10 games"

#### Scenario: Not enough proof
- **WHEN** only 3 similar throws exist
- **THEN** the label stays "not known yet" and nothing is drawn

### Requirement: Test before use
Estimates for an ability on a map MUST stay off until their typical miss on unseen series is 5 m or less.

#### Scenario: Haven
- **WHEN** the test runs on Haven
- **THEN** the typical miss is close to 3.6 m for shock bolt, 3.8 m for nanoswarm and 4.3 m for snake bite

#### Scenario: Small map
- **WHEN** a map has too few examples to test an ability
- **THEN** its estimates stay off

### Requirement: Never learn from the same series
An estimate for a throw MUST NOT use throws from the same series.

#### Scenario: Open a throw
- **WHEN** a landing is estimated for a throw in series 2934512
- **THEN** no example from series 2934512 was used
