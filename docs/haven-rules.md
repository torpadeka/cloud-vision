# Haven rules and expected totals

The specs in `openspec/changes/` refer to section 14.5 (rules) and section 14.6 (expected results) of the prototype document. That document is not in this repo. This page replaces both sections. The rules for player colors, the round timer, and the 3D view are left out, because other specs cover them.

A note marked "from the script" is not in the document. It comes from the prototype's own code.

- The **report set** is FlyQuest Red's six Haven games.
- The **learning set** is all 396 valid, finished Haven games that have an ability file. It includes the report set.

## Rules (section 14.5)

### Round types

The first match counts.

1. `pistol` is round 1 or 13.
2. `gun` is a team loadout value of 10,000 or more.
3. `low` is every other round.

"Both full buy" means that both teams have a loadout value of 20,000 or more. This rule is from the script.

### Areas

The function `haven` in `src/cloudvision/maps/areas.py` holds the area rules. It returns A, B, C, Mid, or other.

A place name is the nearest named place by walking distance. Straight-line distance goes through walls and gives wrong names.

### Position at a given time

If the samples before and after are at most 6 seconds apart, draw a straight line between them. Otherwise use the last known position. For a dead player, use the time of death. The function `where` in `src/cloudvision/timeline.py` does this.

Site prediction and similar rounds are different. They use only the last recorded position.

### Plans

Count all five players by area, 10 seconds after the barriers drop.

| Side | Plan | Rule |
|---|---|---|
| Attack | Group up toward A | A has 4 or 5 |
| Attack | Group up toward C | C has 4 or 5 |
| Attack | Lean A | A has 3 |
| Attack | Lean C | C has 3 |
| Attack | Spread out | Everything else |
| Defense | Balanced | A 2, B 1, C 2 |
| Defense | One floating | A 2, C 2, and 1 in Mid or other |
| Defense | Heavy A | A 3, C 2 |
| Defense | Heavy C | A 2, C 3 |
| Defense | Other shapes | Everything else |

Haven has no plan for B. Four attackers in B are "Spread out".

### Lineups

- Casts belong together when they share side, player, agent, and ability, and are within 100 cm in 3D and 4 degrees of aim.
- For `high-gear`, `fast-lane`, `relay-bolt`, `paranoia`, and `shrouded-step`, the limits are 150 cm and 8 degrees.
- A lineup needs at least 3 rounds and 2 games. Ultimates are left out.
- Take the cast whose matches cover the most rounds, save its group, remove the group, and repeat. In a tie, the earlier cast in match order wins. The tie rule is from the script.

### What they mix up

Divide the rounds where the ability came from any repeated lineup by all rounds where it was used. Skip abilities used in fewer than 15 rounds.

| Result | Label |
|---|---|
| 65% or more, with 4 lineups or fewer | Prepare for these spots |
| 35% or more | Know the common spots |
| Below 35% | They mix it up |

### Landing label of a lineup

| Ability | Label |
|---|---|
| `toxic-screen` | `estimated_line` |
| `turret`, `alarmbot` | `near_player` |
| `nanoswarm`, `snake-bite`, `shock-bolt` | `estimated_area` if the landing estimate passes its check, otherwise `unknown` |
| `poison-cloud`, `recon-bolt` | `unknown` |
| `dark-cover` | `not_possible` |
| Everything else | `not_tracked` |
| Any lineup copied in a custom game | `confirmed` |

### Landing examples

1. Pair each damage event with a throw by the same player, in the same round, with the same ability. The time limit is 12 seconds for `snake-bite`, 8 for `shock-bolt`, and 90 for `nanoswarm`.
2. If several throws fit, take the latest one. For `nanoswarm`, take the one aimed closest to the victim.
3. The landing is the median victim position in the first 0.8 seconds of damage.
4. Drop the example if the victim is more than 25 degrees away from the aim. The limit is 12 degrees when several throws fit.

### Landing estimate

- Similar throws are within 2.5 m in 3D and 7 degrees of aim. The estimate is the median of their landings.
- The model is `HistGradientBoostingRegressor` with absolute error. One model gives the distance along the aim, and one gives the distance to the side.
- The model's inputs are position, aim, aim height, and the distance along the aim to the first and second wall.
- The model's settings are `max_iter=150`, `learning_rate=0.06`, `max_leaf_nodes=12`, `min_samples_leaf=8`, and `l2_regularization=1`. They are from the script.
- For a lineup, start from the average position and aim of its throws. This is from the script.
- Show the estimate only if all of these are true:
  - It has at least 4 similar throws from at least 4 games.
  - Their typical distance from the median is 4.35 m or less.
  - The model is within 4 m of the median.
- Draw a circle with a radius of 5 m.

### Early signs

A lineup is an early sign of a plan when all of these are true:

- Only gun rounds are counted.
- Its typical time is 8 seconds or earlier.
- The same plan followed at least 4 times and at least 60% of the time.

A plan shows at most 3 signs.

### Similar rounds

1. Take gun rounds where all five players were seen. Use the last known position at 10 seconds. If a player already died, use the place of death.
2. Leave out every game with the scouted team.
3. Keep the 1,500 rounds whose team center is closest. The center is the average position of the five players.
4. Pair the players with `linear_sum_assignment`, so that the total distance is as small as possible. A distance above 40 m counts as 40 m. The result is the average of the five distances.
5. Show the 4 closest lost rounds and the 2 closest won rounds. Give the totals for the closest 50.

For a plan, start from its most typical round. That is the round with the smallest total distance to the plan's other rounds.

### Site prediction

Use attack rounds with a plant. The answer is A, B, or C. Make one example every 5 seconds from 0 to 60, and stop 3 seconds before the plant. Use only samples from before that moment.

The inputs are:

- The time
- Both teams' money. The script uses each team's loadout value, not its credits.
- Pistol round or not
- Players alive on both teams
- Living attackers per area. The script counts them per named place, not per A, B, C, Mid, or other.
- Each living attacker's walking distance to each site. The script sorts the distances per site, and adds the average per site.
- Utility used so far near each site. "Near" means the closest site on foot. The script counts the attackers' casts from 3 seconds before the barriers drop, in the four groups below.

| Group | Abilities |
|---|---|
| Smoke | `dark-cover`, `poison-cloud`, `sky-smoke`, `nebula`, `nova-pulse`, `cloudburst`, `ruse`, `cyber-cage`, `high-tide`, `cove`, `stars` |
| Info | `recon-bolt`, `haunt`, `owl-drone`, `prowler`, `trailblazer`, `wingman`, `seize`, `spycam` |
| Hit | `paranoia`, `blindside`, `flashpoint`, `fault-line`, `aftershock`, `relay-bolt`, `flash/drive`, `curveball`, `leer`, `guiding-light`, `blast-pack`, `paint-shells`, `tailwind`, `updraft`, `fast-lane`, `high-gear`, `gravity-well`, `hot-hands`, `incendiary`, `snake-bite`, `frag/ment`, `shock-bolt`, `nanoswarm`, `boom-bot` |
| Move | `shrouded-step`, `gatecrash`, `rendezvous`, `fakeout` |

The model is `HistGradientBoostingClassifier` with `max_iter=220`, `learning_rate=0.05`, `max_leaf_nodes=16`, `min_samples_leaf=60`, and `l2_regularization=3`. For the report, train it without the six report games. Show a site only at 70% or more. Otherwise show "Can't tell yet".

If site prediction does not beat counting players, leave it out.

## Where our specs differ

- **Landing estimates.** `add-lineups` says that an estimate must not use throws from the same series. The prototype's script learned from all 396 games, with the report set included. The count of 4 estimated areas can change, and `unknown` changes with it.
- **Walls.** The prototype measured walls and walking distance on Riot's minimap. This repo uses its own outline, so the landing and site prediction results can move.

- **Similar rounds.** The prototype's test left out only the match of the round it asked about. Ours leaves out every game of that team, as the search does. On Haven this makes no real difference, 59.5% instead of 59.7%.

## Expected totals (section 14.6)

The app must give exactly these totals for the report set. "Checked" means that this repo's importer gave the same totals on 31 December 2026. The other totals are copied from the prototype document or the specs.

### Rounds (checked)

| Side | Rounds | Won | Gun | Low | Pistol |
|---|---|---|---|---|---|
| Defense | 76 | 49 | 63 | 7 | 6 |
| Attack | 67 | 31 | 57 | 4 | 6 |

### Plans in gun rounds (checked)

| Side | Plan | Rounds | Won |
|---|---|---|---|
| Attack | Group up toward A | 19 | 11 |
| Attack | Spread out | 17 | 9 |
| Attack | Group up toward C | 10 | 4 |
| Attack | Lean C | 6 | 2 |
| Attack | Lean A | 5 | 2 |
| Defense | Balanced | 17 | 10 |
| Defense | One floating | 14 | 12 |
| Defense | Other shapes | 14 | 10 |
| Defense | Heavy C | 10 | 5 |
| Defense | Heavy A | 8 | 6 |

The 10 rounds of "Group up toward C" have 5 plants on C, 1 on A, and 4 without a plant.

### Lost rounds by plant site (checked)

| Side | A | B | C | No plant |
|---|---|---|---|---|
| Defense | 14 | 2 | 10 | 1 |
| Attack | 4 | 1 | 10 | 21 |

Both teams had a full buy in 9 of the 14 lost defense rounds on A, and in 5 of the 10 on C.

### Lineups (checked, except for the landing labels)

- There are 81 lineups, 38 on defense and 43 on attack.
- Viper's `toxic-screen` from B site appears in 57 of 76 defense rounds.
- Viper's `poison-cloud` from C Link appears in 47 of 76 defense rounds. It is in all five earlier games and not in the latest one.
- The labels are 6 `estimated_line`, 15 `near_player`, 4 `estimated_area`, 25 `unknown`, 10 `not_possible`, and 21 `not_tracked`.

### Early signs (checked)

- Viper's `poison-cloud` from C Lobby came before "Group up toward C" 10 of 13 times.
- Omen's `shrouded-step` from A Lobby came before "Group up toward A" 8 of 9 times.
- In 4 of Viper's 13 rounds the smoke came after 10 seconds, so after the plan was read. The rule only looks at the usual time. Without those rounds it is 9 of 9.

### Model tests on Haven (not checked)

These results can move a little. They should stay close to the numbers below.

The typical landing miss, on games the model never saw:

| Ability | Model | Same distance every time |
|---|---|---|
| Shock bolt | 3.6 m | 8.2 m |
| Nanoswarm | 3.8 m | 9.0 m |
| Snake bite | 4.3 m | 7.4 m |

The 15 closest attack rounds agree on the plant site 60% of the time. Always guessing the most common site gets 43%. (Checked. We get 59.5% and 43.1% on all 4,926 attack rounds with a plant. The prototype took 900 of them by chance.)

Site prediction, on 5,731 attack rounds with a plant (checked, our results are in the design of `add-site-prediction`):

| Time | Model | Counting players | Always the same site |
|---|---|---|---|
| 10 s | 61% | 58% | 42% |
| 20 s | 65% | 61% | 44% |
| 40 s | 65% | 62% | 46% |

At 20 seconds the model is sure in 42% of rounds, and then right 83% of the time. It finds 31% of the B plants at that time.
