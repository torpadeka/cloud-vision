## ADDED Requirements

### Requirement: Find rounds with a similar setup
For any gun round, the system SHALL find rounds of other teams on the same map and side with the closest positions 10 seconds in, by the rule in section 14.5 of the prototype document.

#### Scenario: From a plan
- **WHEN** the coach opens similar rounds for a plan
- **THEN** the search starts from the most typical round of that plan, and leaves out every game with the scouted team

#### Scenario: Player already dead
- **WHEN** a player died before 10 seconds
- **THEN** the place where they died is used

#### Scenario: Speed
- **WHEN** the coach asks for similar rounds
- **THEN** they appear within 2 seconds

### Requirement: Show wins and losses
The system SHALL show the 4 closest lost rounds and the 2 closest won rounds, and the totals of the 50 closest.

#### Scenario: Totals
- **WHEN** the results are shown
- **THEN** they read like "lost 21 of the 50 closest rounds, by 34 teams", next to how often teams usually lose on that side

### Requirement: Test before use
Similar rounds MUST stay off for a map until the 15 closest attack rounds agree on the plant site at least 10 points more often than always guessing the most common site.

#### Scenario: Haven
- **WHEN** the test runs on Haven
- **THEN** they agree about 60% of the time, against about 43% for always guessing the same site
