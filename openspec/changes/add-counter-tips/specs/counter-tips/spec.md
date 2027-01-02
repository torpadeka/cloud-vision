## ADDED Requirements

### Requirement: Ask how a plan was beaten
The system SHALL offer "How was this beaten?" on every named plan, for attack and defense.

#### Scenario: From the replay
- **WHEN** a round in the replay shows the plan "Group up toward A"
- **THEN** the coach can open its tip without leaving the round

#### Scenario: Defense plan
- **WHEN** the plan is a defense setup like "Heavy C"
- **THEN** the tip shows rounds where attackers beat that setup

#### Scenario: Map without tested areas
- **WHEN** plans are off for a map
- **THEN** tips are off too, and the page says why

### Requirement: Say where the evidence comes from
The system SHALL list beaten rounds from this match first. It SHALL build facts from the first group with at least 6 beaten rounds from at least 2 games: the team's game set, then other teams with the same plan on the same map. The tip MUST name that group.

#### Scenario: Enough rounds from this team
- **WHEN** the team's game set has 8 beaten rounds from 4 games
- **THEN** the tip says "from 8 rounds in 4 of their games"

#### Scenario: Only other teams have enough
- **WHEN** the team's game set has 3 beaten rounds
- **THEN** facts come from other teams, and the tip says so

#### Scenario: Too few everywhere
- **WHEN** no group reaches 6 beaten rounds from 2 games
- **THEN** the tip says "no clear answer" with the number of rounds found, and still lists them

### Requirement: Both counts for every fact
Each fact about what the other team did MUST show how often it happened when the plan was beaten and when it worked. The tip MUST NOT say that the difference is the reason.

#### Scenario: Recon near the site
- **WHEN** defenders used recon near A in 5 of 6 beaten rounds
- **THEN** the fact also shows the count for the rounds where the plan worked

#### Scenario: Same in both
- **WHEN** something happened just as often when the plan worked
- **THEN** the fact says "just as common when it worked"

### Requirement: Keep results apart from actions
The system SHALL separate what the other team did from how the round ended. First kills, plants and end reasons MUST NOT be offered as something to try.

#### Scenario: First kill
- **WHEN** defenders got the first kill in 5 of 6 beaten rounds
- **THEN** it is listed under "How it ended"

### Requirement: Rounds to watch
Every tip SHALL offer 2 to 4 beaten rounds, or fewer if fewer exist, and each MUST open in the replay at 10 seconds.

#### Scenario: Pick rounds
- **WHEN** a tip has 8 beaten rounds
- **THEN** it offers up to 4, newest first and from different games where possible, with teams and agents

### Requirement: Ideas are copied, not invented
A "Test in practice" line MUST be based on a fact from beaten rounds and name the rounds it copies. It MUST NOT copy something that was more common when the plan worked. Every tip MUST carry the note "Ideas to test in practice, not proven counters."

#### Scenario: More common when the plan worked
- **WHEN** something happened in 5 of 27 beaten rounds and in 19 of 37 rounds where the plan worked
- **THEN** both counts are shown, and the tip does not suggest it

#### Scenario: No idea left
- **WHEN** none of the counts shown in the tip may be suggested
- **THEN** the tip says that there is nothing to try and that nothing above was more common when the plan was beaten
- **AND** it says nothing about the counts in the table below it

#### Scenario: Idea without a round
- **WHEN** the AI suggests something that no listed fact supports
- **THEN** the line is removed

### Requirement: No promises
A tip MUST NOT say or hint that something works, wins more or is the best answer. The only exception is a general rule that held on older and newer games, shown with its counts.

#### Scenario: AI promises a win
- **WHEN** the AI writes "stack A to win these rounds"
- **THEN** the line is removed

#### Scenario: Tested general rule
- **WHEN** a rule passed every step of the test, and holds on this map
- **THEN** the tip shows it with both shares and the number of rounds, in a sentence made by code

#### Scenario: Rule doesn't hold on this map
- **WHEN** a rule passed, but points the other way on this map or has too few rounds there
- **THEN** that rule is not shown

#### Scenario: Nothing held up
- **WHEN** the test ran and no rule passed
- **THEN** the tip says how many things were tested in how many rounds, and that none held up

### Requirement: Works without AI
The tip SHALL show the same facts, counts and rounds when AI is off.

#### Scenario: No account
- **WHEN** no AI service is set up
- **THEN** the panel shows the facts in sentences made by code, with the rounds to watch
