## Context

Users in order: coaches and analysts (short on time, on a laptop or a big screen, often presenting), then players, then judges with about two minutes. The design was tried in a clickable mockup with the made-up matches. Screenshots of it are in `mockup/`. Where they differ from the specs, the specs win. No coach has tested it yet.

## Goals / Non-Goals

**Goals:** find the deciding moment fast, readable from across a room, one system for all pages.

**Non-Goals:** a phone-first app, themes, animations that only decorate.

## Decisions

**Colors.** Neutral surfaces, so the two teams are the only color.

| Name | Light | Dark |
| --- | --- | --- |
| Page | `#ffffff` | `#000000` |
| Band | `#f5f5f7` | `#121214` |
| Around the map | `#e4e4ea` | `#0a0a0c` |
| Map floor, raised floor | `#ffffff`, `#eeeef2` | `#2b2b30`, `#38383e` |
| Text | `#1d1d1f` | `#f5f5f7` |
| Second text | `#66666c` | `#a3a3ab` |
| Team one | `#1560e6` | `#3d86ff` |
| Team two | `#e35200` | `#ff7430` |

Contrast, calculated from these values, lowest first:

| On | Light | Dark |
| --- | --- | --- |
| Text, on any surface | 13.3 (around the map) | 10.7 (raised floor) |
| Second text, on any surface | 4.5 (around the map) | 4.6 (raised floor) |
| Team marks, on the map's floors | 3.3 (orange, raised floor) | 3.4 (blue, raised floor) |

Text needs 4.5 and marks need 3. Alternative: keep the prototype's blue-gray page. It lost because its blue buttons and links look like a team.

**Type.** Mona Sans for everything. Scores and the clock use its narrow width, so they can be big without taking space. Alternative: the prototype's Bahnschrift and Segoe UI, which only Windows has, so the app looks different on every computer.

**Glass only on what floats.** The navigation, round strip, side panel and playback bar are see-through, because the map runs under them. Nothing else is. Alternative: cards everywhere, which makes every part look equally important.

**Summary first, then Replay.** A coach who has little time needs to know which rounds to open. Alternative: open the replay straight away, which shows round 1 and leaves the coach to search. The AI summary comes after the rounds to watch, because it can be off or still loading, and the page must not start with a gap.

**3D only where height matters.** Throws and key rounds use 3D. Scouting uses the flat map, because in 3D players hid behind walls and each other. Marks that would overlap move apart by at most 4 m, and the page says so. If that isn't enough they become one group. No plan in the mockup needs a group: its largest move is 3.8 m. Alternative: one 3D view everywhere, tried and dropped for that reason. The mockup draws solid walls in 3D. The app keeps the see-through walls that `add-utility-3d` asks for. The mockup also outlines estimated areas with dashes. The app gives them soft edges, as `app-shell` says.

**Lifelines.** One line per player instead of a count of players alive, because a coach asks who died, not only how many. They cost map height, so they collapse. Map heights, measured in the mockup:

| Window | Map with lifelines | Map with slim bar |
| --- | --- | --- |
| 1440 x 810 | 534px | 612px |
| 1280 x 630 | 384px | 456px |

**Words.** Short column names like ADR and KAST, with their meaning under the table. Alternative: full names in the header, which makes the columns too wide for a laptop. No all-caps labels and no arrows after links, because they add noise and no meaning.

**Width.** Reading pages stop at 1132px, so tables and lines of text stay easy to follow and every section starts at the same edge. Alternative: the full window everywhere, which spreads a scoreboard too far on an external monitor.

## Risks / Trade-offs

- [No coach has tried it] → Show the mockup to at least one coach or player before #5 is finished.
- [See-through panels are slow on old laptops] → Fall back to solid panels if the replay drops below 30 frames per second. Not measured yet.
- [The match list already uses the old look] → Only its styles change.
- [add-match-import isn't archived yet] → Archive it first, because this change replaces one of its requirements.

## Open Questions

- Does the whole team agree to leave the prototype's look?
- Lineups, Utility, the heatmap, Settings and the player plan are not drawn yet, and neither is switching maps in a match with more than one. They follow these rules and are added here before #40 closes.
