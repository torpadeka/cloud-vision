## ADDED Requirements

### Requirement: Summary for every match
The system SHALL show one page per map with the key rounds, both teams' most used plans, utility, players and Operator.

#### Scenario: Open the summary
- **WHEN** a coach opens a match
- **THEN** the summary answers in this order: which rounds to watch, what each team kept doing, who changed rounds, and which utility was used most

### Requirement: AI summary
The page SHALL start with up to six lines written by AI from the page's facts, through the checks in `ai-writer`.

#### Scenario: AI is on
- **WHEN** the coach asks for the AI summary
- **THEN** up to six checked lines appear, each opening its rounds

#### Scenario: Few lines survive the checks
- **WHEN** only two lines pass
- **THEN** two lines are shown, without filler

### Requirement: Every number opens its rounds
Every count on the page MUST open the exact rounds or throws behind it.

#### Scenario: Plan count
- **WHEN** the coach clicks "4 of 12 rounds" next to a plan
- **THEN** those four rounds open together in the replay
