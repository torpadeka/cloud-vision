## ADDED Requirements

### Requirement: The AI gets only counted facts
The system SHALL send the AI only finished facts with their numbers, names and IDs. It MUST NOT send match files, positions over time or player IDs.

#### Scenario: Look at the request
- **WHEN** a developer opens the saved request
- **THEN** it holds only facts and instructions

### Requirement: Every line is checked by code
The system MUST remove any AI line that names an unknown fact, holds a number or name that isn't in its facts, or makes a banned claim.

#### Scenario: Invented number
- **WHEN** the AI writes "8 of 12" and its fact says 7 of 12
- **THEN** the line is removed and never shown

#### Scenario: Invented name
- **WHEN** a line names a player, agent, ability or place that isn't in its facts
- **THEN** the line is removed

#### Scenario: Banned claim
- **WHEN** a line says something works, is the best, always happens, will happen or raises the chance to win
- **THEN** the line is removed

### Requirement: Every line opens its rounds
Each shown AI line SHALL link to the rounds behind its facts, and MUST be marked as written by AI.

#### Scenario: Click a line
- **WHEN** the coach clicks an AI line
- **THEN** the rounds behind it open in the replay

### Requirement: Works without AI
The system SHALL show the facts' own sentences when there is no account, no internet, no valid answer, or no line left after checking.

#### Scenario: No account
- **WHEN** no AI service is set up
- **THEN** the page is complete, with a note that AI text is off

### Requirement: Fallback for the suggested model
If the suggested model on OpenRouter gives no usable text, the system SHALL ask the fallback model once under the same rules. It MUST NOT swap any other model the user picked.

#### Scenario: The suggested model fails
- **WHEN** Claude Haiku 5.5 is chosen and fails, or the checks remove all its lines
- **THEN** Claude Sonnet 5.6 writes the text, and each line names it

#### Scenario: Another model would not help
- **WHEN** the key is wrong, the account has no credit or there is no internet
- **THEN** no second model is asked

### Requirement: Saved and reused
The system SHALL save each AI text and reuse it until its facts change.

#### Scenario: Open the page again
- **WHEN** the same match is opened a second time
- **THEN** the saved text appears at once and no new request is sent

#### Scenario: Another model
- **WHEN** the user switches to another model
- **THEN** saved texts stay, with the name of the model that wrote them, until the user asks to write them again
