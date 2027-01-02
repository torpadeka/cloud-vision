## ADDED Requirements

### Requirement: One page for the players
The system SHALL make a one-page plan with the parts "When we defend" and "When we attack". Each line has a label, a short sentence, its count and a link to its rounds.

#### Scenario: Without AI
- **WHEN** AI is off
- **THEN** the page is complete, with lines made by code

#### Scenario: Print
- **WHEN** the coach prints the plan
- **THEN** it fits on one A4 page

### Requirement: The coach has the final call
The system SHALL give each part a field for the coach's own plan, save it on this PC, and MUST NOT change it or send it to the AI.

#### Scenario: New AI draft
- **WHEN** the coach asks for a new draft
- **THEN** their own text stays as it is

### Requirement: AI draft from facts only
The AI draft SHALL go through the checks in `ai-writer`, and MUST be marked as a draft until the coach accepts it. On paper and in the copied text, a part with lines by AI MUST say so, also after that.

#### Scenario: Number not in the facts
- **WHEN** a line has a number that isn't in its facts
- **THEN** the line is removed

#### Scenario: Players get the plan on paper
- **WHEN** the coach prints or copies a part with accepted or prepared lines by AI
- **THEN** the part says "Includes text written by AI"

#### Scenario: Answer was cut off
- **WHEN** the AI stops for any reason other than a normal end
- **THEN** the draft isn't used and the lines made by code stay
