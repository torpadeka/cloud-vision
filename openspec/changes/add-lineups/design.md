## Context

The prototype already has exact rules (section 14.5) and expected results (section 14.6). I recounted its rounds, wins and buys, but not yet its lineups or landings.

**The prototype's landing test, on games the model never saw:**
- Typical miss: shock bolt 3.6 m, nanoswarm 3.8 m, snake bite 4.3 m.
- Assuming the same distance every time: 8.2 m, 9.0 m and 7.4 m.

That test measured the distance to walls on Riot's minimap. We use our own outline instead, so the results can move and must be tested again.

## Goals / Non-Goals

**Goals:**
- The same 81 lineups as the prototype for the report set.
- The same rules for every team and map.
- A landing is shown only when there is proof for it.

**Non-Goals:**
- Simulating throws, or guessing landings for abilities that leave no trace in the data.

## Decisions

**Copy the prototype's grouping exactly.** Among the remaining casts, take the one whose matches cover the most rounds, save that group, remove it and repeat. If two are equal, the earlier cast in match order wins, so the result is always the same. The stance shown is the recorded throw closest to all others in its group. Alternative: DBSCAN, which can chain neighboring spots into one big group and would not give the same 81.

**A game set is a team, a map and a list of games.** The default is the open match plus the team's five latest other games on that map. Tips and the scouting report use the same game set.

**Two methods must agree before a landing is shown.** Similar throws are within 2.5 m and 7 degrees, from any team. The model is a `HistGradientBoostingRegressor` with absolute error, one for the distance along the aim and one for the distance to the side. Its inputs are position, aim, aim height, and the distance along the aim to the first and second wall. Train one pair per map and ability, because walls differ. Alternatives: a physics simulation (no wall heights, no bounce rules) and one model for all maps.

**Which label wins for a single throw:** confirmed, then "it hurt someone here", then an estimate from similar throws, then the ability's own label.

**A lineup's label follows section 14.5.** Damage from one throw is shown on that throw only. Otherwise the label counts would no longer match the prototype.

**Confirmed landings are one JSON file** with map, ability, stance, aim, landing point, note and date. A confirmation applies to every throw within the lineup limits, in any match. It can be changed or removed.

**Early signs need the plan and the lineup from the same game set.** They count gun rounds only, as in the prototype.

## Risks / Trade-offs

- [The count is not 81 at first] → Compare per player and ability with the prototype's own output. Likely causes are the order of casts and rough recordings.
- [Our outline makes the landing test worse] → An ability is switched off on a map when its typical miss is above 5 m.
- [Smaller maps have few damage examples] → Their mollies stay "not known yet". That is correct, not a bug.
- [Someone confirms the wrong spot] → The card shows the note and date, and the entry can be removed.
- [An early sign from 5 rounds looks certain] → The count is always next to it, like "4 of 5 times".
