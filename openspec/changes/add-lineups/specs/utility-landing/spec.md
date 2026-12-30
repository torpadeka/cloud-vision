## ADDED Requirements

### Requirement: Confirm a landing
The system SHALL let someone mark where a lineup lands after copying it in a custom game, with a note and the date. The confirmation SHALL apply to every throw within the lineup's limits.

#### Scenario: Save a confirmation
- **WHEN** someone clicks the landing on the map and saves it
- **THEN** the lineup and all its throws show "confirmed", in 2D and 3D

#### Scenario: Remove it
- **WHEN** the confirmation is removed
- **THEN** the old label comes back

### Requirement: One order for labels
When several labels fit a throw, the system MUST use the first of: confirmed, "it hurt someone here", an estimate from similar throws, the ability's own label.

#### Scenario: Confirmed and damage
- **WHEN** a confirmed throw also hurt someone
- **THEN** the confirmed landing is shown, and the damage is listed in the card

### Requirement: Label of a lineup
The system SHALL label lineups with the rule in section 14.5 of the prototype document.

#### Scenario: Report set
- **WHEN** the 81 lineups of the report set are labeled and nothing is confirmed
- **THEN** there are 6 estimated lines, 15 near the player, 4 estimated areas, 25 not known yet, 10 not possible to know and 21 not tracked
