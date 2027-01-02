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

## 31 December 2026: utility on the map and the event list (issue #7)

**Tools:** Claude Code in Orca. Claude Agent (Claude Opus 5.6) wrote the code and looked at a made-up and a real match in a browser.

**Built**
- The ability list with the types the team confirmed, in one file that the importer and the page both read.
- A sign for every use of utility where the player stood, with our own shapes, and a card that says "thrown from here".
- The event list. A click goes to the exact moment, and a kill marks both players.

**Decided by the team**
- Riot's ability icons are shown too. The first version had only our own shapes.

**What the agent's own checks found**
- The 111 abilities in the list are exactly the ones in all ability files, with the same agents.
- Some kills happen at exactly the same time, so the app remembers which one was clicked.
- Some utility is used minutes before the bar starts. A click in the list still goes to its exact moment.

## 31 December 2026: browse rounds and share a moment (issue #6)

**Tools:** Claude Code (Claude Opus 5.6, with Claude Sonnet for the first version of the code) in Orca. The result was checked in a real browser with made-up and real matches.

**Built**
- A strip of all rounds with the score, the winners and how each round ended, on the match page and above the map in the replay.
- A filter for one player or one team, with round type, loadout and the weapon each player held.
- An address that keeps match, round, time and filter, for going back, reloading and sharing.
- A menu in the replay to switch between the maps of a match.

**Decided or corrected by a person**
- The first version showed too much at once. The strip now looks like the ones players know from match trackers, and the player list has one line per player.

**What the agent's own checks found**
- In 3 real maps, a player and a team have the same ID. The address therefore says which of the two it means.
- With five maps, the first version of the map tabs pushed the clock into the notes. They are a menu now, as in the approved design.

## 31 December 2026: the new look on every page (issue #40)

**Tools:** Claude Code (Claude Opus 5.6) in Orca. Every page was compared with the approved mockups in a real browser.

**Built**
- One navigation bar on every page, with Summary and Replay while a match is open.
- The match page, match list and settings in the approved colors and type, in light and dark.
- Mona Sans is stored with the app, so it looks the same on every computer and without internet.

**Decided by a person**
- The redesign has its own pull request, apart from the round strip and the filter.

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

## 1 January 2027: a closer look at the map (issues #5 and #7)

**Tools:** Claude Code (Claude Opus 5.6) in Orca. The notes were left on the running app in Gui.

**Built**
- Zooming into the replay's map with the wheel, a pinch, buttons or keys, and dragging it.
- Smaller dots, signs and ability icons. The sign for recon went from 52 to 36 pixels wide.

**Decided by a person**
- The signs were too big, the recon eye most of all, and a crowded B needs a closer look because more utility will come.
- After a look at the zoom on a phone it still felt too crowded. Each ability now has one sign instead of a shape, a letter and an icon, and signs step aside for each other.

## 1 January 2027: compare rounds (issue #8)

**Tools:** Codex for implementation and tests. Playwright drove Chrome with six locally imported GRID matches.

**Built**
- An All together overlay and One round preview with one timer and the same map position rule as the replay.
- A link generator for counts, a summary link, and round links that open at the shared time.
- A benchmark of 20 rounds on Haven, Ascent and Icebox. The full-map views kept all 200 markers in frame and each browser run was above 30 updates per second.

## 1 January 2027: go through a list of rounds (after issue #8)

**Tools:** Claude Code (Claude Opus 5.6). Checked in Chrome with real matches.

Two of us had built issue #8 at the same time. The team kept the version above, and this adds what only the other one had.

**Built**
- Next and previous go through the list a round was opened from, also across matches.
- A choice of one team or player for all rounds of a comparison.
- Links to the rounds where one team attacks.

**What the agent's own checks found**
- One match that is missing on a computer stopped the whole list from opening. Now the other rounds are shown, with a count of what is missing.

## 1 January 2027: rounds to watch (issue #15)

**Tools:** Claude Code (Claude Opus 5.6). Tested on all 1,983 imported games.

**Built**
- The chance to win after every kill, plant and defuse, and what each of them changed.
- "Rounds to watch" on the page of a match, with one line for each round.
- `cloudvision win-chance`, which tests the chance on every map and hides the list where it fails.

**What the agent's own checks found**
- The limit of 0.145 includes moments after the last kill, when the result is certain. The chance gets 0.131 that way, and 0.146 on rounds that were still open. Both numbers are saved.
- Learning only from kills and plants, the chance was wrong while the clock ran: it gave dead attackers 72% late after a plant, and they won 47%. It now learns from the clock too.
- 48 made-up games were too few to pass the test, so 300 more are played in the background.

## 1 January 2027: what each player did (issue #16)

**Tools:** Claude Code (Claude Opus 5.6). Counted on all 1,983 imported games.

**Built**
- A table of players on the page of a match: round swing, opening duels, trades and clutches. Every number opens its rounds.

**What the agent's own checks found**
- In 274 cases a dead player's own fire killed their killer within 5 seconds. That is no trade, because no teammate did it.
- 2,062 kills happened after their round was decided. They count for nothing.

## 1 January 2027: what each team kept doing (issue #13)

**Tools:** Claude Code (Claude Opus 5.6). Counted on all 1,983 imported games.

**Built**
- The plan of both teams in every round, with how often they used it and won. Every count opens its rounds.
- All ten Haven counts of the six FlyQuest Red games match the prototype, now as a test.

**What the agent's own checks found**
- The made-up map had no plans, because its 8 matches are too few for the area test. It is now tested on 40 other made-up matches, with the same limits as real maps.
- In a single match, 68% of a team's plans come up only once or twice. The page marks them.

## 1 January 2027: most used utility (issue #14)

**Tools:** Claude Code (Claude Opus 5.6). Counted on all 1,983 imported games.

**Built**
- What utility each team used most: who, from where, when, and in how many rounds. Every throw opens in the replay.
- Utility damage per player, apart from weapons.

**What the agent's own checks found**
- All 1,327,275 uses of utility before the rounds were decided are counted, and so is all ability damage.
- Most rows came up in only one or two rounds, so the page shows the first five.

## 1 January 2027: the match summary (issue #20)

**Tools:** Claude Code (Claude Opus 5.6).

**Built**
- How many rounds ahead each team was, above the round signs, and the economy of both teams.
- Links on the rounds with missing data.
- `uv run cloudvision save-demo`, which saves the app with the made-up matches as plain files.

**What the agent's own checks found**
- Opened every link on the page of one real and one made-up match in Chrome, 1,829 in total. Each one led to the right rounds and time.
- All 8 made-up matches read the same from plain files as from the app.
- Pictures showed two mistakes that the tests missed: the bars had no width in new versions of Chrome, and the chart's drawing covered its links. Both are fixed.

## 1 January 2027: the Operator (issue #17, without 3D)

**Tools:** Claude Code (Claude Opus 5.6). Counted on all 1,983 imported games.

**Built**
- Who started rounds with an Operator, how those ended, their opening duels, and what the others had.
- A map of where they held it, at 10 seconds and at each Operator kill.

**What the agent's own checks found**
- A second count with separate code gave the same numbers for all 1,983 games.
- The spots in 3D wait for the 3D view (#9).

## 1 January 2027 — open a throw in 3D (issue #9)

**Built with Codex**

- Click a utility sign, event or throw in the match summary to see the throw beside the replay. The card stays available if 3D cannot start.
- GRID supplies the spot and direction. The camera uses an approximate eye height of 1.55 m and a horizontal field of view of 103°. Both still need a comparison in a custom game.

**Checks with Playwright and headless Chrome**

- Opened 20 throws across five rounds of Foundry at 1280 × 800 on the production build. From click through the first paint after the camera controls appeared, the first took 307 ms. The next 19 took 66–115 ms with a median of 84 ms. Chrome fetched the map once and released the WebGL context on all 20 closes.
- Tried the mouse, keyboard and simulated touch, scrubbed the shared clock and closed at the new moment. With WebGL disabled, the card explained why and playback still worked.
- Haven, Ascent and Icebox each had only two local matches. All three showed the map check's reason for using 2D.
- After review, checked seven widths in Chrome from 390 to 1440 px. A long event list had squeezed the flat map to 8 px at tablet widths. It now scrolls within its own space. Moving from a cast to a kill kept the cast and updated the replay time.

## 1 January 2027: map files for the site (issue #52)

**Tools:** Claude Code (Claude Opus 5.6).

**Built**
- `collect-maps`, which gathers the real maps for the site and says how large they are, and `check-site`, which checks a whole folder before it goes online.
- The check before a commit now uses the same rules for maps: known fields only, instead of a list of forbidden ones.
- The replay says when the site meter is not there.

**What the agent's own checks found**
- The drawings held Riot's place names, which our own rules keep off the site. They are now left out.
- Summit comes from 3 matches, so it stays on the PC.
- Pictures showed a replay without player marks: a style of the economy chart also moved them. It is fixed.

## 1 January 2027: putting the demo online (issue #35, nothing published yet)

**Tools:** Claude Code (Claude Opus 5.6).

**Built**
- A GitHub Actions workflow that makes the demo, searches the finished files and publishes them from `main`. It needs a Vercel project and its token before it publishes anything.
- `find-real-names`, which stops a folder with real teams, players or match IDs.
- The licenses of React, Zustand and the font are now part of the built app.

**What the agent's own checks found**
- 61 real matches that were relabelled as made up were all found by their names and IDs, and nothing was found in the demo.
- Opened all 8 matches and their replays in Chrome from plain files. Each says that it is made up, and nothing was loaded from another site.
- The font's license was missing from the built app.

## 1 January 2027: repeated lineups (issue #22, without 3D)

**Tools:** Claude Code (Claude Opus 5.6).

**Built**
- The Lineups page: which throws a team repeats over the games a coach chooses, sorted by what to do about them, on the map, round by round and as a table.
- The games can be chosen. Games that were never opened are imported first.

**What the agent's own checks found**
- The six FlyQuest Red games on Haven give the 81 lineups of the prototype, 38 on defense and 43 on attack.
- A second count with separate code gave the same lineups, labels and table for five teams on Haven, Lotus, Ascent and the made-up map.
- Ten lineups on Lotus and Ascent were opened in Chrome. Their links led to the right rounds, and the throw was on the map at that moment.
- Pictures showed that spots in the same place hid each other, although they aim in different directions. Each now has its own aim line.
- The first run on `main` in GitHub Actions failed, because one test needed more than the default 5 seconds there. All tests now have 30.
- On a phone the bar cut off the open page. The first fix passed its test but not Chrome, because our font loads later and is wider. Now the bar measures again when the font is there.

## 1 January 2027: early signs of a plan (issue #23)

**Tools:** Claude Code (Claude Opus 5.6).

**Built**
- A table on the Lineups page with the team's plans in gun rounds, and up to three lineups that often came with each.

**What the agent's own checks found**
- Both examples of the prototype came out: 10 of 13 and 8 of 9.
- In 4 of those 13 rounds the smoke came after the plan was already read. The rule doesn't look at that, so the page says it next to the count.
- A second count with separate code gave the same plans and signs for seven teams on six maps.
- A click on a sign scrolled the map under the bar, and on a phone out of view. The first check in Chrome missed it, because it clicked from the top of the page.

## 1 January 2027: how a plan was beaten (issue #27)

**Tools:** Claude Code (Claude Opus 5.6).

**Built**
- A panel for every named plan: the rounds in which it was beaten, what the other team did in them, how they ended, and which to watch. It opens from the summary, the Lineups page and the replay.

**What the agent's own checks found**
- A second count with separate code gave the same source, counts and rounds for all 385 plans of ten Haven matches. 24 more on Lotus and Ascent were checked round by round.
- Reading the sentences showed two that said too much. "Usually 13 s into the round" was only a median, and "set up near A" sounded as if we knew where the utility landed.
- The first picture in Chrome showed half a panel, because another part of the page already used the same style name. All tests had passed.
- In the replay the new box first ran under the time bar, and on a small laptop it hid players. It now starts folded there.
- A last read found a sentence that contradicted itself: "Only 10 beaten rounds, a count needs at least 6". This team and the others are never added up, and now the panel says so.

## 1 January 2027: general rules (issue #28)

**Tools:** Claude Code (Claude Opus 5.6).

**Built**
- A test over all matches that looks for things that help against a plan for every team, and a place in the panel for those that pass.

**What the agent's own checks found**
- Nothing passed. The one rule from the first test, two or more defenders near the site, can't be told from chance in newer matches. The design and the spec promised it, so both were corrected.
- An Operator on defense looked like a rule at first. Among rounds with similar money, nothing was left of it.
- One of 21 things still passed, but only just. Shuffled wins let one through in about one of three runs, so the test now asks for proof that is strong enough for all 21 together.
- To make sure that the test can find something, it was run on the first kill, which passed clearly.
- A recount with separate code gave the same numbers.

## 1 January 2027: scouting an opponent (issue #30)

**Tools:** Claude Code (Claude Opus 5.6).

**Built**
- A Scouting page for any team on any map: their plans on the map and next to the same plans of the teams they faced, what followed, early signs, lineups, utility and the Operator.

**What the agent's own checks found**
- FlyQuest Red on Haven has the numbers of the prototype. A recount with separate code gave the same 147,538 facts in 342 reports on 15 maps.
- Every number in four more reports, on Lotus, Ascent, Haven and Bind, was clicked in Chrome. All 939 links opened the right rounds.
- Marks were supposed to stay on the map's floor, and the tests passed. But the real maps have no drawing of their own here, so on them nothing was checked. The floor now comes from the map file.
- A last read before merging found that plants without a recorded position, 1.8% of all, were counted as "No plant". The recount had made the same mistake, so it had agreed.
- In 16 of 52 real reports two players had the same letter. The rule came from the replay, where a team has five players and not ten.

## 1 January 2027: counter tips (issue #29)

**Tools:** Codex, Chrome and a simulated AI service.

**Built**
- The panel gives a coach a cue, compares what happened in losses and wins, and links each drill to the rounds it copies. The AI can change the opening words. The app owns the facts and links.

**What the checks found**
- The checks rejected 25 deliberately bad answers. A second valid line for the same fact could replace the first. The first now stays.
- On Foundry, 132 tips contained 264 drills. A separate check of all 528 drill links found the matching action by the winning team in each round.
- In Chrome the links stayed the same after writing, and a practice link opened the replay at 10 seconds.
- The earlier Haven, Lotus and Ascent review under #27 covered the evidence. Checking the new wording on those maps and collecting player feedback on five sample tips are still open.
- After review, checked the first cast of all 104 lineup examples on Foundry. Of these, 64 were before the barriers dropped. Each link now starts one second before its cast. Of 264 comparisons, 68 say “just as common when it worked”.

**2 January 2027 follow-up**
- Read [ten tips on Haven, Lotus and Ascent](../openspec/changes/add-counter-tips/review.md) against the rounds and recorded feedback from a VALORANT player on five examples.
- A player found the short counts unclear. Each comparison now says which side lost and won. The practice section names the side to play.
- A lineup and a drill both named the same area. The AI check thought only the lineup could name it. After giving each fact its own place, all 60 lines passed the check. Changing a site still fails.

## 1 January 2027: lost rounds and what changed (issue #31)

**Tools:** Claude Code (Claude Opus 5.6).

**Built**
- Two more parts of the scouting report: lost rounds by plant site, and every habit game by game, with a mark for what is gone or new in the latest game.

**What the agent's own checks found**
- FlyQuest Red on Haven has the numbers of the prototype, and Viper's smoke from C Link is marked as gone. A recount with separate code gave the same 30,050 facts in 124 reports on 12 maps.
- It also found a second habit that is gone and that nobody had written down: edith started with the Operator on defense in all five earlier games and never in the latest.
- The importer's constant for a full loadout is 10,000, which is the line for a gun round. "Both full buy" means 20,000, so it has its own number.
- A lineup needs two games, so nothing in the latest game alone could ever be new. What is left of that game is now searched for itself. In 198 reports, 61 of 383 things that looked new were almost the same as something earlier, so those are left out.
- Of 42 lineups that were gone, 22 were back in the next game. The page says that one game can't show if something is a new plan or a one-off.

## 1 January 2027: a one-page player plan (issue #33)

**Tools:** Claude Code (Claude Opus 5.6, Claude Sonnet 5.6).

**Built**
- A page for the players in the scouting report, with lines made by code, an AI draft for each part, the coach's own plan, copying and printing on one A4 page.

**What the agent's own checks found**
- The plan of FlyQuest Red on Haven was printed from Chrome to one A4 page, with and without an AI draft. All 12 links opened as many rounds as their line says.
- The AI was a stand-in on the same PC that invented a number and cut off its answers. The number was removed, the cut-off draft was not used, and no request held the coach's text. No real model has written a draft yet.
- The existing check let two true numbers of one fact swap places. The plan now makes the AI repeat such phrases word for word.
- A picture showed a link and the AI mark without a space between them. All tests had passed.
- No player has read the printed page yet.

## 1 January 2027: similar rounds of other teams (issue #32)

**Tools:** Claude Code (Claude Opus 5.6, with Claude Sonnet 5.6 for the first version of the code).

**Built**
- A panel with the closest rounds of other teams, for a plan in the scouting report and for a gun round in the replay. A command tests each map first.

**What the agent's own checks found**
- On Haven the 15 closest rounds agree on the site in 59.5% of 4,926 rounds, against 43.1%. Separate code gave the same numbers on 13 maps.
- A recount that tries all 120 ways to pair the players, on six maps, agreed in 14,179 facts. At first 108 were different, because it didn't round positions to whole centimeters as the app does.
- Abyss passes the test by one round. Leaving out only the same match, as the prototype did, would switch it off.
- The first answer of a newly started server took 0.1 seconds, and the slowest of all 0.3.
- Pictures showed that the button's text took two lines in the replay and pushed players out of view. It is shorter there now.

## 2 January 2027: one command that checks the entry (issue #37)

**Tools:** Claude Code (Claude Opus 5.6).

**Built**
- `uv run cloudvision check-submission`: every file, the whole git history, license, README, shared PyCharm files, all tests and the demo with its searches. Then the list of what a person has to check.

**What the agent's own checks found**
- The history is clean. A count with another method confirmed that all 1,196 versions of files in 126 commits were looked at. Test data that was added to a copy and deleted again was found.
- The shared PyCharm files named a folder on one of our PCs. They now name the interpreter `uv (cloudvision)`. Everyone may have to pick the interpreter once.
- The README still lacks screenshots, the steps for the GRID data, limits and credits, and `docs/method.md` doesn't exist. The command says so until #38 is done.

## 2 January 2027: the first screen of the demo (issue #36)

**Tools:** Claude Code (Claude Opus 5.6).

**Built**
- "Start here": what the app is, that all matches are made up, and four links that open a round, a throw in 3D, a summary and a tip at the right moment. A tip has its own address now.

**What the agent's own checks found**
- In Chrome, all four links opened at their moment within half a second, going back led to the start, and the page asked no other website for anything.
- The first tip it picked was for a defense called "2-3", which says nothing to a newcomer. Attack plans come first now.
- The demo is still on the made-up map. A trial on Haven showed that the generator's defenders can't hold three sites: attackers won 132 of 173 rounds.
- Nobody outside the team has tried the demo yet.

**What Cavinee's review found**
- The card of the round showed a chance of 5% without saying how many rounds it comes from, and called its moment the biggest change, which it wasn't.
- Closing the tip left it in the address, so it opened again on the way back.
- A first screen with a missing link could have been published. `save-demo` now ends with an error.

## 2 January 2027: tips no longer suggest what helped the plan (issue #95)

**Tools:** Claude Code (Claude Opus 5.6).

**Built**
- An idea to try has to be at least as common in the rounds where the plan was beaten. Otherwise only its counts are shown. A tip without any idea says so.

**What the agent's own checks found**
- On 36 real matches from Haven, Lotus and Ascent, 12 to 14% of the ideas were clearly more common when the plan worked. The counts next to them were right, so checks that only compared numbers had passed.
- After the fix, a recount from the printed lines found none in 2,317 ideas. 129 of 1,576 tips have no idea left.

## 2 January 2027: the demo's matches on Haven (issue #36)

**Tools:** Claude Code (Claude Opus 5.6).

**Built**
- `save-demo --map haven` plays the made-up matches on the real Haven, from the map in our release. GitHub Actions makes the demo this way. The app on a PC keeps our own map for them.

**What the agent's own checks found**
- In small samples the matches looked balanced. In all 988 rounds of the first complete demo, attackers still won 63%, so the samples got larger.
- That demo also had no site meter. All attackers walked to their site together from the start, so counting the nearest players was right in all 889 rounds and the meter couldn't do better. Now they sometimes spread out or feint, and the meter passes its test again.
- In 1,258 rounds of 60 real matches on Haven, attackers won 50.6% and planted in 67%. In the final 1,033 made-up rounds it is 56.0% and 79%.
- The matches on our own map came out the same as before, byte for byte, in the one that was compared.
- In Chrome, all four links of "Start here" opened at their moment, without page errors or requests to other websites.

**What Cavinee's review found**
- Defenders chose a site 4 seconds into most rounds, often the wrong one, and never changed their mind. The balance had looked right, and no test looked at where defenders stood. Now they count attackers by the way on foot and turn around when they were wrong, and a test checks it.

## 2 January 2027: what is known about every landing (issue #11)

**Tools:** Claude Code (Claude Opus 5.6).

**Built**
- One landing label for every throw, in its card and in the event list. A throw that hurt someone gets a soft area around the victims. The 3D view lays the same area on the floor, on the level where the victim stood.

**What the agent's own checks found**
- The time limits were checked on every real throw with a certain cause, 292 to 3,982 per ability. Nine of ten guesses held. Razorvine can wait for most of a round, so its limit went from 90 to 180 seconds.
- Pairing each hit for itself, as the prototype did, said of 140 Nanoswarms that they hurt someone, only because a victim ran from one aim toward another. Hits without a break now belong to one throw.
- A second agent read the code and ran it over all real matches. It found damage credited to a shock bolt 0.02 seconds after it was thrown, and one area halfway between two victims 67 m apart. Both are fixed and covered by tests.
- A teammate's review found that a second throw at the same spot could say that it hurt nobody, because its damage was taken for somebody coming back into the first one, even long after that one was over. That was wrong for 54 throws in all real matches, and is fixed. Now all 24,623 areas there have a victim inside.
- Nanoswarm keeps the prototype's 90 seconds, which loses 1.8% of the certain throws. They stay "not known yet".

## 2 January 2027: confirm a landing by hand (issue #25)

**Tools:** Claude Code (Claude Opus 5.6, with Claude Sonnet for the first version of the code).

**Built**
- On the Lineups page, somebody who copied a lineup in a custom game marks where it landed, with a note and a date. Every throw within the lineup's limits then shows it, in every match, on the flat map and in 3D. It can be changed and removed.
- The landings are saved outside the project. The demo leaves them out, and both checks before publishing refuse them.

**What the agent's own checks found**
- The stance that the page shows misses at least one throw of its own lineup in 393 of 1,424 real lineups. So a landing is saved for the throw that the lineup was grouped around.
- For 128 real lineups, a second count with other code agreed on every throw: 1,922 confirmed, 1,224 of them by other players. After removing each landing, every label was the same as before.
- In the browser, the first pin in 3D was too small to find. It is larger now.
- A second agent read the code. A lineup close to a confirmed one said "confirmed" although some of its throws weren't, and couldn't get a landing of its own. Now the page says how many throws are covered, and it can. Damage of somebody who came back could also be listed at the wrong one of two mollies.

**Still open**
- Nobody has confirmed a real landing in a custom game yet. The task asks for two, starting with Viper's smokes from C Link and C Lobby.

## 2 January 2027: AI text for the demo (issue #36)

**Tools:** Claude Code (Claude Opus 5.6).

**Built**
- 122 AI lines for the short tips and player plans of the made-up matches, saved in the repo and marked as written by AI. The demo asks no AI service.

**What the agent's own checks found**
- Five lines were 4 characters too long for the app's own rule and were dropped, while the command said that all 122 fit. They are shorter now, and the command counts only lines that are really on a page.
- A separate check of the finished files found the same numbers in every line and its counted sentence.
- None of us has read the lines yet.

**What the reviews by Cavinee and Sstvnnn found**
- Five lines said "they had" right after one player's name, although the whole team was meant. They say "the team" now.
- A printed or copied plan didn't say that AI wrote some of its lines. Each such part says so now.

## 2 January 2027: lineups open in 3D (issue #22)

**Tools:** Claude Code (Claude Opus 5.6).

**Built**
- A round on the Lineups page opens the throw in the replay and in 3D beside it. Before, only the replay opened.

**What the agent's own checks found**
- On real matches, all 4,547 links lead to the right throw. In Chrome, 8 of 8 opened in 3D.

**What Cavinee's review found**
- All 11,294 lineup throws of the finished demo belong to the right player, ability and time.

## 3 January 2027: README and method (issue #38)

**Tools:** Claude Code (Claude Opus 5.6).

**Built**
- A README that takes a stranger from an empty folder to the running app, with pictures, limits and credits.
- `docs/method.md`, with the test results and weak spots of every part.

**What the agent's own checks found**
- The site meter and similar rounds were computed again on all 1,983 real matches. All 28 rows are the same as in the design files.
- The design said that the win chance is within 4.1 points on any single map. The two versions of Abyss are off by 7.2 and 6.6.
- Following the README from an empty folder worked, on the same PC and with GRID data that was already there.

**Still open**
- Nobody has followed the README on another PC yet.
