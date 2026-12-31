## Why

A coach reviews a match one round at a time, and today that means scrubbing through video. The GRID files already hold every position, kill, plant and ability, so CloudVision can show any round as a clear 2D replay and jump straight to the moments that matter.

## What Changes

- A match page: pick a map, see all rounds in a strip, open one.
- A 2D replay on Riot's minimap, or on our own map drawing where there is none, with the round timer, players, kills, plant, defuse and utility.
- An event list next to the replay. Clicking an event jumps to its moment.
- Filters for team and player.
- "All together": many rounds on top of each other at the same moment, to spot habits.
- Links: any number in the app can open the rounds behind it, and the address bar remembers match, round and time.
- A catalog with a readable name and type for all 111 abilities in the data.

Left out: match video, voice, health bars, bullet paths, and any AI.

## Capabilities

### New Capabilities
- `round-review`: the match page, the replay, the event list, filters and round links.
- `ability-catalog`: names and types for every ability.

### Modified Capabilities

None.

## Impact

- New feature folders `web/src/replay/` and `web/src/match/`, plus one shared clock that the 3D view will also use. New dependency: zustand.
- Reads imported maps from `add-match-import` and map shapes from `add-map-geometry`.
- Every later feature opens its rounds through the links added here.
