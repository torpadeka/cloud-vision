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

## Match coverage

The hackathon GRID dataset covers January 2025 to September 2026. It includes VCT Americas 2025, Masters Toronto 2025 and Game Changers in 2025 and 2026. Newer matches are outside that dataset. **Pro matches** shows the dates and event list for the data on your computer.

## Commands

| Command | What it does |
| --- | --- |
| `uv run cloudvision` | Starts the app |
| `uv run cloudvision doctor` | Checks the setup and says how to fix problems |
| `uv run cloudvision import --map haven` | Imports many matches ahead of time (also `--all`, or IDs) |
| `uv run cloudvision build-map haven` | Builds the 3D map and our own flat drawing of it from all matches on it (also `--all`) |
| `uv run cloudvision site-meter haven` | Tests the site meter on a map and saves its values for the replay (also `--all`) |
| `uv run cloudvision win-chance` | Tests the win chance on all imported matches and saves their rounds to watch |
| `uv run cloudvision map-pictures` | Draws all built maps on one page, to look for mistakes |
| `uv run cloudvision samples --again` | Creates the made-up matches and their map again |
| `uv run cloudvision check-repo --all` | Looks for match data and keys in the whole repository |

## Replay

Open a match and click a round number. Both teams move on Riot's minimap, which the app loads once onto your computer when it starts. Without it, the app draws the map itself. If a map has no drawing yet, run `uv run cloudvision build-map --all` once.

The strip of rounds shows the score, and who won each round and how. Point at a round for the side and what both teams bought. Click a player or a team to see only them. The address keeps the round, the time and that choice, so you can reload the page or send someone the link.

| Key | What it does |
| --- | --- |
| Space | Play or pause |
| Left, Right | One second back or forward |
| Shift + Left, Shift + Right | Previous or next kill, plant or defuse |
| Escape | Show everyone again |
| +, - | Zoom in or out on the map |
| 0 | Show the whole map |

Where it gets crowded, zoom in with the mouse wheel, a pinch or the buttons on the map, and drag to move it. Dots and signs keep their size, so they move apart. With Tab on the map, the arrow keys move it. The map stays close when you open another round, and a click on an event brings its place into view. On a small window where the page itself scrolls, hold Ctrl to zoom with the wheel.

A dot fades when its position is more than 5 seconds old. Point at a player, on the map or in the list, to see how old it is.

**Events**, next to the map, lists every kill, plant, defuse and use of utility. Click one to go to its exact moment. A kill marks both players. Utility gets a sign where the player stood for 5 seconds: its shape is the type, the letter is the agent and the arrow is the aim. The data does not say where it landed. Abilities that are placed on a map screen or from far away, such as Omen's smokes, have no arrow, because the aim says nothing about them.

The app also loads Riot's ability icons onto your computer when it starts. They show in the list, and on the map behind the player. Without them, our own signs stand alone.

### Open a throw in 3D

Click a utility sign, its event or a throw in the match summary. The replay pauses at that throw. The white ring marks the recorded spot and the dashed line shows the aim. Drag the time bar to move both views. Close the drawer or press Escape to keep watching from there.

Drag to orbit, right-drag or drag with two fingers to move, and scroll or pinch to zoom. With keyboard focus on the 3D map, use the arrows to orbit, Shift and arrows to move, + and − to zoom and 0 to reset. **Thrower's view** looks along the recorded direction with an approximate eye height and field of view.

Pale floor is estimated. Wall heights are illustrative. If a throw has no position, the map lacks enough measured floor or the browser cannot start WebGL 2, the card explains why and shows the available facts.

The names and types of all abilities are in `src/cloudvision/abilities.json`. A match with an ability that is not in there still opens, and "What the data is missing" on its page names the ability.

### Compare rounds

On a match summary, choose **Open N rounds together** to stack their player positions at the same time. Circles are attackers and squares are defenders. Use **One round** to inspect the list one at a time, or click a dot to open its original replay. There, the next and previous round are the ones of your list. **Show** narrows the picture to one team or player. The address keeps the list, the time and that choice, so you can share it. Rounds that can't be opened on your computer are left out, and the page says how many.

### Site meter

On attack rounds, the replay shows which site the attackers' positions point to, if they plant. It changes every 5 seconds, names a site from 70%, and only uses what was recorded before that moment. At the plant it shows the real site and when the meter first settled on it.

Run `uv run cloudvision site-meter --all` once after `build-map`, and again after adding matches. It takes about a minute. The meter shows only on maps where it beats counting the players near each site, on matches it never learned from. The made-up matches have it from the start.

## Rounds to watch

The page of a match lists the rounds to watch first: the three with the biggest swing in the chance to win, and every round won from under 20%. Each has one line on what happened and opens at that moment.

Run `uv run cloudvision win-chance` once after importing matches, and again after adding some. It takes less than two minutes and needs matches from at least 4 series. The chance knows who is alive, the spike, the time and what both teams bought. A match is never scored by a model that learned from its series, and on maps where the test fails, the list is hidden. The made-up matches have their own model. The app works it out by itself, a minute or two after the first start.

## Players

Below the rounds to watch, a table shows what each player did: round swing, opening duels won and lost, trades, and clutches with their result. Click a column to sort by it, and a number to open its rounds with only that player brought out. A clutch opens at the moment the player was alone.

The numbers describe one match and are never added up to a rating. Round swing needs the win chance from above. The others are there for every imported match.

## Plans

"What each team kept doing" names the plan of each team 10 seconds into every round, from where its five players stood. It counts how often they used each plan and how often they won, apart for attack, defense, gun rounds, low buys and pistol rounds. Click a count to open its rounds.

Haven follows its own rules, listed in `docs/haven-rules.md`. Other maps use the areas that `cloudvision build-map` learned. Plans stay off on a map whose areas failed their test, such as Bind, and the page says why.

## Utility

"Most used utility" shows what each team relied on, such as "Toxic Screen from B Site, before the round, 12 of 12 rounds". Open a count to see each throw, and click one to watch it in the replay. Below it is the damage each player did with abilities, apart from weapons.

A place is where the player stood. The data records neither where utility landed nor who was flashed, and the page says so.

## Operator

For each team and side, this shows who started rounds with an Operator and how many of those they won, their opening duels, and what the other players had. A map shows where they stood at 10 seconds and at each Operator kill, with the number of rounds on each mark. Click a mark to open its rounds.

## AI text

The app can turn its counted facts into short text with any OpenAI-style service. It is optional. Without it, the app shows the facts' own sentences.

Open **Settings** in the app and pick OpenRouter, a model on this PC (Ollama or LM Studio) or another address. The test on that page sends made-up facts and shows how many lines passed. For OpenRouter, the page lists only models with a fixed answer shape and zero storage, with their prices. We suggest Claude Haiku 5.5. If it gives no usable text, Claude Sonnet 5.6 writes it instead. Any other model you pick is never swapped.

You can also copy `.env.example` to `.env` and fill in the `CLOUDVISION_AI_` values. What you save in the app wins over that file. `uv run cloudvision doctor` shows which one is in use.

A key saved in the app is a plain file in the output folder, outside this project. Only your user account can read it on macOS and Linux, and the page only ever gets its last four characters.

Only the facts are sent: their ID, sentence and names. Code checks every line that comes back and removes numbers, names and promises the facts don't hold. The match data license asks for a service that neither stores nor trains on requests. With OpenRouter the app asks for that on every request. With any other service, check it yourself.

## Tests

```bash
uv run pytest
npm --prefix web test
```

They need no match data. Checks against real matches are skipped if the data is not there.

## Never commit match data

The match data is licensed and stays outside this folder. Every commit runs `uv run cloudvision check-repo`, which stops data files and API keys.

Match data is provided by GRID. Minimaps and ability icons belong to Riot Games, are loaded on your own computer and are not part of this repo.

CloudVision isn't endorsed by Riot Games and doesn't reflect the views or opinions of Riot Games or anyone officially involved in producing or managing Riot Games properties. Riot Games, and all associated properties are trademarks or registered trademarks of Riot Games, Inc.
