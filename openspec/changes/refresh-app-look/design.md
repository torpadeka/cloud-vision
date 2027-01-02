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

**Official maps in our colors.** The flat map is the game's own minimap, because coaches recognize it at once and walls, doors and boxes are exactly where they know them. The app recolors it: floors, sites and lines take the map colors above, so blue and orange still belong to the teams. This was tried on Haven in light and dark. The map built from recorded positions stays, for floor heights, areas and 3D, and as the flat map when there is no picture. In 3D the official picture lies on that floor, so 2D and 3D show the same map. Alternative: only our own drawing. It needs nobody's permission and overlaps Haven's minimap by 95%, but a coach has to learn it, and spots nobody visited are missing.

- The pictures come from Riot's public content catalog, which Riot's developer site calls "free to use". The version it links to is from patch 8.09, so newer maps come from valorant-api.com, where the app already gets the place names.
- They are downloaded into the output folder, like the place names, and are never committed. The repo check looks for them.
- Everything public uses our own drawing: the demo, screenshots, the video, and any build others can open, also if it would download the pictures itself. That changes only if a Riot license clearly covers these pictures and this use. We decided on 1 January 2027 not to ask Riot. The organizers can't decide it, because the pictures are Riot's. The made-up map and `mockup/` keep our own drawing too.
- The line at the foot of every page says that the pictures belong to Riot Games and that Riot does not endorse the project. The replay has no foot, so there it is a small line at the bottom left of the map, under "Faded: last seen more than 5 s ago".
- `add-map-geometry` still builds shapes from recorded positions only. The picture is laid on top and never used to build. Guessed floor stays paler through it.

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

**Lists that scroll.** Panels use our own scroll bar: a thin bar without a track, 16px away from the numbers, darker under the pointer. The wheel, touch and keyboard work as usual, because only the look changes. A list fades at an edge only while there is more in that direction, so a cut-off row doesn't look like the end. Buttons stay outside the fade. The arrow in a dropdown is 14px from the edge. Alternative: the browser's own scroll bar, which looks different on every computer and sat against the numbers.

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

**Long matches in the match list** ([picture](mockup/long-matches.webp)). A row has room for 25 rounds. A match with overtime scrolls sideways inside its own row, and the page stays still. Three things show that there is more: the scroll bar is always visible, the rounds fade out at that edge, and a round button with an arrow sits there. The button moves to the later rounds, and one on the left goes back. The arrow keys and swiping work too. On a phone the rounds get narrower first, down to 14px, and then scroll. Shorter matches show none of this. Alternative: squeeze every round into the row, which makes the icons too small to tell apart.

**Economy on Summary** ([picture](mockup/economy.webp)). One line per team on the same axis, so a coach sees at once who had more and where a team bought low. Loadout has a dashed line at 10,000, where a gun round starts. The lines break at halftime, because money starts over. Circles and squares tell the teams apart without color. Pointing at a round shows both teams' numbers. "Both together" adds loadout and money left. On a phone each half is its own chart. Alternative: bars, tried first. With 24 rounds and two teams, that is 48 bars to compare one by one.

The lines also break at round 25, where overtime starts. The dashed line shows only for loadout, because a gun round is not about the money left. The rounds are links, and the signs under them say who won.

**Who was ahead** sits right above the signs of each round, so one look at a round shows both. Only the largest lead of each team has its score, and every round's text has the score after it. Alternative: a chart of its own, which would repeat every round number and link.

**Lineups** ([picture](mockup/lineups.webp)). The map is in the middle. The list on the left sorts abilities by what to do about them: "Prepare for these spots", "Know the common spots", "They mix it up". The panel on the right shows up to four spots, numbered like on the map. Below them is one box for every round on that side, game by game, filled where the lineup was used, so a coach sees when a team dropped a habit. The landing label sits right under the spots. "rough position" is next to the spot's time, in the table and on the 3D view's label. "Watch 21 rounds" opens all 21, from every chosen game. The mockup can open only one of the four games, and says so. An ability without a repeated spot says that there is nothing to prepare for. All lineups are in a table under the map.

The button "4 of 4 games" opens the list of games with date, opponent and score. Unchecking one changes every count, spot and box on the page at once ([picture](mockup/choosing-games.webp)). With fewer than two games the page says why it is empty, and the list and "Use all 4 games" bring it back. Alternative: only the table, which names 44 places on defense without showing one.

What was built differs in five points (#22). The two teams are a switch under the title instead of a menu in it, so the other team is one click away. The list of games holds every game of the team on this map, with the usual six checked. All spots are listed, not only four. "Watch 21 rounds" sits right under the spots, because at the bottom it covered the rounds. Each spot has its own aim line, because several spots can share a place and differ only in the aim. "See it in 3D" and the landing label wait for #9 and #11.

Below the map is also a table of the team's plans with their early signs (#23), which no mockup shows. A click on a sign shows its spot on the map above.

**How a plan was beaten** (#27) opens as a panel over the page, from a button under the name of the plan, because no mockup shows it. Escape, "Close" and a click beside it lead back to the same place. In the replay, a box under the players names the plans of both teams. On a low screen it starts folded, so all ten players stay in view.

**Confirming a landing** ([choosing](mockup/confirm-landing.webp), [saved](mockup/confirmed-landing.webp)) replaces the right panel until it is saved or canceled, so the map stays free to click. The map starts without a mark, and Save is off until the coach picks a point, so a guess can't be saved by accident. With the keyboard, the arrow keys move the point 1 m, or 5 m with Shift. The panel says how many throws the point will count for. Once saved, the map shows a ring with a check, and the panel shows "Confirmed", the date, the note, "Change" and "Remove". "Remove" brings the old label back. A landing that is not known, a line or near the player can be confirmed, and the confirmation wins over them. In 3D the same ring lies on the floor.

**Utility** ([flat](mockup/utility.webp), [3D](mockup/utility-3d.webp)). The heat is drawn in the text color, because blue and orange are teams. Squares are 4 m wide in four steps, and squares with 3 or more throws show their number. A square that is mostly behind a wall joins its neighbor, so no number sits on a wall, and the list says "this spot, about 4 m wide" instead of naming a square. Six filters: team, side, player, type, ability and part of the round. The list of abilities shrinks with the team, player and type. In 3D the same squares become blocks, taller for more throws. The coach drags to turn the map, scrolls to zoom and clicks a block to list its throws.

"Landings" replaces the heat ([picture](mockup/landings.webp)). It has no squares, because an estimate is wider than a square: each estimated landing is a soft area 10 m wide, and overlapping areas get darker. The panel counts confirmed, estimated and unknown landings apart, and never says that something "landed here" for an estimate. A confirmed landing is the ring with a check. It covers exactly the throws of its lineup. A throw from the same spot with another aim stays unknown or estimated.

Below are the most used utility and one player's throws ([picture](mockup/player-throws.webp)): every throw on one map, flat or 3D, next to a list by ability with round, place, time and a link to 3D. Above the list is the player's utility damage. It opens a list of every moment ([picture](mockup/utility-damage.webp)) with round, ability, who was hit, how much and when, and each one opens the replay one second before the hit. Where 3D is off for a map, it is off in every part of the page, and the flat map and the lists stay. Wherever a flash ability is chosen, a sentence says that the data does not record who was flashed. Alternative: a smooth heatmap from blue to red, which looks like the two teams and can't be read in grayscale.

What was built differs in three points (#12). "Most used utility" and the utility damage stay on Summary. "Landings" also counts what is placed near the player and walls that follow the aim, because the replay draws those as estimates too. In 3D the legend has the greys of the blocks, where brighter means more.

**Settings** ([picture](mockup/settings.webp)). The first choice is who writes the text. Next to it are only the fields that choice needs, what is in use and where it was set, and the test. "In use" changes only after Save, also for "No AI". The page from #19 already works this way inside. It gets this layout and keeps its list: prices for a million tokens, the suggested model first, and the model that steps in. The browser's back button returns to the page the coach came from.

**Player plan** ([picture](mockup/player-plan.webp)). The page on screen is the A4 page that prints, and it stays white in dark mode. The maps are cut to the half that matters, so the letters can be read on paper. The coach's own fields print as lines to write on when they are empty. Typed text always prints in full: both fields share the free space, about 10 lines together. If it is longer, the page says by how many lines and Print stays off until it fits. The app always measures the A4 page, also on a phone. The browser's own print command can't be stopped, so there the text runs on to a second page instead of being cut. For print the app turns the text into normal paragraphs, because a tall text field can't break across pages. Each plant count opens its own rounds. A draft by AI says "AI draft, not accepted yet" on the page itself, so a printed draft can't pass as final.

**Switching maps** ([Summary](mockup/map-switch.webp)). With more than one map, the names next to the title are the switch on Summary, Lineups and Utility, with each map's score or "not imported yet". In the replay they are in a menu under the clock, because the map needs the room. The choice stays when the coach moves between the four pages. Choosing a map that isn't imported starts the import at once, with progress on whichever of the four pages is open, and the first map stays one click away. With one map there is only its name.

**Small windows.** At 1280 wide the panels get narrower and scroll. On a phone the bar at the top scrolls to the open page. On a phone ([pictures](mockup/phone.webp)) Lineups shows the list, then the map, then the spots. Utility shows the map, then the filters. The plan loses its A4 shape on screen but still prints on one page.

## States

A state takes the whole page only when there is nothing to show. If a part is missing, the rest stays and one sentence says why, in the place of that part ([pictures](mockup/states.webp)).

| Page | Empty | Loading | Error | Turned off |
| --- | --- | --- | --- | --- |
| Matches | No match fits the search. Clear the search | Reading the match list | The list could not be read. Make a new list | In place: importing is off without the server |
| Summary | The recording has no finished round. Open the other map | Importing, with progress | This map could not be imported. Try again, or open the other map | In place: AI text is off. Open the settings |
| Replay | This round has no positions. Go to the next round | Loading, with both teams' names | The match could not be opened. Import it again | In place: 3D is off on this map |
| Lineups | Nothing repeated on this side. Look at the other side | Comparing throws from the chosen games | In place: one game could not be read, the counts use the others. Import it again | Needs at least 2 games. Choose more games, or see the utility of this match |
| Utility | In place: no throw fits the filters. Clear the filters. Whole page if nobody used utility | Counting the throws | The match could not be opened. Import it again | In place: 3D is off, or no landing is known. The filters still work |
| Scouting | No games of this team on this map. Open a map they played | Reading the games | In place: one game could not be read. Import it again | In place: plans are off on this map. Open the lineups |
| Settings | "No AI" is chosen | Loading the settings | The settings could not be loaded. Try again | Not in the bar without the server |
| Player plan | Not enough games. Choose other games | In place: writing the draft | In place: the draft was not used. Try again | In place: AI drafts are off. Open the settings |

Progress shows a bar only when the app knows how far it is. A page that is turned off for a match stays in the bar and says why when pointed at or reached with the keyboard.

## Risks / Trade-offs

- [No coach has tried it] → Show the mockup to at least one coach or player before #5 is finished.
- [See-through panels are slow on old laptops] → Fall back to solid panels if the replay drops below 30 frames per second. Not measured yet.
- [Riot may not allow the minimaps] → Riot's fan policy says not to use its maps in games or apps, while its developer site calls the catalog free to use. Everything public shows our own drawing.
- [The official picture may not line up with recorded positions] → Check it on every map before turning it on: at least 95% of recorded player positions must be on the picture's floor or within 50 cm of it, and a person looks over the doors and narrow paths once, because a share for the whole map can hide one wrong wall. Haven overlaps by 95% with our shape. Laying it on the 3D floor is not tried yet.
- [The match list already uses the old look] → Only its styles change.
- [add-match-import isn't archived yet] → Archive it first, because this change replaces one of its requirements.

## Open Questions

- Does the whole team agree to leave the prototype's look?
- Do four spots per ability and 4 m squares fit real matches? Both were only tried on made-up ones.
- Is 95% within 50 cm the right limit for the official pictures? It is a first guess from Haven.
