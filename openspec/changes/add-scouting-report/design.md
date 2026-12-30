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

**Both full buy** means both teams had 20,000 or more in loadout value. This is the rule in the prototype's code. It isn't written in section 14.5.

**What changed needs a rule of our own.** The prototype only says "far from the earlier games". I propose:
- *Gone:* seen in every earlier game of the set, and in no round of the latest one.
- *New:* seen in at least 3 rounds of the latest game, and never before.

It needs at least 3 games. The habits are repeated lineups and starting with the Operator. The page says that one game can't show if it's a new plan or a one-off.

**Similar rounds** follow section 14.5: gun rounds, last known positions at 10 seconds, best pairing of the five players with `linear_sum_assignment`, 40 m limit per player, and a quick filter to 1,500 rounds. Build the index once per map and keep it in memory. Alternative: comparing average positions, which mixes up different setups.

**The player plan is code first, AI second.** Code writes complete lines from the facts. The AI draft replaces them only if the coach asks and the checks pass. The coach's own text is saved on this PC, never sent to the AI and never overwritten.

**Printing uses the browser's print view** on one A4 page. Alternative: making PDFs on the server, which adds a dependency for the same result.

## Risks / Trade-offs

- [Few games of an opponent on a map] → Show the number of games on top, and mark plans seen once or twice.
- [An old game no longer describes the team] → Show the date and line-up of players for each game, and let the coach remove it.
- [Similar rounds aren't similar on another map] → Each map needs its own test before the page is switched on.
- [The plan sounds like a forecast] → Lines say "they did this in 9 of 20 rounds".
