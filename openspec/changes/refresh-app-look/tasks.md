## 1. Agree

- [ ] 1.1 The team looks at the mockup and agrees to the new look
- [x] 1.2 Draw the missing pages: Lineups, Utility, heatmap, Settings, player plan and the map switch in a match with more than one map, with their empty, loading, error and turned-off states

## 2. Base

- [x] 2.1 Put the new colors, type and spacing in `web/src/styles.css`, in light and dark
- [x] 2.2 Store Mona Sans and its license in the repo, and check that the app loads nothing from the internet
- [x] 2.3 Build the navigation bar and mark the current page. Scouting, Lineups and Utility join it when those pages exist
- [ ] 2.4 Build the shared parts: counts that open rounds, estimates, AI text, "why this is off", empty, loading and error states
- [x] 2.5 Move the match list to the new look without changing what it does
- [ ] 2.6 Extend the made-up matches: a revive, several deaths within a few seconds, a pistol round above 10,000, a round at exactly 10,000 and one just under it, five players too close together to separate, and a match with two maps
- [x] 2.7 Put the Summary's sections in the order from `match-summary`
- [x] 2.8 Download the official minimaps into the output folder, recolor them for light and dark, and check on every map that recorded positions line up. Fall back to our own drawing
- [ ] 2.9 Make the repo check find official map pictures by their content (done with the replay), and make the public demo use our own drawing (the replay already does without a minimap)
- [ ] 2.10 Lay the official picture on the 3D floor, with guessed floor still paler. Keep the plain floor if they don't line up
- [x] 2.11 Draw the Summary's economy as lines, with the gun-round line, the break at halftime and each round's numbers for pointer and keyboard
- [ ] 2.12 Give scrolling panels their own scroll bar and the fade, and check them with wheel, touch and keyboard
- [ ] 2.13 Let long matches scroll sideways in the match list, with the scroll bar, fade and arrow buttons. Add a made-up match with overtime, and check that its rounds also fit on Summary and in the replay

## 3. Replay

- [ ] 3.1 Lay out the map, side panel and playback bar for 1440, 1280 and phone widths
- [ ] 3.2 Build the lifelines and the slim bar, with tests that no name covers a cross in any made-up round, that revives are shown on both bars, and that both can be read with the keyboard only
- [ ] 3.3 Build the Events and Players tabs, with "Show utility" and the loadout bar
- [x] 3.4 Show Scouting on the flat map, with a test that no mark leaves the floor, covers another or moves more than 4 m, and that a crowd without room becomes a group

## 4. Check

- [ ] 4.1 Go from the match list to a key round's moment with mouse and with keyboard only
- [ ] 4.2 Check every page in light, dark and grayscale at 1440, 1280 and 390 wide
- [ ] 4.3 Done when a coach can start the app without GRID data, open a made-up match, see which rounds to watch and reach the moment of one of them, and every scenario in this change passes
