## Why

The prototype shows one fixed opponent on one map, and its import scripts don't run on Windows. Every other feature needs the same start: any match from the GRID files, turned into clean rounds the app can trust, without licensed data ever ending up in git.

## What Changes

- Set up the project: Python package, web app, one start command, tests, PyCharm run configurations and a git repository.
- Show a match list with every usable map in the GRID data (1,983 of 2,081 today).
- Import any of those maps into one JSON file with rounds, players, buys, positions, casts, kills, damage, plants and defuses.
- Import all games of a map in one go, for the features that compare teams.
- Add made-up sample matches, written in the same file format as GRID, for tests and for people without the data.
- Block match data and API keys from reaching the project folder or git.

Left out: the replay itself, map drawings, any analysis, and live matches.

## Capabilities

### New Capabilities
- `app-shell`: starting the app, its pages, its error messages, and running it without a server.
- `match-catalog`: the list of matches a coach can open, and why some can't be opened.
- `match-import`: the exact rules for turning GRID files into rounds.
- `sample-matches`: made-up matches that go through the same import.
- `data-safety`: keeping licensed data and keys out of the project folder, git and the network.

### Modified Capabilities

None. This is the first change.

## Impact

- New folders `src/cloudvision/`, `web/` and `tests/`, plus `pyproject.toml`, `web/package.json`, `.gitignore` and `.run/`.
- New dependencies: zstandard, orjson, numpy, fastapi, uvicorn, react, vite, vitest, pytest.
- Needs a clone of the GRID data next to the project: about 1 GB to download and 2 GB on disk, because git keeps its own copy. Imported maps go to `../cloudvision-data`.
- `prototype/` stays on this PC as a reference. It holds licensed data, so git ignores the whole folder.
- The prototype's Bun and `fork` scripts are replaced, not reused.
