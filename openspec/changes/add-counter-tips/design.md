## Context

I tested on real matches what a tip can honestly say. All three tests used Haven, Lotus and Ascent.

**Can past games show the best setup against a plan? No.** Setups picked from older games did better on newer games in 10 of 19 cases. That is a coin flip.

**Do beaten rounds look different from rounds where the plan worked? Not in a way we can trust for one team.** Results with this repo's code, 1 January 2027, 1,853 games on the 11 maps with plans:
- I looked at 969 groups of one team and one plan in gun rounds, typically 20 rounds each.
- The rule was: seen in at least 60% of beaten rounds, and at least 15 points more often than when the plan worked. It gave 1,061 findings.
- With wins and losses shuffled at random, the same rule still gave 774. So about three of four are chance, and nothing tells which.
- Of 128 findings in older games, 74 pointed the same way in newer ones. A coin flip would give 64.
- The first test, on Haven, Lotus and Ascent, had 220 findings, 201 when shuffled, and 84 of 166.

**Does anything hold for all teams? Nothing that we could prove.** I tested 21 things in 22,722 gun rounds: 11 that defenders do against a plan for one site, and 10 that attackers do. `uv run cloudvision find-rules` prints all of them. These came closest. The numbers are points by which the plan was beaten more often, in older and in newer games, with the 95% range of the newer ones:

| What they did | Older | Newer | 95% range | Same money, newer | 95% range |
|---|---|---|---|---|---|
| Two or more defenders near the site at 10 seconds | +3.0 | +3.8 | -0.2 to +7.8 | +2.0 | -2.0 to +6.0 |
| An Operator on defense | +5.6 | +4.1 | +0.9 to +7.4 | -2.2 | -5.5 to +1.0 |
| Attackers used utility before the barriers dropped | +1.0 | +3.7 | +0.5 to +6.9 | +3.1 | +0.1 to +6.1 |

- **The first test had one rule, and it is gone.** "Two or more defenders near the site" still points the same way, but chance can explain it. Early kills explain much of the old difference: on the same three maps it is 10 points over every round, and 4 among rounds that were 5v5 at 20 seconds.
- **An Operator shows who has more money.** Among rounds with a similar difference in money, the advantage is gone.
- **Utility before the barriers drop** passes on its own, but only just. One of 21 things passes like that by chance in about one of three runs.
- **The test does find real things.** The team with the first kill won 41 points more often, and that passes every step. Differences under about 4 to 6 points can't be told from chance with our matches, and for rare things like walls under about 10. So "nothing held up" doesn't mean that nothing helps.
- A recount with separate code gave the same rounds and differences. Resampling whole series gave the same ranges within 0.7 points.

So a tip can show how a plan was beaten. It can't say why.

## Goals / Non-Goals

**Goals:**
- A coach gets from "they do this a lot" to "watch these three rounds" in one click.
- Each tip ends with something to try in practice, taken from rounds that really happened, or says that its counts give nothing to try.
- No sentence claims more than the data shows.

**Non-Goals:**
- Finding the best counter. The tests show that the data can't do that.

## Decisions

**Always show both counts.** A fact reads like "Recon near A in the first 20 seconds: 5 of 6 rounds when it was beaten, 6 of 9 when it worked." Alternative: show only facts with a big difference. The shuffle test shows that this mostly picks chance.

**Sort facts by how often they happened in beaten rounds,** not by the difference, for the same reason.

**Where the rounds come from.** Beaten rounds from this match are always listed first, even if there is only one. Facts use the first group with at least 6 beaten rounds from at least 2 games: the team's game set, then other teams with the same plan on the same map. The tip always names its source.

The game set is the open match and the team's five latest others on this version of the map, also if a coach chose other games on the Lineups page. The panel says so there. Counting every choice would need a file for each in the demo. Gun rounds, low buys and pistol rounds are never mixed, and neither are made-up and real matches. Only imported games count, and the panel says how many of the team's games are missing.

**Two kinds of facts, kept apart.**
- *What they did:* players near the site at 10 seconds, utility near the site in the first 20 seconds by type, utility set up before the barriers drop, and an Operator.
- *How it ended:* who got the first kill and when, planted or not, and how the round ended.

If the plan goes for one site, only that site counts, with two or more and three or more players. Otherwise every site counts, with three or more. "Near" is the part of the map that belongs to a site, and where the player stood. Dead players are not near anything. Moves, heals and ultimates are left out. At most six facts of the first kind are shown.

A fact says "just as common when it worked" if the two shares differ by less than one beaten round or less than 5 points.

A first kill or a stopped plant is part of winning a round, not advice. Mixing the two would make the outcome look like a tip.

**Four kinds of lines.** The AI writes at most one or two of each, through `ai-writer`:
- "Spot it", from early signs.
- "When it was beaten", from the facts.
- "Watch", with 2 to 4 rounds, newest first and from different games.
- "Test in practice", an idea copied from rounds that happened. It must name those rounds. If it was more common when the plan worked, only the count is shown (#95): before that rule, 12 to 14% of the ideas on Haven, Lotus and Ascent clearly pointed the wrong way. The rule removes 835 of 3,152 ideas (26%), because it also takes out those marked "just as common" that were slightly more common when the plan worked.

Code adds a fixed note under every tip: "Ideas to test in practice, not proven counters."

**General rules come from a tested list, and today it is empty.** `find-rules` tests all imported matches and saves the result outside the repo. A rule is shown only if it passes every step:
1. Only rounds where both teams had guns and all ten players were alive at 20 seconds. Otherwise money and early kills would pass as a rule.
2. Each map is split by series into an older and a newer half, and rounds are compared only within a map. The rule has to point the same way in both halves.
3. The newer half alone has to make chance unlikely. Whole series count as one piece of proof. The 95% range is widened so that it holds for all 21 things together, not for each alone.
4. The same again among rounds with a similar difference in money.
5. On the map of the plan, it points the same way, with at least 100 rounds on each side.

Steps 4 and the wider range in step 3 came after the first look at the results. Both can only remove rules, so they can't have been chosen to save one.

Code writes the sentence of a rule, so the check for promises in AI text stays strict. If nothing passed, the panel says how much was tested. Saying nothing would leave a coach wondering why there is no advice. Made-up matches show neither, because real results say nothing about them.

**Without AI** the panel shows the same facts and rounds with sentences made by code.

**The counts are made when someone asks.** Reading all 396 Haven games took 9 to 14 seconds, so the panel says that the first time takes longer. Afterwards they stay in memory, about 30 MB for 500 games. Alternative: count at import. Every new game would then change the files of all others on that map.

**Cost:** I estimate about 3 cents per tip with a large model like Claude Opus 5.5, and far less with a small one. It is not measured yet.

## Risks / Trade-offs

- [A coach reads a tip as a promise] → Both counts, the fixed note, banned claims, and rounds one click away.
- [Coaches expect stronger advice] → The page says in one sentence why it doesn't give any. The value is finding the right rounds in seconds.
- [Other teams play different agents] → Show the agents of each round to watch.
- [One plan name can hide different attacks] → The coach sees the rounds, not only the name.
- [Maps with few games] → "No clear answer" will appear more often, with the number of rounds found.
