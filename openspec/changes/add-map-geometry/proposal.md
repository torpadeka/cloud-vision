## Why

The prototype's 3D view was built by hand and covers only Haven's B site. Coaches need every map, and we can't use Riot's game files. The hackathon's ability files hold each caster's exact 3D position, 85,000 to 580,000 per map, so the maps can be built from where players really stood.

## What Changes

- Build a 3D map for each of 12 maps from recorded positions only: floor, ramps, ledges, boxes, upper floors, outline and walls.
- Mark every spot where the height is a guess.
- Give any 2D position a floor height, so players in the replay can stand in the 3D view.
- Find the plant sites and learn which part of the map belongs to which site.
- Name places like "C Lobby" by walking distance.
- Test each map on games it wasn't built from, and switch features on per map only when it passes.

Left out: real wall heights, ceilings, windows, doors that move, textures, and Summit in 3D (only 3 games).

## Capabilities

### New Capabilities
- `map-geometry`: building, checking and storing the 3D shape of a map.
- `map-areas`: plant sites, map areas, place names and walking distance.

### Modified Capabilities

None.

## Impact

- New code in `src/cloudvision/maps/` and a `build-map` command. Uses NumPy, SciPy and scikit-learn.
- Needs the bulk import from `add-match-import`.
- Writes one file per map to the output folder, about 0.3 MB compressed. A finished map file holds no players, times or match IDs, so it can ship with the app. Then nobody has to import hundreds of games just to see a map in 3D.
- The replay, 3D view, plans, lineups, tips and site prediction all read these files.
