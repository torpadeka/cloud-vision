## Context

**The prototype's results on Haven, on games the model never saw:**
- At 10 seconds it is right 61% of the time. Counting players gets 58%, and always the same site 42%.
- At 20 seconds: 65%, 61% and 44%. At 40 seconds: 65%, 62% and 46%.
- At 20 seconds it is sure in 42% of rounds, and then right 83% of the time.
- It is weak on B. At 20 seconds it finds only 31% of the B plants.

The gain over counting players is small, 3 to 4 points. My recount found 5,733 attack rounds with a plant, the prototype 5,731. I don't know yet which two rounds differ.

## Goals / Non-Goals

**Goals:**
- Show how readable an attack was, second by second.
- Never use anything that happened later in the round.

**Non-Goals:**
- Predicting whether they plant. The meter only answers "if they plant, where?".

## Decisions

**Same model as the prototype.** `HistGradientBoostingClassifier` with `max_iter=220`, `learning_rate=0.05`, `max_leaf_nodes=16`, `min_samples_leaf=60`, `l2_regularization=3`, one per map. Inputs are listed in section 14.5. Alternative: a neural network, which needs more data and time for a small feature.

**Only samples from before that moment.** The replay may draw a line toward a later position. The model may not, so it uses the last known position.

**Score a series only with a model that never saw it,** split by series as for the win chance.

**Counting players is the bar to beat.** The simple version learns only from how many attackers are near each site. Compare both on unseen series at 20 seconds, and repeat the comparison on random groups of series to get a range. The meter is on only if that whole 95% range is above zero.

**Work it out at import, not during playback.** One value every 5 seconds from 0 to 60, saved next to the map file. The meter changes in steps and doesn't slide between them.

## Risks / Trade-offs

- [The gain is too small to matter] → Leave it out. That is an accepted result.
- [Weak on B] → Say on the page which site it often misses.
- [Rounds without a plant] → The label says "if they plant", and the round's end shows that they didn't.
