## ADDED Requirements

### Requirement: One player's utility for the match
The system SHALL show all utility of one player for a whole map, in 2D and 3D, with a list of the throws.

#### Scenario: Pick a player
- **WHEN** a coach picks a Sova player
- **THEN** every cast of that player is shown, grouped by ability, and each one opens its round

### Requirement: Heatmap for the whole match
The system SHALL show where utility was thrown from during a whole map, as a heatmap in 2D and 3D.

#### Scenario: Whole match
- **WHEN** a coach opens the heatmap
- **THEN** the busiest spots stand out, and the legend shows counts

#### Scenario: Click a hot spot
- **WHEN** the coach clicks a spot
- **THEN** the throws from there are listed, and each one opens in the replay or in 3D

### Requirement: Filters
The heatmap SHALL filter by team, side, player, ability, ability type and part of the round.

#### Scenario: Defense smokes in the first 20 seconds
- **WHEN** the coach picks defense, smokes and the first 20 seconds
- **THEN** only those casts are counted, and the number of casts and rounds is shown

### Requirement: Landing layer is separate
The heatmap of landings MUST be its own switch, use only throws with a confirmed or estimated landing, and say how many throws are missing.

#### Scenario: Most landings unknown
- **WHEN** 6 of 40 throws have a landing
- **THEN** the layer shows those 6 and says "34 landings not known"
