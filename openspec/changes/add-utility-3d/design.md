## Context

The prototype has a 3D view for Haven's B site only, built from hand-made blocks, and it covers 7 lineups. I built all 12 maps from positions as a test and drew still pictures with three.js. Clicking, orbiting and the thrower's view have not been tried yet.

What the data holds for a cast: exact 3D position, aim direction and speed of the caster. What it doesn't hold: the flight, the bounce, the landing, and who was flashed.

Damage events always carry the victim's position. Molly, grenade and shock bolt type abilities appear as damage sources: `nanoswarm`, `snake-bite`, `hot-hands`, `incendiary`, `mosh-pit`, `razorvine`, `paint-shells`, `shock-bolt`, `guided-salvo`, `frag-ment`, `aftershock`, `armageddon` and `orbital-strike`.

## Goals / Non-Goals

**Goals:**
- 3D opens from any utility at any moment, and closing it returns to the same place.
- A coach can copy a throw in a custom game from what they see.
- Nobody mistakes an estimate for a fact.

**Non-Goals:**
- Simulating throws. Without wall heights and bounce rules, a drawn path would be made up.

## Decisions

**The 3D view is a drawer beside the replay, on the same clock.** Alternative: a separate page, which would lose the round's context.

**Plain three.js, loaded on demand.** One map file (about 0.3 MB compressed) becomes a few merged meshes. Alternatives: React Three Fiber (one more layer for a small scene) and a game engine (far too heavy).

**What is drawn**
- Floor from the map file. Guessed floor is paler. Walls are see-through, so nobody hides behind them.
- The thrower at their recorded 3D position, and other players at their 2D position plus the floor height.
- The aim as a dashed line that ends at the map's edge or after 40 m. Its label says "aim, not the flight path".

**Thrower's view.** The camera sits 1.55 m above the thrower's recorded position and looks along the recorded aim. The eye height and the 103 degree field of view come from game knowledge, not from the data, so both need one check in the game. A note says that wall heights are not real.

**Landing labels** live in the ability catalog. My suggestion for all 111 abilities is in `../add-round-review/abilities.md`. The labels from the prototype stay as they are:

- `estimated_line`: `toxic-screen`, because the wall follows the aim.
- `near_player`: `turret`, `alarmbot`, and other devices placed by hand.
- `not_possible`: `dark-cover`, `sky-smoke`, `ruse`, `stars`, `nebula-dissipate`, and everything else placed on a map screen. There the stance says nothing.
- `unknown`: `poison-cloud`, `recon-bolt`, and all other thrown smokes, flashes, recon and mollies until there is evidence.
- `not_tracked`: movement, self-use, drones, stuns and blinds where the spot and direction matter more, including `paranoia`, `relay-bolt`, `fast-lane`, `high-gear`, `shrouded-step` and `owl-drone`, as in the prototype.
- `confirmed` and estimates from similar throws are added by `add-lineups`.

**Where it hurt someone.** For the damage abilities above, pair damage with a throw by the same player in the same round. The time limits come from the prototype: 12 seconds for `snake-bite`, 8 for `shock-bolt` and 90 for `nanoswarm`. The others have 12 seconds, or 180 for `razorvine`. If several throws fit, take the latest, or for `nanoswarm` and `razorvine` the one aimed closest to the victim. The area is a 5 m circle around the middle of the victims' positions in the first 0.8 seconds.

Hits with less than a second between them belong to one throw. Pairing each hit for itself said of 140 `nanoswarm` throws in all real matches that they hurt someone, only because a victim ran from one aim toward another.

Three more rules keep the area true. A throw that was still in the air is not taken if an earlier one fits: the shortest flights of real throws are the limit. Victims more than 10 m apart never share an area, because halfway between them nobody was hurt. Where damage fits no throw, the card says only "not known yet", not that nobody was hurt.

The guesses were checked on 2 January 2027, on every real throw that hurt someone and was the player's only one of that ability in the round. There it is certain which throw it was. `tests/test_landings.py` repeats the check.

| Ability | Throws | First guess | Longest wait | Result |
| --- | --- | --- | --- | --- |
| `aftershock` | 867 | 12 s | 3.5 s | kept |
| `armageddon` | 292 | 12 s | 7.3 s | kept |
| `frag-ment` | 996 | 12 s | 8.0 s | kept |
| `guided-salvo` | 874 | 12 s | 7.4 s | kept |
| `hot-hands` | 674 | 12 s | 6.2 s | kept |
| `incendiary` | 778 | 12 s | 15.8 s | kept, 99.1% fit |
| `mosh-pit` | 321 | 12 s | 7.7 s | kept |
| `orbital-strike` | 377 | 12 s | 5.3 s | kept |
| `paint-shells` | 3,982 | 12 s | 5.8 s | kept |
| `razorvine` | 352 | 90 s | 343.8 s | raised to 180 s, 99.1% fit instead of 95.5% |

Of the limits from the prototype, `snake-bite` keeps all of 4,585 throws, `shock-bolt` 99.9% of 1,255 and `nanoswarm` 98.2% of 379. A throw past its limit stays "not known yet".

**Heatmap.** Count casts on squares of 4 m in four steps: 1 or 2, 3 to 5, 6 to 11, and 12 or more. `refresh-app-look` chose these over 50 cm squares smoothed over 2 m, because a square has a number and a list of throws. In 120 real matches (2 January 2027), 62% of the used squares had 1 or 2 throws and 1.7% had 12 or more, so the busy spots stand out. The page counts the same throws as "Most used utility", so nothing after a round was decided. In 3D each square is a block at the median height of its throws. The default shows where utility was thrown from. The landing layer has its own switch and only uses throws with a known or estimated landing. The legend shows counts, not percentages.

**Free the 3D memory when the drawer closes,** and keep only the last map loaded.

## Risks / Trade-offs

- [The PC or browser has no 3D support] → Keep the 2D card with the same facts, and say why 3D is off.
- [A rough recording puts the thrower in a wall] → Show the "rough position" label from the import, and snap only the figure's feet to the floor, never the stored numbers.
- [Coaches want the landing for every smoke] → Say plainly that GRID doesn't record it, and offer the "confirm it in a custom game" step from `add-lineups`.
- [The label for an ability is wrong] → The catalog review by a VALORANT player covers the labels too.
