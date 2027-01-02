## ADDED Requirements

### Requirement: Public demo without match data
The system SHALL publish the app on Vercel as plain files that contain only made-up matches, map files without match content, and results from models trained on made-up games.

#### Scenario: Open the link
- **WHEN** a judge opens the demo on a normal laptop
- **THEN** a made-up match can be reviewed in 2D and 3D, with summary, lineups and tips, without installing or signing in

#### Scenario: A map the judge knows
- **WHEN** the organizers have not objected to public map shapes
- **THEN** the made-up matches are played on Haven, and otherwise on the made-up map

#### Scenario: Search the published files
- **WHEN** the published files are searched for real series IDs, team names and keys
- **THEN** nothing is found

#### Scenario: Something is found before publishing
- **WHEN** the search before a deployment finds match data or a key
- **THEN** nothing is published, and the file is named

#### Scenario: Running on localhost
- **WHEN** someone starts the app on their own PC
- **THEN** it works as before, without Vercel and without an access code

### Requirement: The access code opens real matches and live AI
The site SHALL show real matches and live AI only after a function on Vercel has accepted the access code. The code goes only to the team, the judges and the organizers. It MUST NOT be in the repo or in the published files.

#### Scenario: No code
- **WHEN** a visitor has no code
- **THEN** everything with made-up matches works, and locked parts say what they need

#### Scenario: The code was changed
- **WHEN** the code is changed on Vercel and the site is deployed again
- **THEN** everyone who used the old code is locked out, also on the addresses of older deployments

### Requirement: The browser loads real matches from Cloud9
The browser SHALL load real matches straight from Cloud9's data repo at a fixed commit and import them on the visitor's computer. Our site MUST NOT receive, store or pass on match files, or results of a single real match.

#### Scenario: Watch the network
- **WHEN** someone with the code opens a real match
- **THEN** its files come from Cloud9's repo, and no request to our site holds match files or positions

#### Scenario: Same result as on a PC
- **WHEN** the same map is imported in the browser and on a PC
- **THEN** the match is the same

#### Scenario: A result is only on the PC
- **WHEN** a page needs a result that the site doesn't have, such as the site meter
- **THEN** the match still opens, and the page says what is missing

### Requirement: Backup when the import can't run
If the browser can't import or Cloud9's repo can't be reached, the site SHALL say so and keep the made-up matches working. It MUST NOT load match files from another place.

#### Scenario: Import fails
- **WHEN** Python can't start in the browser, or a download fails
- **THEN** a message says what happened and points to the video and the desktop app, and the made-up matches still open

### Requirement: Real matches end with judging
Real matches SHALL switch off when judging ends, on 3 February 2027 at 15:00 PT, and one setting SHALL switch them off earlier. Live AI SHALL have its own switch.

#### Scenario: After the end date
- **WHEN** someone with a valid code opens the site after judging ended
- **THEN** no real match opens, also not one saved in that browser, and the made-up matches still work

### Requirement: Start here
The first screen SHALL say that the matches are made up, link to the video with real matches, and lead to four things to try: a round, a throw in 3D, the match summary and a tip.

#### Scenario: Two-minute visit
- **WHEN** a judge follows the four links
- **THEN** each one opens at the right moment without any further setup

### Requirement: AI text is saved and marked
AI text for the made-up matches MUST be saved with them and marked as written by AI. The published files MUST NOT contain a key, and the browser MUST NOT call an AI service itself.

#### Scenario: Watch the network
- **WHEN** a judge without the access code uses every page
- **THEN** no AI text is requested, from our site or from an AI service

### Requirement: Live AI has limits
The function for live AI SHALL check the access code first, use a fixed model and fixed instructions, and limit the size and number of requests. It SHALL work for made-up and real matches. The key MUST have a hard spending cap. The function gets only counted facts, as `ai-writer` says, and MUST NOT store or log them.

#### Scenario: With the code
- **WHEN** someone with the code asks for AI text on a made-up match
- **THEN** the checked text appears, marked as written by AI

#### Scenario: No valid code
- **WHEN** a request comes without a valid code
- **THEN** it is refused, and nothing is sent to the AI service

#### Scenario: Limit reached
- **WHEN** live AI is off, over its limit or not reachable
- **THEN** the page shows the facts' own sentences
