## ADDED Requirements

### Requirement: Name the plan of every round
The system SHALL name each team's plan from the areas of its five players 10 seconds after the barriers drop. On Haven it MUST use the rules in section 14.5 of the prototype document.

#### Scenario: Four players near C on Haven
- **WHEN** four attackers are in C at 10 s
- **THEN** the plan is "Group up toward C"

#### Scenario: Two-site map
- **WHEN** three defenders are nearest to A and two to B on Ascent
- **THEN** the plan is "3-2"

#### Scenario: Defender between two sites
- **WHEN** a defender on Ascent is about as close to A as to B, and the others stand two and two
- **THEN** the plan is "2-2, 1 between"

#### Scenario: Player died early
- **WHEN** a player died before 10 s
- **THEN** the place of death counts

#### Scenario: Map without tested areas
- **WHEN** a map failed the area test
- **THEN** no plans are shown, and the page says why

### Requirement: Count plans without mixing round types
The system SHALL count plans per team, side and round type, with rounds played and won.

#### Scenario: Report set
- **WHEN** the six FlyQuest Red games are counted, gun rounds only
- **THEN** attack shows Group up toward A 19 (11 won), Spread out 17 (9), Group up toward C 10 (4), Lean C 6 (2) and Lean A 5 (2)
- **AND** defense shows Balanced 17 (10), One floating 14 (12), Other shapes 14 (10), Heavy C 10 (5) and Heavy A 8 (6)

#### Scenario: Two versions of a map
- **WHEN** a team's matches on both versions of Abyss are counted
- **THEN** each version has its own counts

#### Scenario: Open a count
- **WHEN** a coach clicks "4 of 9 rounds" next to a plan
- **THEN** those four rounds open together at 10 seconds, with only that team brought out

### Requirement: Small counts are marked
Every plan count MUST show the total it is out of, and plans seen once or twice MUST be marked as such.

#### Scenario: Plan seen twice
- **WHEN** a plan was used in 2 of 12 rounds
- **THEN** the app shows "2 of 12 rounds" and "only once or twice"

### Requirement: Past, not forecast
The system MUST describe plans as what a team did, never as what it will do.

#### Scenario: Most used plan
- **WHEN** a plan was used in 9 of 20 rounds
- **THEN** the text says "they did this in 9 of 20 rounds"
