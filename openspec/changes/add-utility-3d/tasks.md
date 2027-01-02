## 1. Landing labels

- [x] 1.1 Add a landing label to all 111 abilities in the catalog, with the prototype's labels unchanged
- [x] 1.2 Pair damage with throws and compute the area where a throw hurt someone, with tests for several throws at once
- [x] 1.3 Check the time limits marked as guesses on 50 real throws per ability

## 2. 3D view

- [x] 2.1 Load three.js on demand and build the meshes from a map file
- [x] 2.2 Draw floor, paler guessed floor, ledges, boxes, see-through walls and site names
- [x] 2.3 Draw thrower, aim line, other players and landings by label
- [x] 2.4 Add orbit, move, zoom, reset, touch and keyboard
- [x] 2.5 Add the thrower's view with its note
- [x] 2.6 Free memory on close, and reuse the map when the next throw opens

## 3. Connect it to the replay

- [x] 3.1 Open from the map, the event list and lists of casts, at the same moment
- [x] 3.2 Drive 3D from the shared clock, and restore the replay on close
- [x] 3.3 Add the utility card with name, player, time, spot, aim, precision and landing label
- [x] 3.4 Add the fallback for no 3D support and for maps without a 3D shape

## 4. Whole match

- [ ] 4.1 Add the player view with grouped throws
- [ ] 4.2 Add the heatmap in 2D and 3D with filters, counts and click-through
- [ ] 4.3 Add the landing layer with the count of unknown landings

## 5. Check

- [ ] 5.1 Open utility from 20 random moments in five rounds on three maps
- [ ] 5.2 Copy two throws in a custom game and compare the thrower's view, eye height and field of view with a screenshot
- [x] 5.3 Turn off 3D support in the browser and confirm the replay still works
- [x] 5.4 Measure opening time: 2 seconds first, half a second after
- [x] 5.5 Confirm the sample matches show every landing label except "confirmed"
