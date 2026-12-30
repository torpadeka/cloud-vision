## ADDED Requirements

### Requirement: Data stays outside the project
The system MUST refuse to write imported matches, map files, models or saved AI text inside the project folder.

#### Scenario: Wrong folder set
- **WHEN** `CLOUDVISION_DATA_DIR` points inside the project
- **THEN** the app stops and explains why

### Requirement: Check before every commit
The system SHALL provide `uv run cloudvision check-repo` and run it before each commit. It MUST block match data, trained models, the prototype folder and API keys. Map files are allowed only without match content.

#### Scenario: Map file with match content
- **WHEN** a staged map file holds a player, a time or a match ID
- **THEN** the commit is blocked

#### Scenario: Data file added by force
- **WHEN** someone stages a `.zst`, `.jsonl`, `.npz`, `.pkl` or imported match file
- **THEN** the commit is blocked and the file is named

#### Scenario: Made-up match files
- **WHEN** someone stages generated sample files
- **THEN** they are blocked too, because the repo holds only the generator

### Requirement: Local use only
The server MUST listen on this computer only, and MUST NOT send match data anywhere.

#### Scenario: Another device on the network
- **WHEN** another device tries to open the app
- **THEN** it can't connect

### Requirement: Keys stay on the server
The AI key MUST stay on the server side, in `.env` or in the output folder. It MUST NOT appear in the page, in logs, in saved AI text or in git.

#### Scenario: Staging the file with the key
- **WHEN** someone stages `.env`
- **THEN** the commit is blocked

#### Scenario: Looking at the page source
- **WHEN** someone searches the built page and its network traffic
- **THEN** no key is found
