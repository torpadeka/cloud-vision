# CloudVision

Review VALORANT matches round by round, see every piece of utility where it was used, and learn how an opponent's plans were beaten.

CloudVision is for coaches and analysts. It reads the match data of professional games and turns it into rounds to watch. Every number on its pages can be opened, down to the moment it came from.

Our entry for the hackathon "Sky's the Limit" by Cloud9 and JetBrains, in the category VALORANT Tactical Scouting, Utility Placement & Operator Profiler.

![A round in the replay. Left: both teams on a flat map of Haven. Right: the same moment in 3D, with a thrown Incendiary, its aim and the area where it hurt someone.](docs/images/replay-3d.png)

*All pictures here show made-up matches with made-up teams, on our own drawing of the map.*

- **Replay:** watch any round on the map, with every kill, plant and use of utility. Open a throw in 3D and look through the thrower's eyes.
- **Match summary:** the rounds that decided the match, what each player did, the economy, and who held the Operator where.
- **Lineups:** the throws a team repeats, from which spot, how often, and which plan they often came with.
- **Scouting:** a report about any team on any map, and one printed page for the players.
- **How a plan was beaten:** the rounds in which it failed, what the other team did in them, and what to try in practice.

![Rounds to watch: five rounds with one sentence each on what happened, and a table of what each player did.](docs/images/rounds-to-watch.png)

![The lineups of a team on Haven: a list of abilities, five numbered spots on the map, and how many rounds each was used in.](docs/images/lineups.png)

![Two tables next to each other: how often defenders did something in rounds where the plan was beaten, and how often in rounds where it worked.](docs/images/how-beaten.png)

How it works, how well each part did in its test, and what it can't do is in [docs/method.md](docs/method.md).

## Quick start

This starts the app with made-up matches. It needs no account, no key and no match data.

1. Install [Git](https://git-scm.com/), [uv](https://docs.astral.sh/uv/) and [Node.js](https://nodejs.org/) 22.12 or newer. You don't need to install Python, because uv brings the right version.
2. Open a terminal in an empty folder and run these commands one after the other:

```bash
git clone https://github.com/torpadeka/cloud-vision.git
cd cloud-vision
npm --prefix web ci
npm --prefix web run build
uv run cloudvision
```

The app opens in your browser. The first start can take a few minutes, because it makes the matches. The page shows how far it is. Everything it writes goes to `cloudvision-data`, next to the project folder. To stop it, press Ctrl+C in the terminal.

If something doesn't work, `uv run cloudvision doctor` checks your setup and says how to fix it.

In PyCharm, open the folder and pick **CloudVision** in the run menu. The other entries there start the tests and the web dev server.

## Real matches from GRID

The real matches are not part of this project. They come from the [data repo of the hackathon](https://github.com/cloud9esports/stl-hackathon-2026-grid-starter), and its license says who may use them and until when. Read it first.

1. In the `cloud-vision` folder, download the data next to the project. It is about 1 GB to download and 2 GB on disk.

```bash
git clone --filter=blob:none --sparse https://github.com/cloud9esports/stl-hackathon-2026-grid-starter.git ../stl-hackathon-2026-grid-starter
git -C ../stl-hackathon-2026-grid-starter sparse-checkout set meta val val-ability-supplements
```

2. Start the app again with `uv run cloudvision`. The real matches are now under **Pro matches**. A match is imported when you first open it, which takes a few seconds.
3. Some parts first learn from many matches. To turn them all on for one map, such as Haven, stop the app and run:

```bash
uv run cloudvision import --map haven
uv run cloudvision build-map haven
uv run cloudvision win-chance
uv run cloudvision site-meter haven
uv run cloudvision similar-rounds haven
uv run cloudvision find-rules
```

For Haven, all six took about 3 minutes on our PC. For every map, use `--all` instead of `--map haven` and `haven`. That needs about 1 GB more on disk and takes longer: importing took us about 5 minutes, and the site meter between 1 and 8.

To keep the data somewhere else, copy `.env.example` to `.env` and set the two folders there. They must be outside the project.

The data covers January 2025 to September 2026. It includes VCT Americas 2025, Masters Toronto 2025 and Game Changers in 2025 and 2026. **Pro matches** shows the dates and events of the matches on your computer.

AI text is optional and off at first. [AI text](#ai-text) says how to set it up.

## Limits

- **The data doesn't record where utility landed,** or who was flashed. The app shows where a player stood and aimed. A landing is only shown as an estimate, or after somebody confirmed it in a custom game.
- **Tips are ideas to test in practice, not proven counters.** We tested whether past rounds can tell what beats a plan. They can't.
- **A report says what a team did, not what it will do.** A team's past games hardly helped to name its next site.
- **Positions are not a video.** A player's position changes about every 1.7 seconds in the data.
- **The 3D maps are measured from where players were.** The floor is real, the height of walls is not.
- **Some maps miss some parts.** Each map has to pass a test for each part. Plans are off on Bind, for example, and the page says why.

Each model was tested on matches it never learned from:

| Part | Result | Simple guess on the same rounds |
| --- | --- | --- |
| Chance to win a round | error of 0.131, lower is better | 0.142 when counting players and the plant |
| Site meter on Haven, 20 seconds in | right in 3,403 of 5,208 rounds, 65.3% | 62.2% when counting the players near each site |
| Similar rounds on Haven | same plant site in 59.5% of 4,926 rounds | 43.1% when always naming the same site |

The gains are small, and the site meter is off on 8 of 14 real map files because it couldn't prove one there. All maps and weak spots are in [docs/method.md](docs/method.md).

## Commands

| Command | What it does |
| --- | --- |
| `uv run cloudvision` | Starts the app |
| `uv run cloudvision doctor` | Checks the setup and says how to fix problems |
| `uv run cloudvision import --map haven` | Imports many matches ahead of time (also `--all`, or IDs) |
| `uv run cloudvision build-map haven` | Builds the 3D map and our own flat drawing of it from all matches on it (also `--all`) |
| `uv run cloudvision site-meter haven` | Tests the site meter on a map and saves its values for the replay (also `--all`) |
| `uv run cloudvision similar-rounds haven` | Tests similar rounds on a map and saves the places they are searched in (also `--all`) |
| `uv run cloudvision win-chance` | Tests the win chance on all imported matches and saves their rounds to watch |
| `uv run cloudvision find-rules` | Tests on all imported matches whether anything beats a plan for every team |
| `uv run cloudvision map-pictures` | Draws all built maps on one page, to look for mistakes |
| `uv run cloudvision samples --again` | Creates the made-up matches and their map again |
| `uv run cloudvision save-demo` | Saves the app with the made-up matches as plain files, for a web server without Python. With `--map haven`, they are played on the real Haven |
| `uv run cloudvision collect-maps` | Collects the real maps for the public site and says how large they are |
| `uv run cloudvision check-site FOLDER` | Stops a folder with match data, Riot's pictures or keys before it goes online |
| `uv run cloudvision find-real-names FOLDER` | Stops a folder with real teams, players or match IDs before it goes online |
| `uv run cloudvision check-repo --all` | Looks for match data and keys in the whole repository |
| `uv run cloudvision check-submission` | Checks everything before we submit, and lists what is left to do by hand |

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

**Events**, next to the map, lists every kill, plant, defuse and use of utility. Click one to go to its exact moment. A kill marks both players. Utility gets a sign where the player stood for 5 seconds: the icon is the ability, the small dot is where they stood and the arrow is the aim. Point at it for the type, the agent and what is known about where it landed. Abilities that are placed on a map screen or from far away, such as Omen's smokes, have no arrow, because the aim says nothing about them.

The data never records where utility landed, so every throw has one of these labels, in its card and in the list. If several fit, the first one counts:

| Label | What it means | On the map |
| --- | --- | --- |
| Confirmed | Somebody marked it after copying the lineup in a custom game, see [Lineups](#lineups) | A ring with a dot |
| Estimated area | It hurt someone here | A soft area, 10 m wide, around the first victims |
| Estimated line | It follows the aim, like Viper's wall | A soft line along the aim |
| Near the player | It is placed close to where they stand | A soft area around the player |
| Not known yet | The data does not record it | Nothing |
| Not possible to know | It is placed on a map screen or from far away | Nothing |
| Not tracked | The spot and the aim matter more than a landing | Nothing |

A landing shows only while its throw is open, on the flat map and in 3D. The card of a confirmed one has its note and date, and who it hurt.

The app also loads Riot's ability icons onto your computer when it starts. They show in the list and on the map. Without them, you see our own signs: the shape is the type and the letter is the agent.

### Open a throw in 3D

Click a utility sign, its event, a throw in the match summary or a round on the Lineups page. The replay pauses at that throw. The white ring marks the recorded spot and the dashed line shows the aim. Drag the time bar to move both views. Close the drawer or press Escape to keep watching from there.

Drag to orbit, right-drag or drag with two fingers to move, and scroll or pinch to zoom. With keyboard focus on the 3D map, use the arrows to orbit, Shift and arrows to move, + and − to zoom and 0 to reset. **Thrower's view** looks along the recorded direction with an approximate eye height and field of view.

Pale floor is estimated. Wall heights are illustrative. If a throw has no position, the map lacks enough measured floor or the browser cannot start WebGL 2, the card explains why and shows the available facts.

The names, types and landing labels of all abilities are in `src/cloudvision/abilities.json`. A match with an ability that is not in there still opens, and "What the data is missing" on its page names the ability.

### Compare rounds

On a match summary, choose **Open N rounds together** to stack their player positions at the same time. Circles are attackers and squares are defenders. Use **One round** to inspect the list one at a time, or click a dot to open its original replay. There, the next and previous round are the ones of your list. **Show** narrows the picture to one team or player. The address keeps the list, the time and that choice, so you can share it. Rounds that can't be opened on your computer are left out, and the page says how many.

### Site meter

On attack rounds, the replay shows which site the attackers' positions point to, if they plant. It changes every 5 seconds, names a site from 70%, and only uses what was recorded before that moment. At the plant it shows the real site and when the meter first settled on it.

Run `uv run cloudvision site-meter --all` once after `build-map`, and again after adding matches. It took 1 to 8 minutes on our PCs. The meter shows only on maps where it beats counting the players near each site, on matches it never learned from. The made-up matches have it from the start.

## Match summary

The page of a match has, in this order: the score with how many rounds ahead each team was, the rounds to watch, the players and the Operator, the economy, what each team kept doing, the most used utility, and what the data is missing. Counts open their rounds or throws. A part that is off says why.

## Rounds to watch

The page of a match lists the rounds to watch first: the three with the biggest swing in the chance to win, and every round won from under 20%. Each has one line on what happened and opens at that moment.

Run `uv run cloudvision win-chance` once after importing matches, and again after adding some. It takes less than two minutes and needs matches from at least 4 series. The chance knows who is alive, the spike, the time and what both teams bought. A match is never scored by a model that learned from its series, and on maps where the test fails, the list is hidden. The made-up matches have their own model. The app works it out by itself, a minute or two after the first start.

## Players

Below the rounds to watch, a table shows what each player did: round swing, opening duels won and lost, trades, and clutches with their result. Click a column to sort by it, and a number to open its rounds with only that player brought out. A clutch opens at the moment the player was alone.

The numbers describe one match and are never added up to a rating. Round swing needs the win chance from above. The others are there for every imported match.

## Economy

One line per team shows its loadout in every round. Switch to the money left, or to both added up. From a loadout of 10,000, a round counts as a gun round. Point at a round for both teams' numbers, or click it to watch it. Below, a table shows who won when both had a gun round, when only one did, and when both bought low.

## Plans

"What each team kept doing" names the plan of each team 10 seconds into every round, from where its five players stood. It counts how often they used each plan and how often they won, apart for attack, defense, gun rounds, low buys and pistol rounds. Click a count to open its rounds.

Haven follows its own rules, listed in `docs/haven-rules.md`. Other maps use the areas that `cloudvision build-map` learned. Plans stay off on a map whose areas failed their test, such as Bind, and the page says why.

## Utility

"Most used utility" shows what each team relied on, such as "Toxic Screen from B Site, before the round, 12 of 12 rounds". Open a count to see each throw, and click one to watch it in the replay. Below it is the damage each player did with abilities, apart from weapons.

A place is where the player stood. The data records neither where utility landed nor who was flashed, and the page says so.

## Lineups

**Lineups** in the bar of a match shows the throws a team repeats on that map: who, which ability, from where, when and how often. It counts the open match and the team's five latest others. Choose other games at the top right, and every number changes with them. It needs at least two.

Abilities are sorted by what a coach can do about them: "Prepare for these spots", "Know the common spots" or "They mix it up". Pick one to see its spots on the map and the rounds in which each was used. Click a round to open the throw in the replay and in 3D, or **Watch N rounds** to open all of them together. The exact rules are in `docs/haven-rules.md`, and they are the same for every team and map.

**Where it lands** says what is known about the landing of the chosen spot. To find out more, copy the lineup in a custom game, choose **Mark where it landed**, click that place on the map and save it with a note and the date. Every throw within the lineup's limits then shows "Confirmed", in every match, on the flat map and in 3D. You can change or remove it there, or remove it from the card of any throw that it covers. Then the old label is back, unless another one covers the throw too. If a landing was saved for a lineup close by, the page says how many throws it covers here, and you can mark this lineup on its own. Abilities that are placed on a map screen can't be confirmed, because where the player stood says nothing about where they land.

Your landings are in `confirmed-landings` in the output folder, outside the project, and they never go into the public demo. If a map is rebuilt in the game, its older version keeps its own.

Below the map, **Plans and their early signs** shows what the team did in gun rounds of these games, and up to three lineups that often came with each plan, such as "10 of 13 times". Click a sign to see it on the map, or its count to watch the rounds. It describes what they did, not what they will do. In some rounds the throw came too late to warn anyone, and the page says in how many.

Games that were never opened are imported first. In the demo without a server, every choice of made-up games is saved as a file.

## Scouting an opponent

**Scouting** in the bar builds a report about any team on any map, from their six latest games there. Choose other games next to the map, and every number changes with them. The list shows the date, the opponent and the score of each game, and who played once it was read. The report is in the address, so a link opens the same one again.

- **Plans:** the map shows where the players stood 10 seconds into the gun rounds of a plan. Below it is how often they did it and won, where and when the spike was planted, how they lost, and the early signs. Next to every count is the same plan of the teams they faced in these games, so you can see what is special about this team.
- **Lost rounds:** on which site the spike was planted in the rounds they lost, how many of those were a full buy for both teams, and how many rounds like that they played in all.
- **What changed:** each lineup and each Operator player game by game, and what is gone or new in the latest of the games. This needs at least 3 games. One game can't show if something is a new plan or a one-off.
- **Everything else:** rounds by type, the most repeated lineups, the most used utility, and the Operator. Maps without plans have these too, and the page says why the plans are missing.

On the map, a letter is a player and the number behind it is how many rounds they were there. Marks in a crowd are moved by up to 4 m so that all of them can be read, and if that isn't enough they become one mark with the number of players.

A report says what a team did in these games, never what it will do.

### Player plan

**Player plan** in a scouting report turns it into one page for the players, with the parts "When we defend" and "When we attack". Each line has a label, a short sentence with its count, and a link to its rounds. Plans are told by where the players stood, so nobody has to learn our names for them.

- **Our plan:** each part has a field for the coach's own words. The text is saved on this PC for that team, map and side, so it stays when you choose other games. The AI never gets it.
- **Write with AI:** asks for a new draft of one part. Every line must cite one fact and repeat its whole count, or the app keeps its own line. A draft is marked until you accept it. After that, the printed page and the copied text still say that they include text written by AI. An answer that was cut off is not used. The page is complete without AI.
- **Print and Copy:** the page prints on one A4 sheet. The text gets smaller if it has to, down to 9 points. If that is still too long, the page asks you to shorten your plan.

In the demo without a server, the field works but can't save. The demo shows saved AI text, but you can't write new text there.

## Similar rounds

One opponent lost only a few rounds with each plan. **Find similar rounds of other teams**, below a plan in a scouting report, looks for rounds in which other teams stood in nearly the same places, and shows how those ended. It starts from the most typical round of the plan. In the replay, **Find similar rounds** does the same for each team in a gun round.

The panel shows the 4 closest lost rounds and the 2 closest won ones, with how far apart the players stood. It also counts how many of the 50 closest were lost, next to how often teams usually lose on that side. Every game of the team itself is left out. Open all six together with the round they are compared to, and the map shows how alike they are.

Run `uv run cloudvision similar-rounds --all` once after `build-map`, and again after importing matches. It takes less than a minute. Rounds imported later are not found before that. A map has similar rounds only if the 15 closest attack rounds agree on the plant site at least 10 points more often than always naming the most common one. The panel shows both numbers. Defense has no test of its own. The made-up matches have it from the start.

The result shows what happened to others, not what an opponent will do. The exact rule is in `docs/haven-rules.md`.

## How a plan was beaten

Every named plan has the button **How was this beaten?**: in the summary of a match, next to the early signs on the Lineups page, in a scouting report, and in the replay under the players. It lists the rounds in which the plan was beaten, this match first, and up to four to watch. They open at 10 seconds.

Below that is what the other team did in those rounds, and apart from it how the rounds ended. Every line has two counts: when the plan was beaten, and when it worked. They need at least 6 beaten rounds from 2 games. If the team has too few, they come from other teams with the same plan on that map, and the panel says so. If those are too few as well, there is no clear answer, only the rounds.

The panel doesn't say why a round was won, and it never promises that something works. We tested that, and past rounds can't tell. The numbers are in `openspec/changes/add-counter-tips/design.md`. The first look on a map with many imported games can take 15 seconds.

When enough rounds are available, the short tip shows what to look for, what the other team did, rounds to watch and a drill to try. An early lineup names the agent, ability and place. Its examples open a second before each throw, even before the barriers drop. Drill examples open at 10 seconds. When an action was just as common in rounds where the plan worked, the tip says so. If nothing it counted is worth a try, it says that too.

With AI set up, **Write with AI** makes a request to the chosen model to vary the opening words of each line. The evidence stays fixed. The app checks every line and fills gaps with the original wording. **Write again** requests a new version. Opening a saved tip makes no AI request.

Is there anything that helps against a plan for every team? `uv run cloudvision find-rules` tests 21 things and takes about a minute. A rule appears in the panel only if it held in older and in newer matches, also between teams with similar money. With our matches nothing did, and the panel says so. Run it again after adding many matches.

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

## Files for the public site

Only maps go from a PC to the site. `uv run cloudvision collect-maps` puts the real maps in `site-maps` in the output folder, laid out like the site, so its content goes on top of what `save-demo` made. The command uploads and commits nothing. A map from fewer than 10 matches stays out, such as Summit. Place names stay out too, because they come from a public list of Riot's names. Without them, the map shows only its sites.

Win chances, site meter values and everything else made from one real match stay on the PC, and so do trained models. A match without them still opens, and its page says what is missing.

Run `uv run cloudvision check-site FOLDER` on the finished folder before every deploy. It needs no match data, names each file that must not go online, and then ends with an error. It doesn't know the names of real teams. `uv run cloudvision find-real-names FOLDER` searches for those, and for real players and match IDs. It needs the small tables in `meta` of the GRID data repo.

The current maps are in the [site-maps-1 release](https://github.com/torpadeka/cloud-vision/releases/tag/site-maps-1), for builds that have no match data. To take the real maps off the site, delete that release and publish the site without them. In [demo.yml](.github/workflows/demo.yml), also take out the step that downloads them and `--map haven`, and in [submission.py](src/cloudvision/submission.py) the same `"--map", "haven"`. The demo's matches are then played on our own map.

`save-demo --map haven` takes Haven from `site-maps` in the output folder. Run `collect-maps` first, or unpack `site-maps.zip` from the release there. These made-up matches are kept in `demo-on-haven`, apart from real matches on Haven. The app on your own PC still shows the made-up matches on our own map.

## Publishing the demo

The first screen of the demo, "Start here", leads to a round, a throw in 3D, a match summary and a tip. `save-demo` picks them by rule from the made-up matches, and ends with an error if one is missing. The app on your own PC doesn't show this screen. The demo's AI text is written ahead and lies in [prepared.json](src/cloudvision/ai/prepared.json), next to the counted sentences. When the made-up matches change, lines with old counts drop out, and `save-demo` says how many are left. Put the address of our video in [video.ts](web/src/start/video.ts) once it is on YouTube.

GitHub Actions makes the demo with the made-up matches on every pull request and on `main` ([demo.yml](.github/workflows/demo.yml)). It runs both searches from above on the finished files. Only `main` is published, and only when nothing was found.

Nothing goes online until the owner of the repo has set this up once:

1. Make an empty project on Vercel. Don't connect it to the GitHub repo, or Vercel also builds the site itself, without our searches.
2. In the GitHub repo, under Settings, Secrets and variables, Actions, add the variables `VERCEL_ORG_ID` and `VERCEL_PROJECT_ID`, and the secret `VERCEL_TOKEN`.
3. Start the Demo workflow on `main` by hand, or wait for the next merge.

To stop publishing, delete the variable `VERCEL_PROJECT_ID`. That doesn't take the site down. To do that, delete the deployment on Vercel.

## Never commit match data

The match data is licensed and stays outside this folder. Every commit runs `uv run cloudvision check-repo`, which stops data files and API keys.

Before we submit, `uv run cloudvision check-submission` looks at every file in every commit, also on other branches and in pull requests, and at files that were deleted later. It names the commit and the file. It also checks the license, this README and the shared PyCharm files, and runs all tests and the demo with its searches. The demo needs the real maps, so run `collect-maps` once before. That takes about 5 minutes, so `--quick` leaves out the tests and the demo. Only when all of it is fine does it list what a person has to look at.

## Credits

- **Match data:** provided by GRID, through the data repo that Cloud9 made for the hackathon. None of it is in this repo.
- **Minimaps, ability icons and place names:** they belong to Riot Games. The app loads them from [valorant-api.com](https://valorant-api.com/), a community project, onto your own computer. They are not part of this repo.
- **Made with:** PyCharm and JetBrains Air, and Claude Code. [docs/build-log.md](docs/build-log.md) says what was done where, and what a person decided.
- **Built on:** Python, FastAPI, NumPy, SciPy, scikit-learn and Shapely, and React, three.js, Zustand and Vite.
- **Font:** Mona Sans, by GitHub.

Cloud9, JetBrains, GRID and Riot Games did not make this project and don't endorse it. Their names are only used to say what we worked with.

CloudVision isn't endorsed by Riot Games and doesn't reflect the views or opinions of Riot Games or anyone officially involved in producing or managing Riot Games properties. Riot Games, and all associated properties are trademarks or registered trademarks of Riot Games, Inc.

CloudVision was created under Riot Games' "Legal Jibber Jabber" policy using assets owned by Riot Games. Riot Games does not endorse or sponsor this project.

## License

The code is under the [MIT License](LICENSE). The license doesn't cover match data, map shapes built from it, the names and artwork of Riot Games, or the Mona Sans font, which has [its own license](web/public/licenses/mona-sans.txt).
