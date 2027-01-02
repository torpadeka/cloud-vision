## MODIFIED Requirements

### Requirement: Summary for every match
The system SHALL show one page per map with the score, who was ahead after every round, the key rounds, players and Operator, economy, both teams' most used plans, and utility.

#### Scenario: Open the summary
- **WHEN** a coach opens a match
- **THEN** the sections come in this order: the score and who was ahead after every round, the rounds to watch, the AI summary, the scoreboard, economy, what each team kept doing, and the most used utility

#### Scenario: Without a server
- **WHEN** a made-up match is opened from plain files on any web server
- **THEN** its summary shows the same as in the app on a PC

#### Scenario: A part is off
- **WHEN** a part can't be shown, such as the plans on a map that did not pass its test
- **THEN** its heading stays, and the page says why

### Requirement: AI summary
The page SHALL show up to six lines written by AI from the page's facts, through the checks in `ai-writer`, right after the rounds to watch.

#### Scenario: AI is on
- **WHEN** the coach asks for the AI summary
- **THEN** up to six checked lines appear, each opening its rounds

#### Scenario: Few lines survive the checks
- **WHEN** only two lines pass
- **THEN** two lines are shown, without filler

#### Scenario: AI is off
- **WHEN** no AI service is set up
- **THEN** the score and the rounds to watch still start the page, and nothing above them is empty
