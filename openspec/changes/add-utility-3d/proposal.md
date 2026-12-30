## Why

A flat map shows where a player stood, but not how a throw was aimed or why a spot works. The ability files record each caster's exact 3D position and aim, so a coach can click any utility during a round and see it in 3D, at that moment.

## What Changes

- Click any utility in the replay or the event list to open it in a 3D view of the map, at the same moment of the round.
- See the thrower, their aim, the other players, and the landing if it can be known. Orbit around it, or see what the thrower saw.
- Every throw gets one honest landing label: confirmed, estimated, near the player, not known yet, not possible to know, or not tracked.
- When a throw hurt someone, show the area where it hit them.
- Show one player's utility for the whole match, or a heatmap of the whole match, in 2D and 3D.

Left out: flight paths, bounces, wall heights, ceilings, and landing estimates from other games (those come with `add-lineups`).

## Capabilities

### New Capabilities
- `utility-3d`: opening utility in 3D from any moment, the camera and the thrower's view.
- `utility-landing`: the landing label for every throw, and the area where it hurt someone.
- `utility-heatmap`: filters and heatmaps for a whole match.

### Modified Capabilities

None.

## Impact

- New feature folders `web/src/utility3d/` and `web/src/heatmap/`. New dependency: three, loaded only when 3D opens.
- Reads map files from `add-map-geometry` and casts from `add-match-import`. Uses the shared clock from `add-round-review`.
- Extends the ability catalog with a landing label for each ability.
