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
