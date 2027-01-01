## Context

The prototype has a working replay for one team on Haven. Its behavior is the reference: SVG dots, a timer, speeds, "All together", "One round" and player chips. It uses Riot's Haven minimap, which we don't ship. The app now loads it on the user's own computer.

Measured on 40 Haven games: a living player's recorded position changes about every 1.7 seconds (middle value). Three quarters of the gaps are under 3.5 seconds, and 1 in 10 is above 7.

## Goals / Non-Goals

**Goals:**
- Same time, same picture, no matter how you got there.
- A coach finds the deciding moment of a round in a few clicks.
- Works with the keyboard and doesn't rely on color alone.

**Non-Goals:**
- Smooth, video-like movement. The data doesn't support it, and it would look more exact than it is.
- Editing or drawing on the map.

## Decisions

**The picture is a pure function of time.** `stateAt(round, t)` returns everything on screen. Playing, dragging the bar and jumping all call it. Alternative: step an animation forward, which drifts and breaks when going back.

**One shared clock.** Match, round, time, speed and selection live in one small store. The 2D replay, the event list and the 3D view all read it, so they can't disagree. Use Zustand, a very small library the 3D view can read outside React. Alternative: React context, which redraws too much on every tick.

**SVG for the map and players.** 10 players and a few dozen marks per round are easy for SVG, and every mark can be focused and clicked. "All together" can reach several hundred dots, which the prototype already handles. Alternative: canvas, which needs its own click and keyboard handling. Switch only the stacked dots to canvas if they drop below 30 frames per second.

**Riot's minimap behind the players, our own drawing as the backup.** Decided on 31 December 2026. Players know the minimap, and its walls and crates are exact. `maps/minimaps.py` loads each image from valorant-api.com, together with the numbers that place it. Our drawing from `add-map-geometry` is used without internet, for made-up maps, and if we may not show the images.

- It fits: at least 99.6% of the floor we measured lies on the image, on 12 of 13 maps. The older version of Abyss has no minimap, so it uses our own drawing. Corrode has 95.9%, because the image probably shows another version of the map.
- It has no heights, so 3D keeps using our measured maps.
- Riot's pages don't agree on whether this is allowed. Its [VALORANT developer page](https://developer.riotgames.com/docs/valorant) offers a "free to use" set of assets, which holds minimaps for 10 of our 13 maps (not Abyss, Corrode and Summit). Its [legal page](https://www.riotgames.com/en/legal) says not to use maps in a "game or app". OP.GG shows minimaps in its public 2D replay with a notice that Riot doesn't endorse it, but we don't know what Riot agreed with them.
- So the images stay in the output folder. They are never in the repo, and nothing public shows them until Riot says yes. `refresh-app-look` has the full rule and the app's colors for them. The app shows Riot's notice wherever it shows a minimap.

Alternative: only our own drawing, which looks unfamiliar and misses small crates.

**Show uncertainty in the dots.** A dot fades when its last recorded position is more than 5 seconds old, and the tooltip says how old it is.

**Our own drawing is a small file per map,** `drawings/<map>.json`, made together with the 3D map (`maps/flat.py`). It holds the clean outline, floor levels, ramps, boxes, ledges, sites and place names, about 5 to 25 KB, and no match content. Drawing it from the 3D map in the browser would take about 5 seconds. Place names come from the public list. Names a little off the floor move onto it, and names more than 10 m off are left out, because the list is wrong there ("Attacker Spawn" on Summit).

**The minimap gets the app's colors.** The page repaints Riot's grays for the light and dark look, so only the two teams are blue and orange. It never loads the image from the internet itself. Only the local server does, when the app starts.

**Players away from the map.** Iso's ultimate puts two players in an arena that GRID records about 500 m away (587 rounds in our matches). The replay leaves them where they were taken. The dot fades after 5 seconds, and if they die, the cross is there too.

**Letters:** the first letter of the agent. About 1 in 5 teams has two agents with the same one, so those get a second letter that tells them apart ("So" and "Sa").

**Timer and bar:** the timer rounds up, so 0:00 only shows when the time is really over, and it stops when the round is decided. The bar starts at most 30 seconds before the barriers drop. Some rounds wait much longer, and nothing happens then.

**The address holds the view:** `#/match/<mapId>/round/<n>?t=21.3&sel=c12`. Back, reload and copy all work, also without a server.

**A list of rounds is in the address too:** `#/rounds/<game>:1,2,7;<game>:3?t=10&sel=t12`. Any feature opens one with the round IDs that facts and reports already hold. A round that was opened from a list has the list behind it, `#/match/<game>/round/7/of/<list>?t=10`, so "next" goes to the next round of the list, and a reload or a copied link keeps it. Alternative: keep the list only in memory, which a reload would lose.

**Rounds together can be from several matches,** because a habit shows across games. They must be on the same `mapFile`. Rounds on another map or version, and rounds that can't be opened, are left out, and the page says how many and why. A team that plays in every match keeps one color, also when one of its rounds is opened. If no team does, the colors stand for attackers and defenders.

**They share the time since the barriers dropped,** not each round's own timer, which changes with the plant. A round leaves the map when it is decided, because where people run after that is not a habit. Utility is not shown, since 20 rounds of it would hide the players.

**SVG is fast enough for the stacked dots,** so no canvas. Measured on 1 January 2027 on a laptop (Core i7-12700H) in Chrome, 1440 by 900 without a visible window, playing real Haven rounds for 6 seconds:

| Rounds | Dots | Frames per second |
| --- | --- | --- |
| 20, ten matches | 200 | 58 to 60 in four runs, three of them with a game running next to it |
| 60, thirty matches | 600 | 52, one run |

With Chrome's processor slowed down 4 times, 20 rounds ran at 20 to 36 frames per second in six runs, depending on what else the laptop was doing. So a much slower computer can drop below 30. Drawing only the dots on a canvas is the next step if that matters.

**Ability types** are `smoke`, `damage`, `flash`, `stun`, `recon`, `trap`, `wall`, `move`, `heal`, `ultimate` and `other`. They live in one JSON file in the repo. My suggestion for all 111 is in `abilities.md` in this folder, and a player on the team reviews it first. Marks use our own shapes plus the agent's letter.

**Riot's ability icons** are shown as well. The team decided this on 31 December 2026, because coaches and players recognize them at once. They come from valorant-api.com like the minimaps, and Cascade, which left the game, from the VALORANT wiki. They stay in the output folder. On the map, the icon lies on the side away from the aim, so nobody takes it for a landing. Alternative: only our own shapes, which say the type but not which ability it was. They remain for new abilities and for where the icons are missing.

**Utility on the map** stays for 5 seconds after the cast. That is our choice and not how long the ability lasts, which the data does not say. The sign is larger than a player's dot, so its shape and arrow show while the player still stands there. The arrow has one fixed length for the same reason.

**A clicked event has its own place in the clock,** next to the chosen player. The time alone is not enough to mark both players: in our matches, 1,132 kills share their exact time with another kill of the same round. About 3% of all casts come more than 30 seconds before the barriers drop. The event list can go there, even though the bar starts later.

**The round strip looks like the one players know** from match trackers: both teams with their score, a sign in the winner's row for how the round ended, and the round numbers below. The signs are our own drawings. Sides and round types are in each round's tooltip, in the table on the match page and, for the open round, next to the players. Alternative: show them in the strip too, tried first and dropped because it was too crowded.

**Colors** are the prototype's: blue circles for the first team, warm squares for the other, always with the agent's letter.

## Risks / Trade-offs

- [Dots look more exact than the data] → Fading, tooltips and a short note under the map.
- [A straight line can cross a wall] → Accepted for gaps up to 6 seconds, as in the prototype. Longer gaps don't move at all.
- [An ability gets the wrong type] → One file, reviewed once by a player, with tests that all 111 IDs are present.
- [New abilities appear in newer data] → They show a readable name from their ID and the type `other`.
