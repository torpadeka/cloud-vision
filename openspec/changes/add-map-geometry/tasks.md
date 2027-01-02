## 1. Positions

- [x] 1.1 Extract caster frames per map from the ability files, with game, position and velocity
- [x] 1.2 Extract every living player's 2D positions per map from the imported games
- [x] 1.3 Compare older and newer games per map, and report height changes above 50 cm and areas that come or go
- [x] 1.4 Build one file per version of a rebuilt map, and give each match the right one

## 2. Shape

- [x] 2.1 Build floor levels on 50 cm squares, with tests for ramp, ledge, crouch, box and two floors
- [x] 2.2 Build the outline from both position sources and drop small islands
- [x] 2.3 Fill gaps from the nearest measured square and mark them as guessed
- [x] 2.4 Straighten the outline and fit boxes to rectangles, within the 50 cm limit
- [x] 2.5 Add the floor height lookup, including two floors and positions just outside
- [x] 2.6 Write the map file and the `build-map` command for one map or all

## 3. Areas

- [x] 3.1 Group plants into sites and label them, with a one-time manual label as fallback
- [x] 3.2 Port Haven's hand-drawn areas exactly from section 14.5
- [x] 3.3 Compute walking distance to each site
- [x] 3.4 Learn attacker areas, and use the nearest site on foot for defenders
- [x] 3.5 Download place names to the output folder and name positions by walking distance

## 4. Tests on unseen games

- [x] 4.1 Add the 80/20 height test and store its result in the map file
- [x] 4.2 Add the 70/30 area test and store its result in the map file
- [x] 4.3 Switch 3D, plans and tips on or off per map from those results

## 5. Check

- [x] 5.1 Build all 12 maps and confirm at least 90% on measured floor and 93% within 30 cm on each
- [x] 5.2 Confirm the Haven lost rounds by plant match section 14.6
- [ ] 5.3 Render all 12 maps to pictures and have someone who plays them look for mistakes (the pictures are ready with `map-pictures`, nobody has looked yet)
- [x] 5.4 Build the made-up map and confirm its ramp, box and upper floor
- [x] 5.5 Decide if map shapes may be public, and note it in `design.md` (decided on 1 January 2027: yes, without asking the organizers)
