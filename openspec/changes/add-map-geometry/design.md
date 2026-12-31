## Context

I tested this method on the real files before writing the plan.

**Shape, measured on games the map was not built from (12 maps):**
- 97% to 100% of ability positions are on floor the map had measured, and 93.3% to 96.6% of these are within 30 cm in height.
- Haven's outline overlaps the real minimap by 95%. Walls are typically 25 cm off, and 90% are within 50 cm.
- Haven reaches 92% coverage with 20 games and 97% with 40.
- Where nobody cast an ability, the height comes from the nearest measured square. That is 3% of player positions on Haven, but 29% on Abyss and 27% on Icebox.
- All 12 maps build in about 8 seconds once positions are extracted.

**Areas, learned on older games and tested on newer ones:**
- Learned areas pointed to the site that was later planted 63% of the time on Haven, 59% on Lotus and 74% on Ascent.
- Haven's hand-drawn areas score 66%. Always guessing the most common site gives 41%, 41% and 53%.
- Using only "nearest site on foot" for attackers failed: 37% on Haven.

## Results on the real matches

Measured on 31 December 2026 with all 1,983 usable maps. `uv run cloudvision build-map --all` stores these numbers in the map files, except the minimap column. `tests/test_real_maps.py` checks the limits.

**Shape.** Each map was built from 80% of its matches and tested on the other 20%.

| Map | Matches | Positions tested | Not on measured floor | More than 30 cm off | On measured floor | Within 30 cm | On the exact square | Overlap with the minimap | 3D |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Abyss | 52 | 13,575 | 98 | 227 | 99.3% | 98.3% | 86.5% | 90% | pass |
| Ascent | 184 | 40,638 | 38 | 525 | 99.9% | 98.7% | 97.2% | 96% | pass |
| Bind | 127 | 25,396 | 63 | 189 | 99.8% | 99.3% | 94.5% | 86% | pass |
| Breeze | 73 | 14,189 | 94 | 95 | 99.3% | 99.3% | 85.3% | 95% | pass |
| Corrode | 78 | 18,434 | 99 | 131 | 99.5% | 99.3% | 90.3% | 90% | pass |
| Fracture | 92 | 17,802 | 32 | 229 | 99.8% | 98.7% | 93.8% | 94% | pass |
| Haven | 396 | 93,516 | 19 | 562 | over 99.9% | 99.4% | 99.4% | 95.6% | pass |
| Icebox | 115 | 23,695 | 115 | 551 | 99.5% | 97.7% | 92.4% | 94% | pass |
| Lotus | 330 | 76,610 | 20 | 518 | over 99.9% | 99.3% | 99.3% | 94% | pass |
| Pearl | 174 | 41,489 | 22 | 251 | 99.9% | 99.4% | 98.1% | 96% | pass |
| Split | 221 | 47,552 | 22 | 295 | over 99.9% | 99.4% | 98.6% | 96% | pass |
| Sunset | 138 | 32,422 | 45 | 194 | 99.9% | 99.4% | 97.3% | 97% | pass |
| Summit | 3 | 1,153 | 586 | 3 | 49.2% | 99.5% | 15.4% | 85% | fail, too few matches |

- **"On measured floor" includes the squares right next to a measured one.** A position on a square nobody stood on before still counts if a neighbor was measured. Without that help, Abyss (86.5%) and Breeze (85.3%) would miss the 90% limit. The limit stays on the first number, and the map file holds both.
- About 10% of the positions are left out, because the player was jumping or falling.
- Two other random splits changed no result. The biggest change was 0.4 points for "within 30 cm", on Icebox.
- Heights that changed between older and newer matches cover at most 1.5 square meters per map, so no map needs to be split by version.
- Overlap is the shared area divided by the area of both together. Only Haven has a limit, 95%. Bind's minimap also shows the teleporter routes, which are not floor.

**Areas.** Learned on the oldest 70% of matches, tested on the newest 30%. Plans need 10 points more than the most common site.

| Map | Rounds | Right site | Most common site | Plans and tips |
| --- | --- | --- | --- | --- |
| Abyss | 100 | 78.0% | 50.6% | pass |
| Ascent | 319 | 76.2% | 52.4% | pass |
| Bind | 247 | 68.8% | 59.0% | fail, 9.8 points |
| Breeze | 154 | 77.3% | 61.4% | pass |
| Corrode | 142 | 75.4% | 53.2% | pass |
| Fracture | 242 | 75.6% | 53.6% | pass |
| Haven | 832 | 67.1% | 41.2% | pass |
| Icebox | 308 | 77.3% | 57.9% | pass |
| Lotus | 797 | 59.2% | 41.2% | pass |
| Pearl | 359 | 81.1% | 52.5% | pass |
| Split | 515 | 72.2% | 53.5% | pass |
| Sunset | 265 | 71.7% | 55.1% | pass |
| Summit | 2 | not enough rounds | 53.8% | fail |

- Bind misses the limit by 0.2 points. That is less than one round, but the limit was set before the test, so plans stay off there.
- On Haven, learned areas score 63.5% against 67.1% for the hand-drawn ones. That is 3.6 points apart, and 5 are allowed.
- Haven and Lotus have 3 sites, the others 2. The lost rounds of the six FlyQuest Red games match exactly.

**Found on the way.** 643 of the 882 plants on Haven's B site were named after C Window or Mid Courtyard. The public list puts "B Site" on top of the high block in the middle of the site, and the climb made a window 21 m away look closer. Names now count the easier way, up or down. After that, every plant on Haven is named after its own site, and `tests/test_real_maps.py` checks all 12 maps.

**For the player who looks over the pictures** (`uv run cloudvision map-pictures`):
- Abyss has no outer walls, so its edge is ragged. The thin branches above A Lobby are most likely players who fell off.
- Corrode differs from the current minimap west of A and B. Players stood there, so the minimap may show another version of the map.
- The striped parts of Icebox and Abyss are guessed.

## Goals / Non-Goals

**Goals:**
- One script for every map, with no hand modelling.
- A coach recognizes the map at a glance and can trust where the floor is.
- Honest marks where the shape is a guess.

**Non-Goals:**
- A copy of the real map's look.
- Answering "does this throw clear that wall?". Wall heights are not in the data.

## Decisions

**Build a height map from positions.** Alternatives: hand-built blocks as in the prototype (one site took a lot of work), and game files or community 3D models (no permission).

1. Keep caster frames that stand on the ground: `|vz| < 5`, in cm/s. The game records no vertical speed for a walking player, not even on a ramp.
2. Use 50 cm squares. Split the heights in a square into levels where there is a gap above 60 cm.
3. The floor is the level with the most samples, at least 2. Crouching is 20 cm lower and counts as the same floor.
4. Extra levels need at least 4 samples from at least 3 games, standing still in height (`|vz| < 1`).
5. Connected levels of 40 squares or more are floors. Groups of 2 to 39 squares more than 45 cm above the floor are boxes.
6. The outline comes from caster positions plus every living player's 2D positions, on 25 cm squares: close small gaps, grow by 50 cm for body width, drop islands under 50 square meters.
7. Fill unmeasured squares from the nearest measured one, and mark them as guessed.
8. Steps up to 45 cm become ramps with shared corners. Bigger steps become vertical ledges.
9. Walls stand on the outline, 2.8 m high. That height is only for looks.

**Measured floor decides if a map is 3D, not the number of games.** Five Haven games cover only 57% of unseen positions, 20 games cover 92%. The made-up map can still pass with six games, because its generator covers the whole floor.

**Straighten the outline afterwards.** Diagonal walls look like stairs today. Simplify the outline into straight segments that stay within 50 cm of the original edge, and fit boxes to simple rectangles where at least 80% of the shape matches. This is not built yet.

**Level dents in flat floor.** Crouching players are about 20 cm lower, which left small dents in 2 to 6% of the squares. A square takes the middle height of the 2.5 m around it, but only if most of that floor is flat. Heights on unseen matches stayed within 0.02 points. Alternative: smooth everything, which added ledges on Lotus and Pearl and cost up to 0.7 points on Split.

**A clean drawing on top of the measured map.** `simplify.py` turns the measured shape into straight walls, level floors, ramps and big blocks, and `tactical.py` draws them flat and in 3D. Only the picture is simpler: heights, positions and tests keep using the measured shape. The style follows the clear shapes of the game's own maps, but nothing is traced or copied from them.

- Every edge becomes the fewest straight lines that still follow it (`lines.py`). A line and a sharp corner have a price, so noise is not worth one. Borders between two floors use the same rule and continue nearby walls.
- Where two floors lie on top of each other, the upper one is drawn whole and the passage below is only shaded.
- Ramps fade from the lower floor's color to the upper one's.
- We compared the result with Riot's minimaps by eye to choose these rules. No line is traced from them.
- Left out: pillars and notches under 2 m, blocks under 3 square meters or lower than 90 cm, and narrow dead ends where nobody used an ability.
- A narrow piece of floor that joins two rooms is a door, and a gap with floor on two sides is a wall. Both stay at any size. Two earlier versions closed a door on Lotus and opened a wall on Icebox, so a test now compares all routes between named places.
- Measured on all 13 maps: no route is cut, and none changes by more than 3.7 m (Pearl, where a 1.6 m piece of wall is left out). Routes run on 50 cm squares, so both maps are also measured with their walls 10 cm further in and out. The outline overlaps the measured one by at least 97.5% (Summit 94.9%). At most 2.2% of the measured floor is drawn more than 50 cm off.
- Stairs and ramps look the same, because the data can't tell them apart. They are only drawn where at least half of the height was measured.
- The clean drawing does not mark guessed floor. The app's 3D view still has to.

Alternative: simplify the measured shape itself, which would move players and throws away from where they really were.

**Same axes as the prototype:** `x = gameY / 100`, `y = gameZ / 100`, `z = -gameX / 100`, in meters.

**Two floors on one spot.** For a moving player, pick the level closest to their last known height. This matters for about 1.7% of positions on Haven.

**Sites group themselves.** Join plant positions closer than 10 m to each other, and keep groups with at least 3 plants and 8% of all plants. This gives 3, 3 and 2 sites on Haven, Lotus and Ascent, and misses at most 0.5% of plants. GRID doesn't name the site, so the A, B and C labels come from the public place-name list, or from a person once per map.

**Learned areas for attackers.** For each 50 cm square, compare how often players standing there 10 seconds in went on to plant at each site with how common that site is overall. Smooth over about 2 m. The square belongs to a site when that ratio is 1.15 or more, otherwise it is "between".

**Nearest site on foot for defenders**, if it is at least 5 m closer than the next one. Otherwise "between". This gives the same area as Haven's hand-drawn boxes for 71% of defender positions.

**Names count the easier way.** The distance to a place is the shorter of the way there and the way back, because some places in the public list lie on top of a block. Alternative: only the way there, which named Haven's B plants after a window on C.

**Haven keeps the hand-drawn areas**, because section 14.6 counts depend on them. Learned areas are used on every other map, and on Haven only for the comparison test.

**Place names come from the public list at valorant-api.com**, downloaded into the output folder and never committed. Without it the app says "near A" instead of "A Lobby". Alternative: name every place by hand.

**Map file** (example numbers)

```json
{
  "format": 1, "map": "haven", "games": 396, "cell": 50, "origin": [0, 0], "size": [200, 240],
  "floor": [249, 249, null], "guessed": [0, 0, 0],
  "upper": [[41, 88, 512]], "boxes": [ { "corners": [[0, 0]], "top": 380, "base": 249 } ],
  "outline": [[[0, 0], [0, 50]]],
  "sites": [ { "name": "A", "pos": [1000, 2000] } ],
  "areas": "...", "walk": "...",
  "check": { "within30cm": 0.96, "guessedShare": 0.03, "areaHit": 0.63, "areaBase": 0.41, "use3d": true, "usePlans": true }
}
```

## Risks / Trade-offs

- [Maps with few games look rougher] → Add 2D positions from match files, which already cleaned up Abyss and Icebox in a test. Show guessed floor in a paler color.
- [Spots nobody visits are missing] → They are drawn as empty, not as wall. No feature depends on them.
- [A map changed between patches] → Build from games on the current version. Compare older and newer games first, and warn if heights differ by more than 50 cm over a large area.
- [Do map files count as match data under the license?] → Most likely not. The license counts a derived file as Data only if it "still contains or allows reconstruction of" the content, and its README allows aggregate results. A map file holds floor heights and outlines from many games, and nothing about players or matches. One rule also mentions "any derivative", so ask the organizers once before publishing.
- [Learned areas are weaker on maps with few games] → Each map must pass the check before plans and tips turn on.

## Open Questions

- Do the organizers agree that map shapes may be public? The license text points to yes.
- Who on the team knows the maps well enough to look over all 12?
