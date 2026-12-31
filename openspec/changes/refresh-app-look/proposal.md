## Why

Coaches will use CloudVision between matches and in front of their team, so it has to be quick to read and good to present. The first look came from the prototype, which was built for one report. It has no shared navigation, a page that is too narrow for a replay with a side panel, and nothing that sets it apart. Ticket #40 asks for one design for the whole app before the replay (#5) is built.

## What Changes

- **New colors, type and spacing**, in light and dark, instead of the prototype's.
- **One bar for navigation**: Matches, Scouting and Settings everywhere, and Summary, Replay, Lineups and Utility inside a match.
- **A match opens on its Summary**: who was ahead after every round, the rounds worth watching, then the AI summary, scoreboard, economy, plans and utility.
- **The replay fills the window**: the map, one side panel (Findings, Events, Players) and the playback bar.
- **A lifeline for every player** in the playback bar, so a coach sees who died and when without playing the round. On a small laptop it starts as one slim line, to leave room for the map.
- **Official minimaps in our colors** on the flat maps, instead of only our own drawing. They are downloaded, never stored in the repo.
- **Scouting uses the replay's flat map.** 3D stays where height matters: throws and the key rounds.

After this, a coach can go from a match to its deciding moment in a few clicks, and every page works the same way.

Left out: any change to the import, the numbers or the files on disk. No new claims about landings or counters.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `app-shell`: "Same look as the prototype" is replaced, and navigation, page width and shared states are added.
- `round-review`: uses the official minimap, and adds the side panel, the lifelines and the loadout bar. Utility in the event list moves behind "Show utility", and deaths and revives can be reached with the keyboard.
- `match-summary`: the page starts with the score and the rounds to watch, the AI summary comes after them instead of first, and the scoreboard and economy come before the plans.
- `scouting-report`: where players stood is shown on the flat map, and marks that cover each other are moved apart by at most 4 m, or shown as one group.

## Impact

- `web/src/styles.css` gets the new values. The match list that is already built changes its look, not what it does.
- New font: Mona Sans, stored in the repo with its license. The app must not load fonts from the internet.
- `design.md` in add-match-import ("Look") and add-round-review ("Colors") point here instead of to the prototype.
- #5 can start once this is agreed.
