## 1. Ability catalog

- [x] 1.1 Have someone who plays VALORANT review `abilities.md`, starting with the ten open questions
- [x] 1.2 Create the catalog file from the reviewed list, plus Blade Storm and Overdrive
- [x] 1.3 Test that every ID in the data is present, and that unknown IDs get a fallback name

## 2. Replay core

- [x] 2.1 Write `stateAt(round, t)` with tests: same picture forward and back, dead players, old positions, no position yet
- [x] 2.2 Add the shared clock: match, round, time, speed, selection
- [x] 2.3 Keep the address and the clock in step, including back and reload

## 3. Map and players

- [x] 3.1 Show Riot's minimap at the right place, and our own drawing (outline, height shading, ledges, boxes, sites) where there is none
- [x] 3.2 Draw players with team shape, color, letter, fading and death marks
- [x] 3.3 Draw utility marks with type, letter and aim arrow, and a small card
- [x] 3.4 Draw plant, defuse and kills

## 4. Page

- [x] 4.1 Build the match page with map tabs, score and round strip
- [x] 4.2 Add the timer, play controls, speeds, bar and keyboard keys
- [x] 4.3 Add the event list with jumps
- [x] 4.4 Add player and team filters
- [x] 4.5 Show round type, loadout and gear
- [x] 4.6 Add "All together" for any list of rounds
- [x] 4.7 Add round links that every later feature can call: `RoundsLink` or `toRounds(ids, { t, selected })`

## 5. Check

- [x] 5.1 Compare three rounds with the prototype's replay of the same rounds
- [x] 5.2 Watch a full match on Haven, Ascent and Icebox and confirm that dots stay inside the map. Measured twice per second instead: 99.6 to 99.9% are on the map or within 1 m of it, and the rest are on straight lines that cut a corner
- [x] 5.3 Measure 20 rounds together: at least 30 frames per second. Measured 58 to 60 on a laptop, see `design.md`
- [ ] 5.4 Go through the page with only the keyboard, in grayscale and with reduced motion
- [ ] 5.5 Confirm that everything works with the sample matches and no server
