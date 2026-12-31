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

**Results with this repo's code, 31 December 2026, all 1,983 usable games:**

| Map | Games | On known floor | Same square only | Within 30 cm | Areas right | Usual site | 3D | Plans |
|---|---|---|---|---|---|---|---|---|
| Haven | 396 | 100.0% | 99.4% | 99.4% | 67% | 41% | on | on |
| Lotus | 330 | 100.0% | 99.3% | 99.3% | 59% | 41% | on | on |
| Split | 221 | 100.0% | 98.6% | 99.4% | 72% | 54% | on | on |
| Ascent | 184 | 99.9% | 97.2% | 98.7% | 76% | 52% | on | on |
| Pearl | 174 | 99.9% | 98.1% | 99.4% | 81% | 52% | on | on |
| Sunset | 138 | 99.9% | 97.3% | 99.4% | 72% | 55% | on | on |
| Bind | 127 | 99.8% | 94.5% | 99.3% | 69% | 59% | on | **off** |
| Icebox | 115 | 99.5% | 92.4% | 97.7% | 77% | 58% | on | on |
| Fracture | 92 | 99.8% | 93.8% | 98.7% | 76% | 54% | on | on |
| Corrode | 78 | 99.5% | 90.3% | 99.3% | 75% | 53% | on | on |
| Breeze | 73 | 99.3% | **85.3%** | 99.3% | 77% | 61% | on | on |
| Abyss, from 20 Nov 2025 | 18 | 95.0% | **61.9%** | 99.2% | 87% | 54% | on | on |
| Abyss, up to 2 Nov 2025 | 34 | 99.3% | **82.1%** | 99.1% | 80% | 56% | on | on |
| Summit | 3 | 49.2% | not measured | 99.5% | too few rounds | | **off** | **off** |

- **"On known floor" also counts the squares right next to a position,** up to about 1 m away, if its own square was never measured. The app's 90% limit uses this number. Counting only the exact square, Breeze and both versions of Abyss would miss the limit. The heights found this way are about as good, so we keep it.
- **Bind misses the area test by 0.2 points:** 68.8% against 59.0%, and it needs 10 points more. Its plans and tips stay off.
- **Summit has too few games.** Its 99.5% within 30 cm covers only the half of the floor that is known.
- **Haven:** learned areas score 64%, within 5 points of the hand-drawn 67%. The outline overlaps the real minimap by 95.8%, counted as the area in both divided by the area in either.
- **Sites:** 3, 3 and 2 on Haven, Lotus and Ascent. The lost rounds of the report set match section 14.6.
- **Abyss was rebuilt between 2 and 20 November 2025** (patches 11.07 and 11.09), so it has two files. An area of about 60 square meters was used in most of the 34 older games and never again, another one appears only in the 18 newer games, and the most common plant spot on B moved by about 17 m. The new version rests on few games: only 4 were held back for the height test, and 38 rounds for the area test.
- **The build now reports areas that come or go.** With both versions of Abyss mixed, it finds 64 square meters and names 2 November 2025. It reports nothing on the other maps. It needs 8 games on each side of the change, so it can't judge Summit.
- **Compared with today's minimaps** (area in both divided by the area in either), the current maps, without Summit, reach 86% to 98%. No room is missing. Bind is lowest because its minimap also shows the teleporter lines. Corrode has rooms that today's minimap doesn't show, but players used them in all 78 games, so the map was probably changed after our last match on 5 April 2026.
- **Still open:** someone who plays these maps has to look at the pictures. A known oddity is that Fracture's ropes look like narrow floor. Players do use them, so they stay. The thin spur next to A Lobby on Abyss is gone, because thin arms with less than one position per square meter are now dropped. No other map with 3D on changed.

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

**Same axes as the prototype:** `x = gameY / 100`, `y = gameZ / 100`, `z = -gameX / 100`, in meters.

**Two floors on one spot.** For a moving player, pick the level closest to their last known height. This matters for about 1.7% of positions on Haven.

**Sites group themselves.** Join plant positions closer than 10 m to each other, and keep groups with at least 3 plants and 8% of all plants. This gives 3, 3 and 2 sites on Haven, Lotus and Ascent, and misses at most 0.5% of plants. GRID doesn't name the site, so the A, B and C labels come from the public place-name list, or from a person once per map.

**Learned areas for attackers.** For each 50 cm square, compare how often players standing there 10 seconds in went on to plant at each site with how common that site is overall. Smooth over about 2 m. The square belongs to a site when that ratio is 1.15 or more, otherwise it is "between".

**Nearest site on foot for defenders**, if it is at least 5 m closer than the next one. Otherwise "between". This gives the same area as Haven's hand-drawn boxes for 71% of defender positions.

**Haven keeps the hand-drawn areas**, because section 14.6 counts depend on them. Learned areas are used on every other map, and on Haven only for the comparison test.

**Place names come from the public list at valorant-api.com**, downloaded into the output folder and never committed. Without it the app says "near A" instead of "A Lobby". Alternative: name every place by hand.

**Map file** (example numbers)

```json
{
  "format": 2, "map": "haven", "games": 396, "cell": 50, "origin": [0, 0], "size": [200, 240],
  "floor": [249, 249, null], "guessed": [0, 0, 0],
  "upper": [[41, 88, 512]], "boxes": [ { "corners": [[0, 0]], "top": 380, "base": 249 } ],
  "outline": [[[0, 0], [0, 50]]],
  "sites": [ { "name": "A", "pos": [1000, 2000] } ],
  "areas": "...", "walk": "...",
  "check": { "within30cm": 0.96, "guessedShare": 0.03, "areaHit": 0.63, "areaBase": 0.41, "use3d": true, "usePlans": true }
}
```

**A rebuilt map gets one file per version.** `maps/versions.py` lists the older versions with the first day they no longer fit. The newest version keeps the plain name (`abyss`), and older ones get their own (`abyss-old`). The list of matches still says Abyss, and gives each match a `mapFile` to load. Alternative: use only games on the newest version, but then 34 matches would be shown on the wrong map.

**Never count games on two versions together.** Lineups, plans, similar rounds and other features that combine a team's games must group them by `mapFile`, not by `map`. Otherwise an old lineup could be shown in a place that no longer exists.

## Risks / Trade-offs

- [Maps with few games look rougher] → Add 2D positions from match files, which already cleaned up Abyss and Icebox in a test. Show guessed floor in a paler color.
- [Spots nobody visits are missing] → They are drawn as empty, not as wall. No feature depends on them.
- [A map changed between patches] → One file per version, chosen by date. The build warns if heights differ by more than 50 cm over a large area, or if an area is used only before or only after some day. A person then adds the version to the list.
- [Do map files count as match data under the license?] → Most likely not. The license counts a derived file as Data only if it "still contains or allows reconstruction of" the content, and its README allows aggregate results. A map file holds floor heights and outlines from many games, and nothing about players or matches. One rule also mentions "any derivative", so ask the organizers once before publishing.
- [Learned areas are weaker on maps with few games] → Each map must pass the check before plans and tips turn on.

## Open Questions

- Do the organizers agree that map shapes may be public? The license text points to yes.
- Who on the team knows the maps well enough to look over all 12?
