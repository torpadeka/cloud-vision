## ADDED Requirements

### Requirement: Public demo without match data
The system SHALL publish the app as plain files that contain only made-up matches, map files without match content, and results from models trained on made-up games.

#### Scenario: Open the link
- **WHEN** a judge opens the demo on a normal laptop
- **THEN** a made-up match can be reviewed in 2D and 3D, with summary, lineups and tips, without installing or signing in

#### Scenario: A map the judge knows
- **WHEN** the organizers have not objected to public map shapes
- **THEN** the made-up matches are played on Haven, and otherwise on the made-up map

#### Scenario: Search the published files
- **WHEN** the published files are searched for real series IDs, team names and keys
- **THEN** nothing is found

### Requirement: Start here
The first screen SHALL say that the matches are made up, link to the video with real matches, and lead to four things to try: a round, a throw in 3D, the match summary and a tip.

#### Scenario: Two-minute visit
- **WHEN** a judge follows the four links
- **THEN** each one opens at the right moment without any further setup

### Requirement: AI text is saved and marked
AI text in the demo MUST be saved with the made-up matches and marked as written by AI. The demo MUST NOT contain a key or call an AI service.

#### Scenario: Watch the network
- **WHEN** a judge uses every page
- **THEN** no request goes to an AI service
