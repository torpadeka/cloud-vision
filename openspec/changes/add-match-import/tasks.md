## 1. Project setup

- [x] 1.1 Create `.gitignore` that covers `prototype/`, `.github/modernize/`, data types, `.env`, `node_modules/`, `.venv/` and build output, then run `git init` and check that `git status` lists none of them
- [x] 1.2 Create the Python package with uv (Python 3.13), the `cloudvision` command and pytest
- [x] 1.3 Create the web app with Vite, React, TypeScript and Vitest
- [x] 1.4 Add shared PyCharm run configurations in `.run/`: start the app, Python tests, web dev server, web tests
- [x] 1.5 Clone the GRID data next to the project with a sparse checkout (`meta`, `val`, `val-ability-supplements`)
- [x] 1.6 Start `docs/build-log.md`: per work session, what was built, which JetBrains tool and agent helped, and what a person changed

## 2. Data safety

- [x] 2.1 Write the settings module with both data folders and the "not inside the project" check
- [x] 2.2 Write `check-repo` and hook it to every commit
- [x] 2.3 Test that a staged fake data file, a generated sample file and a fake key are blocked, and normal code passes

## 3. Import

- [x] 3.1 Read a GRID file as a stream, one map only
- [x] 3.2 Build rounds: sides, winner, end reason, start, end, real players, held items, money and round type
- [x] 3.3 Add positions, and the "where at time T" rule with tests for all four cases
- [x] 3.4 Add casts from the ability file with the precision label
- [x] 3.5 Add kills, damage, assists, plants and defuses
- [x] 3.6 Write the map file and the import report, with a format number
- [x] 3.7 Add bulk import that runs in parallel, continues after a stop and works on Windows

## 4. Sample matches

- [x] 4.1 Write the generator: made-up map with a ramp, a box and an upper floor, four teams, eight matches
- [x] 4.2 Check that two runs give identical files and that the import report has no gaps
- [x] 4.3 Create and import the sample files on first start

## 5. App

- [x] 5.1 Build the catalog from `meta/games.csv`, with reasons for unusable maps
- [x] 5.2 Add the FastAPI server: files, status, import with progress
- [x] 5.3 Build the match list with filters, search, disabled maps and empty states
- [x] 5.4 Add read-only mode for when no server answers
- [x] 5.5 Add `doctor`
- [x] 5.6 Take colors, type and spacing from the prototype, in light and dark

## 6. Check

- [x] 6.1 Import the six FlyQuest Red games and compare with section 14.6: 143 rounds, 49 of 76 and 31 of 67 won, and all round types
- [x] 6.2 Import 20 random maps from other events and read every report for gaps
- [x] 6.3 Confirm in the browser: open, close and reopen a real match and a sample match
