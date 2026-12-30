## Context

The project folder has only the prototype and OpenSpec files. The prototype's extractor needs Bun, and its analysis uses `fork`, so neither runs on Windows. I checked the real files before writing this:

- 857 VALORANT series with 2,081 maps. 1,983 maps are valid, finished and have an ability file.
- The files unpack to about 160 GB, so they must be read as a stream.
- A separate recount with new Python code gave the prototype's exact rounds, wins, round types and losses.
- One map takes 0.3 to 4 seconds. All 1,983 maps take about 5 minutes on 8 processes and 750 MB on disk.
- Rounds end in four ways: `opponentEliminated`, `bombDefused`, `bombExploded`, `timeExpired`.
- 96% of kills name a weapon. The rest are ability kills: in 10,418 of 10,482 cases, the damage right before names the ability. Where both exist, they agree in 99.96% of kills.
- All damage events carry the victim's position.
- 22 maps have rounds that were rolled back and played again. GRID sends an event with a "!" and `revertedEventId` for everything that no longer counts.
- 27 maps have a round that was started and cancelled. It has no winner, but GRID still counts it.
- 513 of 28,216 plants name only the team, so the player and the place are missing.
- About 1% of team lists hold a sixth or seventh player, marked `inactive` and without a position.
- Purchases are not recorded as events. What a player holds when the barriers drop is.

## Goals / Non-Goals

**Goals:**
- One command starts the app on Windows, macOS or Linux.
- Imports give the numbers in section 14.6 of the prototype document.
- The page can also run as plain files, so a demo can be hosted without a server.
- Licensed data can't slip into git by accident.

**Non-Goals:**
- Live matches, League of Legends, user accounts, a database.
- Any claim about where utility landed.

## Decisions

**Python does the whole import.** It streams with `zstandard`, skips lines without the `game_id` before parsing, and parses with `orjson`. Alternatives: keep the Bun script (not installed, and a second language for one step), or DuckDB (the nested events would still need custom code).

**One JSON file per map played, no database.** A map never changes after import, and one person uses the app at a time. A full table of about 41,000 rounds would be roughly 25 MB. JSON also lets the hosted demo run without a server. Alternatives: SQLite (needed only if several people must share notes) and Parquet (the browser can't read it directly). All file access goes through one module, so SQLite can be added later.

**The page reads files, the server only adds actions.** The page loads `catalog.json`, `games/<id>.json` and so on by relative path. FastAPI serves those same paths and adds import and AI calls under `/api`. If `/api/status` doesn't answer, the page switches to read-only mode. Alternative: a normal REST API, which would need a second code path for the demo.

**Round IDs name the map too.** The ID is `<seriesId>-<gameNumber>:<round>`, for example `2934512-1:7`. The prototype document used `<seriesId>:<round>`, which breaks once a series has several maps.

**Time zero is when the barriers drop**, taken from `round-ended-freezetime`. All times are seconds from there. Side, held items, money and `loadoutValue` come from the full state in that same event.

**Workers use `spawn`-safe code.** `ProcessPoolExecutor` with top-level functions works on Windows. Bulk import writes each file to a temporary name, then renames it, so a stopped run never leaves half a file.

**The sample matches are written in GRID's own format.** A generator creates `events_*.jsonl.zst` and ability files for made-up teams on a made-up map, and the normal import reads them. This tests the real path from start to finish. The repo holds only the generator. The files are made on first start, so git never holds a match file of any kind and the check needs no exceptions. Alternative: hand-written app JSON, which would skip the importer.

**Look.** Colors, type and spacing come from the prototype page, as CSS variables for light and dark.

**Easy to get wrong**
- Read the data repo's `AGENTS.md` first.
- One series file holds several maps. Filter by `game_id`.
- `seriesState` is complete only when `includesFullState` is true. A missing field doesn't mean it was removed.
- Many casts happen before the barriers drop. Match them to rounds by `game_id` and time.
- With `gap_exceeded`, don't use `interpolated`. Use `frame_before` or `frame_after`, whichever is closer in time.
- No event says that an ability was destroyed, picked up or activated later.
- Undo exactly the event that `revertedEventId` names. Never guess from the times.
- Number rounds as players count them. A cancelled round would otherwise shift the second pistol round.

**Shape of one imported map** (example numbers)

```json
{
  "format": 1, "id": "2934512-1", "seriesId": "2934512", "gameId": "...", "map": "haven",
  "date": "2026-04-15", "madeUp": false,
  "teams": [ { "id": "t1", "name": "Team One", "score": 13 } ],
  "players": [ { "id": "p1", "name": "player1", "team": "t1", "agent": "viper" } ],
  "rounds": [ {
    "id": "2934512-1:7", "n": 7, "start": -38.2, "decided": 66.4, "end": 73.5,
    "winner": "t1", "endReason": "bombExploded",
    "teams": { "t1": { "side": "attack", "buy": "gun", "loadout": 21400, "money": 3100 } },
    "gear": { "p1": { "items": ["vandal", "heavyshield"], "abilities": { "poison-cloud": 1 }, "loadout": 4300, "money": 600 } },
    "positions": { "p1": [[-12.4, 520, 810], [0.6, 512, 802]] },
    "casts": [ { "id": "c1", "t": 0.4, "player": "p1", "ability": "poison-cloud", "slot": "ABILITY_1",
      "pos": [512, 802, 249], "view": [-0.27, -0.05, 0.96], "velocity": [0, 0, 0], "precision": "good" } ],
    "kills": [ { "t": 18.2, "kind": "enemy", "killer": "p1", "victim": "p7", "with": "vandal", "assists": ["p2"],
      "first": true, "pos": [430, 990], "killerPos": [610, 700] } ],
    "revives": [ { "t": 24.0, "player": "p7", "by": "p8" } ],
    "damage": [ { "t": 17.9, "from": "p1", "to": "p7", "with": "snake-bite", "amount": 24, "pos": [430, 990] } ],
    "plant": { "t": 21.3, "player": "p1", "pos": [540, 1130] },
    "defuse": null
  } ]
}
```

`decided` is when the round was won, `end` is when the next one is about to start. `kind` is `enemy`, `team` or `self`.

`precision` is `good`, `rough` (movement recorded only once per second, or the nearest sample is far away in time) or `none`.

## Risks / Trade-offs

- [A GRID field is missing in some series] → The import report lists every gap, and incomplete rounds are left out and named, never repaired with guesses.
- [Someone runs `git add -f` on data] → `check-repo` runs before each commit and again in the release check.
- [The first import of a map takes up to 4 seconds] → Show progress, then open it from disk in under a second.
- [The disk fills up] → The data clone takes about 2 GB on disk, and importing every map adds about 0.75 GB. `doctor` warns below 5 GB free.
- [The data clone is slow] → Use the sparse clone from the prototype README: only `meta`, `val` and `val-ability-supplements`.

## Open Questions

- Which team member's GitHub account will hold the public repo?
