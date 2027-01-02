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

**Lineups are counted in Python when the page asks** (#22). The page sends the team and the games, and the server reads the imported files. Six games take 0.03 seconds, and the largest set of 21 takes 0.2. Nothing is saved, so the counts never get old. Alternative: count in the browser, which would need the same rule in two languages, because early signs, tips and the scouting report use it too.

**The demo has a file for every choice of games**, because it has no server: 44 files with 1.4 MB for four teams with four games each. The name holds the team and the games, and both searches before publishing check it.

**A throw after the round was decided doesn't count**, like in the utility of a match. For the report set this changes nothing.

**What the check against section 14.6 showed**: 81 lineups, 38 on defense and 43 on attack, 57 of 76 and 47 of 76, all on the first try. The six landing label counts belong to the landing estimates (#24).

**Two methods must agree before a landing is shown.** Similar throws are within 2.5 m and 7 degrees, from any team. The model is a `HistGradientBoostingRegressor` with absolute error, one for the distance along the aim and one for the distance to the side. Its inputs are position, aim, aim height, and the distance along the aim to the first and second wall. Train one pair per map and ability, because walls differ. Alternatives: a physics simulation (no wall heights, no bounce rules) and one model for all maps.

**Which label wins for a single throw:** confirmed, then "it hurt someone here", then an estimate from similar throws, then the ability's own label.

**A lineup's label follows section 14.5.** Damage from one throw is shown on that throw only. Otherwise the label counts would no longer match the prototype.

**Confirmed landings are one JSON file** with map, ability, stance, aim, landing point, note and date. A confirmation applies to every throw within the lineup limits, in any match. It can be changed or removed.

- *Whose stance is saved.* A group is every throw within the limits of one throw, and that one is saved. The stance on the page is another throw, the one closest to all others. In 60 sets of a team and a map, 393 of 1,424 lineups have a throw outside the limits around it, so those would have been confirmed only in part.
- *Several that fit.* The nearest one counts, with distance and aim each measured against its limit.
- *A landing from a lineup close by*, or from another choice of games, can cover only some throws of a lineup. The page then counts them, and the lineup can get its own.
- *Only the server compares throws with them*, so the limits stay in one language. The page gets the label.
- *The map file counts, not the map's name.* A rebuilt map has other walls, so its older version keeps its own.
- *Not for abilities placed on a map screen.* Their stance says nothing about where they land.
- *Not in the demo.* Nobody can copy a made-up match in a custom game, and the notes are personal. `save-demo` leaves them out, and the check before publishing refuses them.
- *In 3D*, the mark lies on the floor closest to the thrower's height, because it was set on a flat map. Where there are several floors, the card says so.

**Early signs need the plan and the lineup from the same game set.** They count gun rounds only, as in the prototype.

**What the check of early signs showed** (#23): both examples came out at once, 10 of 13 and 8 of 9. Two things the rule doesn't see are on the page instead:
- *Late throws.* The rule uses a lineup's usual time. In 4 of Viper's 13 rounds the smoke came after 10 seconds, after the moment that decides the plan. Over 70 random sets of a team and a map, 25 of 247 signs have such rounds, and 9 would not pass without them. The rule stays as written, and each sign says in how many rounds it came too late.
- *Usual plans.* If a team plays one setup in most rounds, almost every lineup is a sign for it. The plan's own count stands next to its signs, and the text below says to compare them.

**Which three signs show:** those that the plan followed most often, then those with fewer misses. Sorting by percentage would put 4 of 4 above 10 of 13.

**Signs are on the Lineups page**, under the map, because they need the same games as the lineups. The plans on a match's own page count that match only, so they link there. The scouting report (#30) can use the same data.

## Risks / Trade-offs

- [The count is not 81 at first] → Compare per player and ability with the prototype's own output. Likely causes are the order of casts and rough recordings.
- [Our outline makes the landing test worse] → An ability is switched off on a map when its typical miss is above 5 m.
- [Smaller maps have few damage examples] → Their mollies stay "not known yet". That is correct, not a bug.
- [Someone confirms the wrong spot] → The card shows the note and date, and the entry can be removed.
- [An early sign from 5 rounds looks certain] → The count is always next to it, like "4 of 5 times".
