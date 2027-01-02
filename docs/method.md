# How CloudVision works, and how well

This page explains each part of CloudVision, how we tested it, and where it is weak. The reasons behind each choice, and the alternatives, are in the `design.md` files in [openspec/changes](../openspec/changes).

## The problem

Before a match, a coach wants to know three things about an opponent: what they usually do, how to notice it early, and when it failed. The answers are in hours of recordings. Match data can find the right rounds in seconds, but it is easy to claim more than it shows.

So we follow four rules:

1. **Every count opens its rounds.** A coach can always watch what a number is made of.
2. **Every share has its count.** The app says "10 of 13 times", not "77%".
3. **What the data doesn't record is called unknown.** We don't fill gaps with guesses.
4. **A model has to beat a simple count on matches it never saw.** If it doesn't, that part is off on that map, and the page says why.

## The data

GRID's files cover 857 VALORANT series from January 2025 to September 2026, with 2,081 maps played. We use the 1,983 that are valid, finished and have a file about abilities. They have 40,591 complete rounds.

**What is in it:** kills, damage, plants, defuses, what each player holds and how much money they have left, where players were, and for each use of an ability the exact spot and aim of the player.

**What is not in it:**

- where utility landed, how it flew and who was flashed
- the height of walls
- the names of bomb sites
- a position for every moment. For a living player it changes about every 1.7 seconds. One gap in ten is longer than 7 seconds

Maps have been rebuilt, too. Abyss changed in November 2025, so it has two versions that are never counted together. That is why we have 14 map files for 13 maps. One of them, Summit, has only 3 matches and fails almost every test below.

## Import

Python reads each match file as a stream and writes one small file per map played. All times count from the moment the barriers drop.

Two things in the data would have given wrong results without a warning. In 22 maps, rounds were rolled back and played again, so we undo exactly the events that GRID takes back. In 27 maps, a round was started and cancelled, which would have moved the second pistol round.

**Test:** an earlier prototype had counted six Haven games of one team, FlyQuest Red. The new code gives the same totals for all 143 rounds: wins, round types, plans, plant sites and lineups. They are listed in [haven-rules.md](haven-rules.md).

Tests and the public demo use made-up matches. A small simulator writes them in GRID's own format, so they go through the same import. Results on made-up matches say nothing about real VALORANT.

## Maps

We don't use game files or 3D models made by others. Each map is built from where players stood when they used an ability, because there the data has the exact height.

- The floor is a grid of 50 cm squares. Its height is the one measured most often.
- The outline comes from all positions of living players.
- Squares that nobody measured take the height of the nearest one, and 3D shows them paler.
- Walls are 2.8 m high. That is only for looks.
- Sites are groups of plants close to each other.

**Test:** we built each map from four fifths of its matches, and compared the heights with the positions in the rest. The areas were learned from older matches and tested on newer ones.

- *On known floor:* positions on a measured square, or right next to one. 3D needs 90%.
- *Within 30 cm:* of those, how many had the right height.
- *Areas right:* how often the area in which attackers stood early matched the site they planted on. Plans need 10 points more than always naming the most common site.

| Map | Matches | On known floor | Within 30 cm | Areas right | Most common site | 3D | Plans |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Haven | 396 | 100.0% | 99.4% | 67% | 41% | on | on |
| Lotus | 330 | 100.0% | 99.3% | 59% | 41% | on | on |
| Split | 221 | 100.0% | 99.4% | 72% | 54% | on | on |
| Ascent | 184 | 99.9% | 98.7% | 76% | 52% | on | on |
| Pearl | 174 | 99.9% | 99.4% | 81% | 52% | on | on |
| Sunset | 138 | 99.9% | 99.4% | 72% | 55% | on | on |
| Bind | 127 | 99.8% | 99.3% | 69% | 59% | on | **off** |
| Icebox | 115 | 99.5% | 97.7% | 77% | 58% | on | on |
| Fracture | 92 | 99.8% | 98.7% | 76% | 54% | on | on |
| Corrode | 78 | 99.5% | 99.3% | 75% | 53% | on | on |
| Breeze | 73 | 99.3% | 99.3% | 77% | 61% | on | on |
| Abyss, older version | 34 | 99.3% | 99.1% | 80% | 56% | on | on |
| Abyss | 18 | 95.0% | 99.2% | 87% | 54% | on | on |
| Summit | 3 | 49.2% | 99.5% | too few rounds | | **off** | **off** |

**Weak spots**

- The app can't say if a throw clears a wall, because nobody measured the walls.
- Maps with few matches have more guessed floor. Both versions of Abyss rest on few tests: 4 and 7 matches, and 38 and 95 rounds.
- Nobody who plays these maps has looked over all of them yet.

## Plans

A plan is where a team's five players are 10 seconds after the barriers drop, such as "Group up toward A" or "2-1-2". On Haven the areas are drawn by hand. On other maps they are learned from where attackers stood and which site they planted on.

Every one of the 75,906 team rounds on maps with plans got exactly one.

**Weak spots:** a name hides details, and a fake looks like the real thing. In one match, most plans come up only once or twice, so the app shows the count and never calls one a habit.

## Lineups and early signs

Throws belong together if the same player used the same ability from within 1 m, with an aim within 4 degrees. A lineup needs at least 3 rounds in 2 games. A few abilities have wider limits.

An **early sign** is a lineup that the same plan followed at least 4 times and at least 60% of the time, in gun rounds.

**Test:** for the six games of FlyQuest Red, the app finds the same 81 lineups as the prototype.

**Weak spots:** some throws come after the moment that decides the plan, so they couldn't warn anyone. The page says in how many rounds. And if a team plays one plan most of the time, almost any lineup becomes a sign for it, so the plan's own count stands next to it.

## Landings

**No landing is recorded.** Every throw has a label that says what is known, such as "Estimated area", "Near the player" or "Not known yet".

- **Estimated area:** if a throw hurt someone, it landed near them. We match damage with the throw that fits in time and aim, and show an area 10 m wide, never a point. We checked the time limits on real throws that were the player's only one in that round. Of 13 abilities, 12 have a limit that fits at least 99% of them. For Nanoswarm it is 98.2%.
- **Estimated line:** Viper's wall follows the aim.
- **Confirmed:** somebody copied the lineup in a custom game and marked where it landed.

**Weak spots**

- Most smokes, flashes and recon stay unknown.
- A wrong match between damage and throw is possible if a player threw the same ability twice.
- We planned to estimate landings from similar throws. That isn't built.
- The app can save confirmed landings, but we haven't confirmed a real one yet.

## Chance to win a round

The model knows who is alive, the spike, the time and what both teams bought. It finds the rounds to watch and how much each kill, plant or defuse changed.

**Test:** the matches are split by series into four groups. Each group is scored by a model that learned only from the other three.

| Error, lower is better | The model | Counting players and the plant |
| --- | --- | --- |
| At 358,298 moments | 0.131 | 0.142 |
| Only while the round was open, 322,239 moments | 0.146 | 0.157 |

(The error is the Brier score.) The chance also means what it says. While a round is open, each step of 10 points is within 1.7 points of how often teams really won. On single maps with at least 50 matches it is within 4.1, on the older Abyss 6.6 and on the newer one 7.2. Summit failed, so its rounds to watch are off.

**Weak spots:** a kill gives all the credit to the killer. A smoke that saved the round gets none. The data doesn't say when a defuse starts, so a late one looks like a big surprise.

## Site meter

On attack rounds, the replay shows which site the positions point to, *if* they plant. It uses only what was recorded before that moment.

**Test:** each series is scored by models that never saw it, 20 seconds into the round. The bar to beat is a simple model that only counts the attackers near each site. The meter is on only if the whole 95% range of its gain is above zero.

| Map | Rounds | Meter | Counting players | Gain in points, 95% range | Meter is |
| --- | --- | --- | --- | --- | --- |
| Haven | 5,208 | 65.3% | 62.2% | +2.2 to +4.2 | on |
| Lotus | 4,694 | 63.2% | 61.5% | +0.5 to +2.8 | on |
| Split | 2,791 | 73.2% | 72.1% | -0.6 to +2.7 | off |
| Pearl | 2,403 | 73.9% | 72.2% | +0.3 to +3.3 | on |
| Ascent | 2,200 | 71.2% | 69.7% | -0.3 to +3.3 | off |
| Sunset | 1,807 | 72.2% | 72.2% | -2.0 to +1.9 | off |
| Bind | 1,560 | 71.2% | 72.2% | -2.9 to +0.8 | off |
| Icebox | 1,498 | 78.8% | 74.5% | +2.6 to +5.9 | on |
| Fracture | 1,165 | 78.5% | 76.8% | -0.4 to +3.8 | off |
| Corrode | 1,099 | 71.0% | 67.8% | +0.6 to +5.6 | on |
| Breeze | 890 | 73.6% | 71.6% | -0.5 to +4.6 | off |
| Abyss, older version | 495 | 69.9% | 66.5% | -0.4 to +7.5 | off |
| Abyss | 228 | 73.2% | 64.5% | +2.3 to +14.9 | on |
| Summit | 47 | 78.7% | 72.3% | 0.0 to +13.3 | off |

The meter names a site only when it is at least 70% sure. On Haven that was so in 2,130 of 5,208 rounds, and it was right in 83.8% of them.

**Weak spots:** the gain is small. On Haven it found only 233 of 737 plants on B. On Lotus, Pearl and Corrode, the low end of the range is less than a point above zero, so new matches could turn the meter off there.

## Similar rounds

This looks for rounds in which other teams stood in nearly the same places. It pairs the five players of both rounds so that the distances are as short as possible.

**Test:** if two rounds are really alike, they should often end at the same site. We let the 15 most similar attack rounds vote for one, and left out every game of the team itself. A map needs 10 points more than always naming the most common site.

| Map | Rounds | The 15 agree | Most common site |
| --- | --- | --- | --- |
| Haven | 4,926 | 59.5% | 43.1% |
| Lotus | 4,149 | 56.1% | 40.3% |
| Split | 2,551 | 70.0% | 52.6% |
| Pearl | 2,101 | 68.4% | 52.1% |
| Ascent | 1,978 | 67.4% | 52.3% |
| Sunset | 1,653 | 68.3% | 54.2% |
| Bind | 1,397 | 68.9% | 58.4% |
| Icebox | 1,333 | 71.3% | 54.3% |
| Fracture | 1,068 | 74.8% | 52.9% |
| Corrode | 992 | 66.0% | 51.9% |
| Breeze | 860 | 73.1% | 55.6% |
| Abyss, older version | 471 | 73.9% | 59.7% |
| Abyss | 205 | 62.9% | 52.7% |
| Summit | 25 | off, too few rounds | |

**Weak spots:** Abyss passes by a single round, and Bind is close too. Defense rounds have no test of their own.

## Tips

"How was this beaten?" lists the rounds in which a plan failed and what the other team did in them. Each line shows two counts: how often it happened when the plan was beaten, and how often when it worked.

**Tips are ideas to test in practice, not proven counters.** We hoped for more and tested it on 1,853 matches, on the 11 maps with plans:

- **For a single team, chance explains most differences.** In 969 pairs of a team and a plan, we found 1,061 things that were clearly more common when the plan was beaten. With wins and losses shuffled at random, the same search still found 774.
- **They don't last.** Of 128 such findings in older matches, 74 pointed the same way in newer ones. A coin flip would give 64.
- **Nothing held for all teams.** We tested 21 things in 22,722 gun rounds. None of them passed. Attackers who used utility before the barriers dropped came closest, but with 21 things, one gets that far by chance in about one of three runs. An Operator on defense also looked good, until we compared only teams with similar money. It mostly shows who is richer.
- **The test can find real things.** The team with the first kill won 41 points more often, and that passes every step. Differences under about 4 to 6 points would be missed.

So a tip never says why a round was won. An idea is only shown if it was at least as common when the plan was beaten as when it worked.

A team's past games also hardly help to name its next site: 31.5% right, against 29.6% for the average of all teams. That difference could be luck. This is why reports describe what a team did and don't predict.

## AI text

AI is optional and never counts anything. Code makes the facts, each with its numbers, names and rounds. The model gets only those facts and may put them into words. Code then removes every line that has a number or name its facts don't hold, or that promises something. Without AI, the app shows its own sentences.

**Weak spots:** these checks can't catch every sentence that twists a right number. That's why each line opens its rounds. We compared six models on made-up facts only, not yet on real matches.

## An example with its evidence

FlyQuest Red on Haven, six games, 143 rounds:

- On defense, their Viper used the same smoke from C Link in **47 of 76 rounds**. It is in all five earlier games and **not once in the latest**. One game can't show if that is a new plan or a one-off, but it is a good first question for a coach.
- On attack, Viper's smoke from C Lobby came before "Group up toward C" in **10 of 13 gun rounds**. In 4 of the 13 it came too late to warn anyone. Without those it is **9 of 9**.
- They lost 27 defense rounds. In **14** of them the spike was planted on A, in 2 on B and in 10 on C.

In the app, you can open the rounds behind these counts.

## Check it yourself

`uv run pytest` and `npm --prefix web test` need no match data. With GRID's data, these commands repeat the results above:

| Result | Command |
| --- | --- |
| Maps and areas | `uv run cloudvision build-map --all` |
| Chance to win | `uv run cloudvision win-chance` |
| Site meter | `uv run cloudvision site-meter --all` |
| Similar rounds | `uv run cloudvision similar-rounds --all` |
| What beats a plan | `uv run cloudvision find-rules` |
| The totals of the example | `uv run pytest tests/test_real_matches.py` |

The site meter and similar rounds were measured again on 3 January 2027, and every row came out the same. The other results are from 31 December 2026 to 2 January 2027.
