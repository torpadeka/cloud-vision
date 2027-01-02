## Context

The rules are in section 14.5 of the prototype document, and the expected numbers in section 14.6. My recount already matched the lost rounds by plant site.

**Similar rounds in the prototype's test:** the 15 closest attack rounds agree on the plant site 60% of the time. Always guessing the same site gets 43%.

**A team's past games don't predict its next site.** In my test, using a team's own last 150 days was right 31.5% of the time, against 29.6% for the average of all teams. That difference could be luck.

## Goals / Non-Goals

**Goals:**
- The FlyQuest Red report has the same numbers as the prototype.
- A coach goes from choosing an opponent to a printable plan in one sitting.
- The whole report works without AI.

**Non-Goals:**
- Telling a coach what the opponent will do.

## Decisions

**The report uses the game set from `add-lineups`.** The coach can add or remove games, and every number changes with it. Teams are followed by ID.

**"Teams they faced" is the comparison.** It counts the same plan for the opponents in the same games, on the same side, in gun rounds. This shows if a habit is special or just how the map is played.

**A game set starts with the six latest games.** That is the set of `add-lineups` with the latest game as the open one, so lineups, tips and the report agree. For FlyQuest Red on Haven these are the six games of the prototype.

**The report doesn't repeat what other pages count.** Lineups and early signs come from the same file as the Lineups page. `/data/playbooks` adds the rest. Plants use the sites of the map file, and the time is the middle of all times, so the page says "half of them within 20 s". In 513 of 28,317 plants (1.8%) the position is missing. They have a row of their own and never count as "No plant".

**Planted on another site.** For "Group up toward A" and the like, the report counts how often the plant was on another site, out of all plants after that plan, next to the same count of the teams they faced. It is not called a fake, because the data can't show what they wanted. Other plans don't name a site that clearly, so they don't have it.

**Marks on the map.** Positions of one player share a mark if every pair of them is at most 4 m apart. Places where a player stood in only one round are hidden at first, because 17 rounds can have almost 60 marks. The floor comes from the map file, since most real maps have no drawing of their own. Letters come from the players' names and are never the same for two players: with ten players over six games, the rule of the replay gave two of them the same letter in 16 of 52 reports. In 41,146 marks of 52 real reports at three sizes, none covered another, none was more than 4 m away, and 15 stayed where the player stood because the outline has no floor within 4 m.

**Both full buy** means both teams had 20,000 or more in loadout value. This is the rule in the prototype's code. It isn't written in section 14.5. It is not the line for a gun round, which starts at 10,000.

**Lost rounds stand next to all rounds with the same plant.** Many losses on a site can also mean that most plants are there. FlyQuest Red lost 14 of 19 rounds with a plant on A. Every site has a row, also without a loss.

**What changed needs a rule of our own.** The prototype only says "far from the earlier games". The rules:
- *Gone:* seen in every earlier game of the set, and in no round of the latest one.
- *New:* seen in at least 3 rounds of the latest game, and never before.

It needs at least 3 games. The habits are repeated lineups and starting with the Operator. The page says that one game can't show if it's a new plan or a one-off. In a sample of real reports, 22 of 42 lineups that were gone were back in the next game in which the player used that agent.

- *New* can't be a lineup of the Lineups page, because those need two games. It is found among what is left of the latest game, with the same limits for spot and aim.
- *Seen* means by anyone on the team. Without that, a teammate who takes over a lineup would look like one that is gone and one that is new. What is within the limits of any throw of a lineup counts as seen. In 198 reports, 61 of 383 things that looked new were almost the same as something earlier. The other way round, the page says "Almost the same" instead of "Gone".
- A lineup is also gone when its player sat out or played another agent. The page says so next to the mark.

**Similar rounds** follow section 14.5: gun rounds, last known positions at 10 seconds, best pairing of the five players with `linear_sum_assignment`, 40 m limit per player, and a quick filter to 1,500 rounds. `cloudvision similar-rounds` saves the setups of a map in one file, together with its test, and the server keeps that file in memory. Reading all games when a coach asks would also work, but the first answer would depend on how fast the disk is. The price is that the command has to run again after an import. Alternative: comparing average positions, which mixes up different setups.

**The test searches like the app does.** It leaves out every game of the team it asks about, and counts a round only if at least 15 others are left. All real maps with enough games pass:

| Map | Rounds | 15 closest agree | Always the same site |
|---|---|---|---|
| Haven | 4,926 | 59.5% | 43.1% |
| Lotus | 4,149 | 56.1% | 40.3% |
| Split | 2,551 | 70.0% | 52.6% |
| Pearl | 2,101 | 68.4% | 52.1% |
| Ascent | 1,978 | 67.4% | 52.3% |
| Sunset | 1,653 | 68.3% | 54.2% |
| Bind | 1,397 | 68.9% | 58.4% |
| Icebox | 1,333 | 71.3% | 54.3% |
| Fracture | 1,068 | 74.8% | 52.9% |
| Corrode | 992 | 66.0% | 51.9% |
| Breeze | 860 | 73.1% | 55.6% |
| Abyss, older version | 471 | 73.9% | 59.7% |
| Abyss | 205 | 62.9% | 52.7% |
| Summit | 25 | off, too few rounds | |

Abyss passes by a single round. With the prototype's way of testing it would be at 61.5% and off. Bind is close too. A few more matches can switch either of them off, and the page then says why.

**Similar rounds are a panel, not a page.** It opens from a plan in the report and from a gun round in the replay, like "How was this beaten?". Bind has no plans, so there it opens only from the replay.

**The player plan is code first, AI second.** Code writes complete lines from the facts. The AI draft replaces them only if the coach asks and the checks pass. The coach's own text is saved on this PC, never sent to the AI and never overwritten.

**A draft can't mix up true numbers.** The ordinary check knows each number of a fact, but not what it belongs to, so "3 on A and 2 on B" could become "2 on A and 3 on B". Positions, counts and plants are therefore whole phrases that the AI has to repeat word for word. A line cites one fact only and keeps its count. Where a line is missing or was removed, the page keeps the one made by code. Accepting belongs to one exact draft, so a new one is never accepted by itself.

**The printed plan says where AI wrote.** Players get the page without the labels on the screen, so each part with such lines says "Includes text written by AI", also when the coach has accepted them. It doesn't mark each line or name the model, to keep the page short.

**The coach's text belongs to the team, map and side,** not to the chosen games, and is a file on this PC. Alternative: the browser's own storage, which is lost when the app has to use another port.

**Printing uses the browser's print view** on one A4 page. Alternative: making PDFs on the server, which adds a dependency for the same result.

## Risks / Trade-offs

- [Few games of an opponent on a map] → Show the number of games on top, and mark plans seen once or twice.
- [An old game no longer describes the team] → Show the date and line-up of players for each game, and let the coach remove it.
- [Similar rounds aren't similar on another map] → Each map needs its own test before the page is switched on.
- [The plan sounds like a forecast] → Lines say "they did this in 9 of 20 rounds".
