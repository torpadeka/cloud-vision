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

**Where it hurt someone.** For the damage abilities above, pair damage with a throw by the same player in the same round. The time limits come from the prototype: 12 seconds for `snake-bite`, 8 for `shock-bolt` and 90 for `nanoswarm`. The others start at 12 seconds, or 90 for `razorvine`. Those are guesses to check. If several throws fit, take the latest, or for `nanoswarm` and `razorvine` the one aimed closest to the victim. The area is a 5 m circle around the middle of the victims' positions in the first 0.8 seconds.

**Heatmap.** Count casts on the 50 cm squares and smooth over 2 m. The default shows where utility was thrown from. The landing layer has its own switch and only uses throws with a known or estimated landing. The legend shows counts, not percentages.

**Free the 3D memory when the drawer closes,** and keep only the last map loaded.

## Risks / Trade-offs

- [The PC or browser has no 3D support] → Keep the 2D card with the same facts, and say why 3D is off.
- [A rough recording puts the thrower in a wall] → Show the "rough position" label from the import, and snap only the figure's feet to the floor, never the stored numbers.
- [Coaches want the landing for every smoke] → Say plainly that GRID doesn't record it, and offer the "confirm it in a custom game" step from `add-lineups`.
- [The label for an ability is wrong] → The catalog review by a VALORANT player covers the labels too.
