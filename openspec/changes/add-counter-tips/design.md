## Context

I tested on real matches what a tip can honestly say. All three tests used Haven, Lotus and Ascent.

**Can past games show the best setup against a plan? No.** Setups picked from older games did better on newer games in 10 of 19 cases. That is a coin flip.

**Do beaten rounds look different from rounds where the plan worked? Not in a way we can trust for one team.**
- I looked at 240 groups of one team and one plan, typically 17 to 19 rounds each.
- The rule was: seen in at least 60% of beaten rounds, and at least 15 points more often than when the plan worked. It gave 220 findings.
- With wins and losses shuffled at random, the same rule still gave 201.
- Of 166 findings in older games, 84 pointed the same way in newer ones. Again a coin flip.

**Does anything hold for all teams? One thing out of 15.** I tested 15 actions in 4,456 rounds that were still 5v5 at 20 seconds. Only "two or more defenders near the attacked site at 10 seconds" held on older and newer games. Counted over all 9,664 rounds, defense won 52% with two or more, and 47% with one or none. It was not visible on Ascent alone.

So a tip can show how a plan was beaten. It can't say why.

## Goals / Non-Goals

**Goals:**
- A coach gets from "they do this a lot" to "watch these three rounds" in one click.
- Each tip ends with something to try in practice, taken from rounds that really happened.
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
- "Test in practice", an idea copied from rounds that happened. It must name those rounds.

Code adds a fixed note under every tip: "Ideas to test in practice, not proven counters."

**General rules come from a tested list.** A rule is stored with its counts and shown only if older and newer games agree, the newer games alone make chance unlikely (95% range above zero), and it points the same way on that map. Today the list has one rule. Code writes its sentence, so the check for promises in AI text stays strict.

**Without AI** the panel shows the same facts and rounds with sentences made by code.

**The counts are made when someone asks.** Reading all 396 Haven games took 9 to 14 seconds, so the panel says that the first time takes longer. Afterwards they stay in memory, about 30 MB for 500 games. Alternative: count at import. Every new game would then change the files of all others on that map.

**Cost:** I estimate about 3 cents per tip with a large model like Claude Opus 5.5, and far less with a small one. It is not measured yet.

## Risks / Trade-offs

- [A coach reads a tip as a promise] → Both counts, the fixed note, banned claims, and rounds one click away.
- [Coaches expect stronger advice] → The page says in one sentence why it doesn't give any. The value is finding the right rounds in seconds.
- [Other teams play different agents] → Show the agents of each round to watch.
- [One plan name can hide different attacks] → The coach sees the rounds, not only the name.
- [Maps with few games] → "No clear answer" will appear more often, with the number of rounds found.
