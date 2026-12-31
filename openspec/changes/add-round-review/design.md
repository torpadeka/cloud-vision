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

**The address holds the view:** `#/match/<mapId>/round/<n>?t=21.3&sel=c12`. Back, reload and copy all work, also without a server.

**Ability types** are `smoke`, `damage`, `flash`, `stun`, `recon`, `trap`, `wall`, `move`, `heal`, `ultimate` and `other`. They live in one JSON file in the repo. My suggestion for all 111 is in `abilities.md` in this folder, and a player on the team reviews it first. Alternative: Riot's ability icons, which we avoid. Marks use our own shapes plus the agent's letter.

**Colors** are the prototype's: blue circles for the first team, warm squares for the other, always with the agent's letter.

## Risks / Trade-offs

- [Dots look more exact than the data] → Fading, tooltips and a short note under the map.
- [A straight line can cross a wall] → Accepted for gaps up to 6 seconds, as in the prototype. Longer gaps don't move at all.
- [An ability gets the wrong type] → One file, reviewed once by a player, with tests that all 111 IDs are present.
- [New abilities appear in newer data] → They show a readable name from their ID and the type `other`.
