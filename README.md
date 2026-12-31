# CloudVision

Review VALORANT matches round by round, see every piece of utility where it was used, and learn how an opponent's plans were beaten.

Our entry for the Cloud9 x JetBrains hackathon "Sky's the Limit". **Work in progress.**

## Start

You need [uv](https://docs.astral.sh/uv/) and [Node.js](https://nodejs.org/) 22.12 or newer.

```bash
npm --prefix web ci
npm --prefix web run build
uv run cloudvision
```

The app opens in your browser with made-up matches. `uv run cloudvision doctor` checks your setup and shows how to add the real ones.

In PyCharm, open the folder and pick **CloudVision** in the run menu. The other entries there start the tests and the web dev server.

## Commands

| Command | What it does |
| --- | --- |
| `uv run cloudvision` | Starts the app |
| `uv run cloudvision doctor` | Checks the setup and says how to fix problems |
| `uv run cloudvision import --map haven` | Imports many matches ahead of time (also `--all`, or IDs) |
| `uv run cloudvision build-map haven` | Builds the 3D map from all matches on it (also `--all`) |
| `uv run cloudvision samples --again` | Creates the made-up matches and their map again |
| `uv run cloudvision check-repo --all` | Looks for match data and keys in the whole repository |

## Tests

```bash
uv run pytest
npm --prefix web test
```

They need no match data. Checks against real matches are skipped if the data is not there.

## Never commit match data

The match data is licensed and stays outside this folder. Every commit runs `uv run cloudvision check-repo`, which stops data files and API keys.

Match data is provided by GRID. This project is not endorsed by Riot Games.
