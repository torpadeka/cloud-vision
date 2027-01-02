## Context

The prototype counts plans for one team over six games and has no numbers for single players. The hackathon category also asks for Operator profiling: positions, opening duels and weapon buys.

**Win-chance model, tested on games it never saw (Haven, Lotus and Ascent, 162,160 moments):**
- Error (Brier score, lower is better): 0.135. Counting only players alive and the plant gives 0.145. Always guessing the average gives 0.249.
- When it says 75%, the team wins 75% of the time. Every 10-point step is within 1 point.
- Trained without a map, it does equally well on that map: 0.136, 0.137 and 0.133. So one model serves every map.

**Our results,** measured on 1 January 2027 on all 1,983 games and 40,591 rounds, each scored by a model that never saw its series:

| Tested on | Moments | Win chance | Counting players and the plant |
| --- | --- | --- | --- |
| The start and every kill, plant, defuse and revive | 358,298 | 0.131 | 0.142 |
| Only those with the round still open | 322,239 | 0.146 | 0.157 |
| Made-up matches, all | 54,889 | 0.117 | 0.134 |

- After the last kill the result is certain, which makes every model look better. The limit of 0.145 was measured that way, so the first row is the one to compare. On open rounds alone, the error is just above it.
- While the round was open, every 10-point step is within 1.7 points on all maps together and within 4.1 on any map with at least 50 games. On the two versions of Abyss it is 7.2 and 6.6.
- All 11 maps with at least 50 games pass. So do both versions of Abyss, with 18 and 34 games. Summit has 3 games and fails, so its key rounds are hidden.

**Operator:** on those three maps someone holds one at the start of 4,765 of 18,613 rounds, and it gets about 4 kills per map. A single match gives only a few examples.

**In all 1,983 games:** teams started 11,553 rounds with an Operator. Those players won 2,542 opening duels and lost 1,184.

**Past games don't predict the next site.** A team's own last 150 days picked the next plant site 31.5% of the time, against 29.6% for the average of all teams. The difference could be luck.

## Goals / Non-Goals

**Goals:**
- Every number opens its rounds.
- The page is complete and useful with AI turned off.
- Small counts look small.

**Non-Goals:**
- Predicting what a team will do.
- One overall score per player.

## Decisions

**Plans follow section 14.5 on Haven, and the same idea elsewhere.** On other maps the attack plans are "Group up toward S" (4 or 5 players in S), "Lean S" (3) and "Spread out". Defense plans are the players per site, like "2-1-2" or "3-2", plus those in between. Alternative: automatic clustering, which gives groups without a name a coach would use.

- All ten counts of the six FlyQuest Red games match. In all 1,983 games, every one of the 75,906 team rounds on a map with plans got one.
- A defender less than 5 m closer on foot to one site than to the next is in between, like "2-2, 1 between".
- If one of the five players has no known place, the round has no plan and isn't counted. That never happened.
- Bind (68.8% against 59.0%, it needs 10 points more) and Summit (too few rounds) have no plans, and the page says why.

**Plans are counted when the page asks,** like the player numbers. That takes at most 15 milliseconds for one match. Round IDs hold the match, so the scouting report can count several matches with the same code. Versions of a map stay apart.

**One match shows few repeats.** Of a team's plans on one side in gun rounds, 68% came up only once or twice. In 1,503 of 7,366 cases that was true for all of them. So gun rounds come first, pistol rounds and low buys are folded away, and no plan is called a habit.

**The made-up map is tested on the 40 practice matches it was not built from.** Its 8 listed matches gave only 20 rounds for the area test, and 30 are needed. On the practice matches, the areas pointed to the right site in 88% of 172 rounds. Always naming the same site would be right in 55%. Alternative: lower the limit for made-up matches, which would make the test worth less.

**One win-chance model.** `HistGradientBoostingClassifier` with `max_iter=160`, `learning_rate=0.06`, `max_leaf_nodes=16`, `min_samples_leaf=80`, `l2_regularization=2`. The inputs are players alive on both sides, spike planted, time since the plant, time since the barriers dropped, and both loadout values. One more player alive can never lower a team's chance, so a kill never counts against the killer's team. That costs no accuracy. Alternative: a table by players alive, which was measurably worse.

**It also learns from the clock, every 5 seconds.** Swing needs the chance right before an event, when time has passed since the last one. Learning only from events, the model gave dead attackers 72% when 40 to 45 seconds had passed since the plant, and they won 47%. With the clock it says 52%, and it does equally well on events. The moment right before an event is never learned from, because it is only there because of what came next.

**A match is never scored by a model that learned from it.** Train four models, each without a quarter of the series, and score each series with the one that didn't see it. `cloudvision win-chance` does this for all imported matches in about 20 seconds and saves the values and the test. No model is kept. Alternative: keep the models and score a match when it is imported. That needs a check that the model never saw its series, and a saved model breaks with a new version of scikit-learn.

**Every map has its own test.** The one for all maps must pass, and so must the map's own. Where one fails, the file of a match holds no chance, swing or key round, only that they are off.

**The made-up matches get their own model,** trained on 300 extra made-up games. That way nothing in the public demo comes from GRID data. With only the 8 listed games and the site meter's 40, one 10-point step was off by 9.7 points. Playing the extra games takes about a minute, so it starts after the made-up matches can be opened. Until then the page says that it is still working.

**Round swing.** For each kill, plant and defuse, compare the chance to win right before and right after. The player who did it gains the difference, and a killed player loses it. What nobody caused, such as the clock running out, is shown as "not credited". Assists are listed but don't share the credit, because the data doesn't say how much they helped. A revive changes the chance too and counts as "not credited". If a player kills a teammate or dies without an enemy, the loss is theirs alone.

**Definitions**
- Opening duel: the first kill of a round, won by the killer and lost by the victim.
- Trade: a teammate kills the killer within 5 seconds, exactly 5 included. One kill is one trade, also if it makes up for two teammates. If a dead player's fire still kills their own killer, that is no trade, because no teammate did it.
- Clutch: the last player alive on a team, against one or more. "1v2" counts the enemies left when the player was alone, and "won" means that the team won the round. In a 1v1 both players have a clutch. A revive ends it.
- Kills after the round was decided count for nothing.
- Key rounds: the three rounds with the largest single swing, and any round won from below 20%. The largest swing comes first. A comeback opens at the winner's worst moment, the others at the swing. Real matches have 4 of them in the middle, and 11 at most.

**Player numbers are counted when the page asks.** That takes a few milliseconds, so they need no command, never get old, and are there for every imported match, also without a win chance. Alternative: save them at the import, which means importing all matches again after every change.

**The table starts by team, not by swing.** The coach can sort by any column. Alternative: the largest swing first, which looks like a ranking of who is good.

**Operator.**
- An Operator round is one where a player had it when the barriers dropped. Two players of a team can both have one.
- Opening duels are those of that player, whatever they killed with, and the page names the weapon. Of 515 they won in 400 sampled games, 490 were won with the Operator.
- Kills with an Operator that was picked up during the round count on the map, but not as an Operator round.
- A spot is one player in one named place. Its mark lies where the player really stood once, at the position closest to the middle of all of them, so it is never inside a wall. Alternative: the average position.
- The map shows one team on one side at a time, and starts with the one that had the most Operator rounds.
- The spots are on the flat map and in a list. The 3D view waits for `add-utility-3d`.

**Parts of the round:** before the barriers drop, first 20 seconds, up to the plant, and after the plant. A plant within the first 20 seconds ends that part.

**Utility rows are as narrow as they can be:** one player, one ability, one place, one part of the round. So a row can say "9 of 12 rounds" and mean one habit. The rounds are all those the player was in on that side. In real matches a team has about 100 rows per side, and about 11 of them came up in three rounds or more. So the page shows the first five and folds the rest.

**Utility rows open in the replay,** one link per throw. The heatmap (`add-utility-3d`) and the 3D view aren't built yet, and they can take the same list later.

**Utility damage** is damage to enemies by anything in the ability list, also by Chamber's weapons and by ultimates. Like kills, utility and damage after the round was decided count for nothing.

**How the AI writes**
1. Code builds facts. Each has an ID, a sentence, its numbers, its names and its rounds.
2. The chosen model gets only those facts and must answer in a fixed shape: lines with text and fact IDs. The request carries a JSON schema (`response_format`), and Pydantic checks the answer again.
3. Code drops any line with an unknown fact ID, a number or name that isn't in its facts, or a banned claim.
4. The result is saved with a fingerprint of the facts and reused until the facts change.
5. Without an AI service, internet or a valid answer, the app shows the facts' own sentences.

An answer counts only if it ended normally (`finish_reason` is `stop`) and fits the shape. If not, try once more, then show the version without AI. Alternative: let the AI read match files, which costs more, breaks the "only totals" rule and invites made-up facts.

**The user picks the AI.** One adapter talks to any service with an OpenAI-style address (`POST /chat/completions`) through `httpx2`, which the tests already use. That covers OpenRouter, Ollama, LM Studio and many others. Alternatives: one package per AI company (several to keep up to date), and LiteLLM (large, for a single kind of request).

**A line may only use words we know.** Those are the words of its cited facts plus a short list of small words such as "the", "in" and "also". Alternative: look for capital letters, which misses the many players who write their name in lowercase. In a first try on made-up facts, two Claude models kept to this list in all 18 lines. Real matches are not measured yet (task 5.5).

**Every model goes through the same checks.** A weak model gets more of its lines removed. The checks catch wrong numbers, names and promises, but not a sentence that twists the meaning of a right number. That's why every line opens its rounds, and why we compare a few models on real matches before suggesting one.

**OpenRouter is the suggested service,** because one key reaches hundreds of models. On 30 December 2026, 236 of them offered both a fixed answer shape and zero storage. Claude Opus 5.6 was not one of them. Claude Opus 5.5, Sonnet 5.6 and Haiku 5.5 were. The lists come from `/api/v1/models` and `/api/v1/endpoints/zdr`. The settings page is stricter and showed 222 on 31 December 2026: one single offer must have both, and offers that only answer a special speed tier don't count. If the lists can't be loaded, no OpenRouter model is saved. Every request carries `"provider": {"require_parameters": true, "data_collection": "deny", "zdr": true}`.

**We suggest Claude Haiku 5.5, with Claude Sonnet 5.6 as the fallback.** Six models each ran three times on made-up facts (PR #43), and every line passed. So cost and speed decided: Haiku took 4.1 to 5.4 seconds and $0.0006 per run, Sonnet 2.9 to 3.6 seconds and $0.0062. The fallback only steps in when Haiku was chosen and gave no usable text. The connection test asks only the chosen model, so a fallback never hides a failure. Alternative: OpenRouter's own fallback list, which doesn't notice a wrong shape or lines our checks remove.

**Where settings live.** `.env` gives the starting values. The settings page saves to one file in the output folder and wins over `.env`. The repo has a `.env.example` without a key. A damaged settings file turns AI off and doesn't fall back to `.env`, because the user may have said no. Turning AI off removes the saved key. Alternative: the password store of the operating system, which needs one more package and behaves differently on each system.

**Cost:** I estimate roughly 6,000 tokens in and 3,500 out per summary. At OpenRouter's prices on 30 December 2026, that is about 9 cents with Claude Opus 5.5, 5 cents with Claude Sonnet 5.6 and under 1 cent with Claude Haiku 5.5. It is not measured yet.

## Risks / Trade-offs

- [A late defuse counts as a big swing, even with all attackers dead] → The data doesn't say when a defuse starts, so the model can't know that it is almost done.
- [Swing gives a killer all the credit] → Show opening duels, trades and utility next to it, and explain it in one sentence on the page.
- [A smoke that saved a round gets no credit] → Say that swing can't see utility that did no damage.
- [One match has few rounds per plan] → Always show "3 of 12 rounds". Mark plans seen fewer than 3 times as "only once or twice".
- [The data license asks to turn off AI training and storage where a tool offers it] → Send only totals, and ask OpenRouter for no storage and no training on every request. Some providers may still keep requests to prevent abuse. The account setting "ZDR only" excludes them, so the settings page links to it.
- [A website changes the address to get the key] → The server accepts changes only from its own page, and a new address always removes the old key.
- [Ollama can pass a "local" model on to its own servers] → Refuse names that end in `cloud` on a local address, and say on the page that "nothing leaves this PC" is only true for models that run here.
- [A small or local model writes poorly] → The test shows it before saving, and the version without AI is always there.
- [AI text sounds more certain than the data] → Banned words, and every line opens its rounds.

## Open Questions

- Does Haiku 5.5 hold up on real matches? The comparison in task 5.5 confirms or changes the suggestion.
