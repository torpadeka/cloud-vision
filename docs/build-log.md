# Build log

What was built in each session, which JetBrains tool and which agent helped, and what a person decided or changed.

## 30 December 2026: match import, made-up matches, first pages

**Tools:** PyCharm 2026.3 with JetBrains Air. Claude Agent (Claude Opus 5.6) ran as an agent session in Air and used the IDE's Python environment and its built-in browser.

**Built**
- Import of GRID match files into one small file per map, with a report of everything the data is missing.
- Made-up teams, a made-up map and a small simulator that writes matches in GRID's own file format, so tests and the public demo need no licensed data.
- A local server, the match list with filters, and a first match page.
- A check before every commit that stops match data and API keys.

**Decided or corrected by a person**
- The prototype, the choice of features and their order.
- Tips show only what happened in real rounds. They never promise that a counter works.
- Any AI service can be set up inside the app, instead of one fixed provider.
- The agent first read the data license too strictly for map shapes. The team questioned it, the agent read the definitions again and changed the plan.
- All 111 ability types were checked by a person who knows the game.

**What the agent's own checks found**
- Importing all 1,983 usable maps showed 27 with a cancelled round that GRID still counts. Without a fix, the second pistol round would have been round 14 there.
- Opening the first real match showed an empty page: new browsers return a promise from `window.scrollTo`, and React tried to call it. Unit tests alone had not caught that.
- 143 FlyQuest Red rounds match the numbers counted for the prototype: 49 of 76 defense rounds and 31 of 67 attack rounds won.

## 31 December 2026: replay of a round in 2D (issue #5)

**Tools:** PyCharm 2026.3 with JetBrains Air. Claude Agent (Claude Opus 5.6) wrote the code in Air and looked at every map and theme in the IDE's built-in browser.

**Built**
- The replay page: both teams on the minimap, kills, plant, defuse, the round timer, a time bar with events, four speeds and keyboard control.
- One shared clock for time, speed and selection, which the event list and the 3D view will use too.
- Our own flat drawing of every map, for maps without a minimap and for everything public.
- The repo check now also stops Riot's minimaps, under any file name.

**Decided by the team**
- The work is split into GitHub issues, and each person takes whole features.
- Riot's minimap is the background on the user's own computer only.

**What the agent's own checks found**
- One Ascent player was drawn 465 m away from the map. Iso's ultimate takes two players to an arena far away, in 587 rounds of our matches. The position rule now leaves them where they were taken.
- In the light theme, the first floor was bright blue. The build shortens `#ffffff` to `#fff`, and the code that repaints the minimap misread it.
- In the made-up matches, all dots started faded, unlike in real ones. Made-up players stood perfectly still, which GRID's format can't tell from an old position. Now they fidget a little, as people do.
- Three rounds show the same positions as the prototype's replay, with half of them less than 5 cm apart.

## 31 December 2026: when an attack became readable (issue #34)

**Tools:** Claude Code (Claude Opus 5.6) in Orca planned, measured and reviewed. Two Claude Sonnet agents wrote the Python and the web part.

**Built**
- A meter in the replay that says which site the attackers' positions point to, every 5 seconds from 0 to 60.
- `cloudvision site-meter`, which tests the meter on every map and switches it on only where it beats counting players.

**Decided by the team**
- The feature is important. The landing estimates (#24) take its place as the first to drop.

**What the agent's own checks found**
- One way of splitting the matches is not enough: Pearl passed with one split and failed with five others. A value is now the average over five splits.
- In 19 of 30,750 checked moments, deleting later data changed the inputs. A few recordings are not in time order, and the search for the last position tripped over them. After the fix it is 0 of 30,750.
- The two extra plants of an earlier recount were undone when matches were rolled back.
