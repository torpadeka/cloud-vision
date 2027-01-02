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

**Compare rounds at one shared time.** A match summary links to all its rounds. Future counts can call toRounds with the exact round IDs and starting time. The same build works with saved files and can import a missing match through the local server. The address keeps the ordered list and time. The overlay requires the same version of a map. Circles and squares represent attack and defense so the shapes stay consistent across different teams. Use One round to preview a round or follow a dot into the normal replay. Positions use the single-round rule, and rounds outside their own start and end are omitted.

**A round keeps the list it was opened with.** Its address has the same `r` entries as the comparison, `#/match/<mapId>/round/<n>?t=10&r=...`, so next, previous, reload and a copied link stay in the list. `toRound` takes it as `list`, written by `writeList`. Alternative: remember the list in memory, which a reload or a copied link would lose.

**Missing rounds don't block the others.** A link from a teammate can name a match that isn't on this computer. Those rounds are left out and counted on the page. Only a different version of the map still stops the comparison, because then the spots don't match.

**Measured with 20 rounds and 200 marks.** Headless Chrome 159 on a Windows 11 laptop with an i7-10750H and 8 GiB RAM. At 1280 ? 800, playback on the app's own drawings updated 130 times per second on Haven, 105 on Ascent, and 125 on Icebox. The 95th-percentile interval was 14 ms or less in each six-second run. These are browser update rates, which can exceed the display refresh rate. On each map, all 200 marks stayed inside the full-map view at 10 seconds and after playback. Two real matches per map supplied the rounds and local drawings. The sparse outlines covered 193 to 198 mark centers at those checks. The remaining marks keep their replay positions. The original prototype was not available in this checkout.

**Riot's minimap behind the players, our own drawing as the backup.** Decided on 31 December 2026. Players know the minimap, and its walls and crates are exact. `maps/minimaps.py` loads each image from valorant-api.com, together with the numbers that place it. Our drawing from `add-map-geometry` is used without internet, for made-up maps, and if we may not show the images.

- It fits: at least 99.6% of the floor we measured lies on the image, on 12 of 13 maps. The older version of Abyss has no minimap, so it uses our own drawing. Corrode has 95.9%, because the image probably shows another version of the map.
- It has no heights, so 3D keeps using our measured maps.
- Riot's pages don't agree on whether this is allowed. Its [VALORANT developer page](https://developer.riotgames.com/docs/valorant) offers a "free to use" set of assets, which holds minimaps for 10 of our 13 maps (not Abyss, Corrode and Summit). Its [legal page](https://www.riotgames.com/en/legal) says not to use maps in a "game or app". OP.GG shows minimaps in its public 2D replay with a notice that Riot doesn't endorse it, but we don't know what Riot agreed with them.
- So the images stay in the output folder. They are never in the repo, and nothing public shows them. `refresh-app-look` has the full rule and the app's colors for them. The app shows Riot's notice wherever it shows a minimap.

Alternative: only our own drawing, which looks unfamiliar and misses small crates.

**Show uncertainty in the dots.** A dot fades when its last recorded position is more than 5 seconds old, and the tooltip says how old it is.

**Our own drawing is a small file per map,** `drawings/<map>.json`, made together with the 3D map (`maps/flat.py`). It holds the clean outline, floor levels, ramps, boxes, ledges, sites and place names, about 5 to 25 KB, and no match content. Drawing it from the 3D map in the browser would take about 5 seconds. Place names come from the public list. Names a little off the floor move onto it, and names more than 10 m off are left out, because the list is wrong there ("Attacker Spawn" on Summit).

**The minimap gets the app's colors.** The page repaints Riot's grays for the light and dark look, so only the two teams are blue and orange. It never loads the image from the internet itself. Only the local server does, when the app starts.

**Players away from the map.** Iso's ultimate puts two players in an arena that GRID records about 500 m away (587 rounds in our matches). The replay leaves them where they were taken. The dot fades after 5 seconds, and if they die, the cross is there too.

**Letters:** the first letter of the agent. About 1 in 5 teams has two agents with the same one, so those get a second letter that tells them apart ("So" and "Sa").

**Timer and bar:** the timer rounds up, so 0:00 only shows when the time is really over, and it stops when the round is decided. The bar starts at most 30 seconds before the barriers drop. Some rounds wait much longer, and nothing happens then.

**The address holds the view:** `#/match/<mapId>/round/<n>?t=21.3&sel=c12`. Back, reload and copy all work, also without a server.

**Ability types** are `smoke`, `damage`, `flash`, `stun`, `recon`, `trap`, `wall`, `move`, `heal`, `ultimate` and `other`. They live in one JSON file in the repo. My suggestion for all 111 is in `abilities.md` in this folder, and a player on the team reviews it first. Marks use our own shapes plus the agent's letter.

**Riot's ability icons** are shown as well. The team decided this on 31 December 2026, because coaches and players recognize them at once. They come from valorant-api.com like the minimaps, and Cascade, which left the game, from the VALORANT wiki. They stay in the output folder. On the map, the icon takes the place of our own sign, and the card says the type and who used it. Alternative: only our own shapes, which say the type but not which ability it was. They remain for new abilities and for where the icons are missing.

**Utility on the map** stays for 5 seconds after the cast. That is our choice and not how long the ability lasts, which the data does not say. Each use has one small sign behind the player, a thin line to a dot where they stood, and an arrow for the aim. The arrow has one fixed length for the same reason. Signs step aside for earlier signs and for where the players stood at that moment, and never to the front, where they could be taken for a landing. A sign never moves while it is there. Alternative: our shape, the agent's letter and Riot's icon together for each use, built first and dropped, because a crowded site could not be read.

**A closer look at the map.** A site with five players and their utility is crowded at any sign size, so the map zooms up to 6 times. Dots and signs keep their size on screen, so zooming moves them apart. The wheel zooms to the pointer, except where the page itself scrolls, such as on a phone. The zoom stays from round to round, because coaches compare the same site, and it is not in the address. Alternative: signs that grow with the map, which would stay just as crowded.

**A clicked event has its own place in the clock,** next to the chosen player. The time alone is not enough to mark both players: in our matches, 1,132 kills share their exact time with another kill of the same round. About 3% of all casts come more than 30 seconds before the barriers drop. The event list can go there, even though the bar starts later.

**The round strip looks like the one players know** from match trackers: both teams with their score, a sign in the winner's row for how the round ended, and the round numbers below. The signs are our own drawings. Sides and round types are in each round's tooltip, in the table on the match page and, for the open round, next to the players. Alternative: show them in the strip too, tried first and dropped because it was too crowded.

**Colors** are the prototype's: blue circles for the first team, warm squares for the other, always with the agent's letter.

## Risks / Trade-offs

- [Dots look more exact than the data] → Fading, tooltips and a short note under the map.
- [A straight line can cross a wall] → Accepted for gaps up to 6 seconds, as in the prototype. Longer gaps don't move at all.
- [An ability gets the wrong type] → One file, reviewed once by a player, with tests that all 111 IDs are present.
- [New abilities appear in newer data] → They show a readable name from their ID and the type `other`.
