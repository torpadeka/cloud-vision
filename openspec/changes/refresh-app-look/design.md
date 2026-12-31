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

## Pages

How a coach moves through the app:

```mermaid
flowchart LR
  Matches -->|open a match| Summary
  subgraph Match
    Summary <--> Replay
    Summary <--> Lineups
    Summary <--> Utility
    Lineups -->|its rounds or one throw| Replay
    Utility -->|one throw| Replay
  end
  Scouting -->|rounds of a plan| Replay
  Scouting <--> Plan[Player plan]
  Plan -->|a count| Replay
  Settings
```

Matches, Scouting and Settings are on every page. Every count opens its rounds in the replay, and the replay has a button back to the page the coach came from.

**Lineups** ([picture](mockup/lineups.webp)). The map is in the middle. The list on the left sorts abilities by what to do about them: "Prepare for these spots", "Know the common spots", "They mix it up". The panel on the right shows up to four spots, numbered like on the map. Below them is one box for every round on that side, game by game, filled where the lineup was used, so a coach sees when a team dropped a habit. "rough position" goes next to the landing label. All lineups are in a table under the map. Alternative: only the table, which names 44 places on defense without showing one.

**Confirming a landing** ([picture](mockup/confirm-landing.webp)) replaces the right panel until it is saved or canceled, so the map stays free to click.

**Utility** ([flat](mockup/utility.webp), [3D](mockup/utility-3d.webp)). The heat is drawn in the text color, because blue and orange are teams. Squares are 4 m wide in four steps, and squares with 3 or more throws show their number. A square that is mostly behind a wall joins its neighbor, so no number sits on a wall. In 3D the same squares become blocks, taller for more throws. "Landings" replaces the heat instead of joining it, and says how many landings are not known. Below are the most used utility and one player's throws, with one small map per ability. Alternative: a smooth heatmap from blue to red, which looks like the two teams and can't be read in grayscale.

**Settings** ([picture](mockup/settings.webp)). The first choice is who writes the text. Next to it are only the fields that choice needs, what is in use and where it was set, and the test. The prices in the mockup are what one test cost on 31 December 2026. The app shows the prices OpenRouter lists.

**Player plan** ([picture](mockup/player-plan.webp)). The page on screen is the A4 page that prints, and it stays white in dark mode. The maps are cut to the half that matters, so the letters can be read on paper. The coach's own fields print as lines to write on when they are empty. A draft by AI says "AI draft, not accepted yet" on the page itself, so a printed draft can't pass as final.

**Switching maps** ([Summary](mockup/map-switch.webp)). With more than one map, the names under the title are the switch, with each map's score or "not imported yet". In the replay they are in a menu under the clock, because the map needs the room. With one map there is only its name.

**Small windows.** At 1280 wide the panels get narrower and scroll, and the main button stays at the bottom of the Lineups panel. On a phone ([pictures](mockup/phone.webp)) Lineups shows the list, then the map, then the spots. Utility shows the map, then the filters. The plan loses its A4 shape on screen but still prints on one page.

## States

A state takes the whole page only when there is nothing to show. If a part is missing, the rest stays and one sentence says why, in the place of that part ([pictures](mockup/states.webp)).

| Page | Empty | Loading | Error | Turned off |
| --- | --- | --- | --- | --- |
| Matches | No match fits the search. Clear the search | Reading the match list | The list could not be read. Make a new list | In place: importing is off without the server |
| Summary | This map is not imported yet. Import it | Importing, with progress | This map could not be imported. Try again, or open the other map | In place: AI text is off. Open the settings |
| Replay | This round has no positions. Go to the next round | Loading, with both teams' names | The match could not be opened. Import it again | In place: 3D is off on this map |
| Lineups | Nothing repeated on this side. Look at the other side | Comparing throws from the chosen games | In place: one game could not be read, the counts use the others. Import it again | Needs at least 2 games. See the utility of this match |
| Utility | In place: no throw fits the filters. Clear the filters. Whole page if nobody used utility | Counting the throws | The match could not be opened. Import it again | In place: 3D is off, or no landing is known |
| Scouting | No games of this team on this map. Open a map they played | Reading the games | In place: one game could not be read. Import it again | In place: plans are off on this map. Open the lineups |
| Settings | "No AI" is chosen | Loading the settings | The settings could not be loaded. Try again | Not in the bar without the server |
| Player plan | Not enough games. Choose other games | In place: writing the draft | In place: the draft was not used. Try again | In place: AI drafts are off. Open the settings |

Progress shows a bar only when the app knows how far it is. A page that is turned off for a match stays in the bar and says why when pointed at or reached with the keyboard.

## Risks / Trade-offs

- [No coach has tried it] → Show the mockup to at least one coach or player before #5 is finished.
- [See-through panels are slow on old laptops] → Fall back to solid panels if the replay drops below 30 frames per second. Not measured yet.
- [The match list already uses the old look] → Only its styles change.
- [add-match-import isn't archived yet] → Archive it first, because this change replaces one of its requirements.

## Open Questions

- Does the whole team agree to leave the prototype's look?
- Do four spots per ability and 4 m squares fit real matches? Both were only tried on made-up ones.
