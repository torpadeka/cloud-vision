## ADDED Requirements

### Requirement: One command starts the app
The system SHALL start the server and open the app in the browser with one command, `uv run cloudvision`, on Windows without WSL.

#### Scenario: First start
- **WHEN** someone runs the command on a PC with Python, uv and a built web app
- **THEN** the match list opens in the browser

#### Scenario: No GRID data yet
- **WHEN** the GRID data folder doesn't exist
- **THEN** the app starts with the made-up matches and says how to add real ones

#### Scenario: Port already in use
- **WHEN** the usual port is taken
- **THEN** the app uses another free port and prints the address

### Requirement: Setup check
The system SHALL provide `uv run cloudvision doctor`, which checks the GRID data folder, the output folder, free disk space and the AI service, and says how to fix each problem.

#### Scenario: GRID data is missing
- **WHEN** the GRID folder doesn't exist
- **THEN** the check prints the clone commands and the folder it expects

#### Scenario: No AI service
- **WHEN** no AI service is set up
- **THEN** the check says that AI text is off and everything else works

### Requirement: The app also runs as plain files
The page MUST work from a plain web server without the Python server, in read-only mode.

#### Scenario: No server behind the page
- **WHEN** the page loads and `/api/status` doesn't answer
- **THEN** it shows the matches stored next to it and hides import and AI buttons

### Requirement: Same look as the prototype
The app SHALL use the prototype's colors, type and spacing, in light and dark.

#### Scenario: Dark mode
- **WHEN** the computer is set to dark mode
- **THEN** the app opens in the prototype's dark colors, and all text stays readable

### Requirement: Clear error messages
The system SHALL show errors in plain words with a next step, and MUST NOT show an empty page or a stack trace.

#### Scenario: A match file can't be read
- **WHEN** an imported file is damaged
- **THEN** the app says which match failed and offers to import it again

#### Scenario: Something unexpected breaks
- **WHEN** a page fails with an error nobody expected
- **THEN** a message with a way back is shown instead of an empty page
