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
