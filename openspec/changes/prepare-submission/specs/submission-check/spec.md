## ADDED Requirements

### Requirement: One command checks the entry
The system SHALL provide `uv run cloudvision check-submission`. It runs the repo check on all files and the whole git history, all tests and the demo build, checks that the license file and README sections exist, and lists what a person must still confirm.

#### Scenario: Data in an old commit
- **WHEN** match data exists in any earlier commit
- **THEN** the check fails and names the commit and file

#### Scenario: Pull request without a branch
- **WHEN** GitHub has a commit that this clone doesn't have
- **THEN** the check fails and says how to get it, because that commit is public too

#### Scenario: Not what GitHub has
- **WHEN** something is not committed, or the checked commit is not the newest `main` on GitHub
- **THEN** the check fails, because something else would be submitted than what was tested

#### Scenario: Somebody's own folder
- **WHEN** a shared PyCharm file names a folder on somebody's PC or holds personal settings
- **THEN** the check fails and names the file

#### Scenario: All good
- **WHEN** everything passes
- **THEN** it prints the open manual items: video link, category, Devpost text, demo link and team members

### Requirement: Runs from an empty folder
The README MUST take someone from an empty folder to a running app on Windows, first with made-up matches and then with GRID data.

#### Scenario: Another PC
- **WHEN** someone follows the README on a PC that never had the project
- **THEN** the app starts with made-up matches, and with real ones after the data steps

### Requirement: All required items
The entry SHALL have a public repo with an open-source license at its root, a demo link, a text description, a method write-up, the category "VALORANT Tactical Scouting, Utility Placement & Operator Profiler", and a public YouTube video of at most 3 minutes.

#### Scenario: JetBrains tools
- **WHEN** a judge reads the description
- **THEN** it says which JetBrains tools we used and what each one did, with matching files in the repo

#### Scenario: Video length
- **WHEN** the video is uploaded
- **THEN** it is 3 minutes or shorter, public, and shows the app working

### Requirement: Honest about limits
The README and the method write-up MUST say that landing spots are not recorded, that tips are ideas to test, and how each model did on unseen matches.

#### Scenario: Judge reads the method
- **WHEN** a judge reads how the 3D maps are built
- **THEN** they find the test results and the known weak spots

### Requirement: No logos and no false ties
The app, the video and the repo MUST NOT use logos of Cloud9, JetBrains, GRID or Riot, or suggest that they support the project.

#### Scenario: README
- **WHEN** the README names those companies
- **THEN** it does so in plain text and says that the project is not made or endorsed by them
