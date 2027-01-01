## Context

**The prototype's results on Haven, on games the model never saw:**
- At 10 seconds it is right 61% of the time. Counting players gets 58%, and always the same site 42%.
- At 20 seconds: 65%, 61% and 44%. At 40 seconds: 65%, 62% and 46%.
- At 20 seconds it is sure in 42% of rounds, and then right 83% of the time.
- It is weak on B. At 20 seconds it finds only 31% of the B plants.

The gain over counting players is small, 3 to 4 points.

**The two extra plants.** An earlier recount found 5,733 attack rounds with a plant, the prototype 5,731. Exactly two Haven plants were undone when a match was rolled back, one in 2938761-2 and one in 2833684-1. Counting them gives 5,733. The importer leaves them out and gets 5,731. It also has 10 plants without a position, all in 2812667-2. Neither number includes them, because their site is not known.

**Our results,** measured on 31 December 2026 at 20 seconds, on series the models never saw. The range is the 95% range of the gain over counting players, in points.

| Map | Rounds | Meter | Counting players | Range | Right when sure | Meter |
|---|---|---|---|---|---|---|
| Haven | 5,208 | 65.3% | 62.2% | +2.2 to +4.2 | 83.8% of 2,130 | on |
| Lotus | 4,694 | 63.2% | 61.5% | +0.5 to +2.8 | 82.9% of 1,758 | on |
| Pearl | 2,403 | 73.9% | 72.2% | +0.3 to +3.3 | 83.0% of 1,534 | on |
| Icebox | 1,498 | 78.8% | 74.5% | +2.6 to +5.9 | 85.6% of 1,070 | on |
| Corrode | 1,099 | 71.0% | 67.8% | +0.6 to +5.6 | 80.0% of 665 | on |
| Abyss | 228 | 73.2% | 64.5% | +2.3 to +14.9 | 78.2% of 179 | on |
| Split | 2,791 | 73.2% | 72.1% | -0.6 to +2.7 | 85.4% of 1,630 | off |
| Ascent | 2,200 | 71.2% | 69.7% | -0.3 to +3.3 | 83.2% of 1,208 | off |
| Sunset | 1,807 | 72.2% | 72.2% | -2.0 to +1.9 | 82.9% of 1,124 | off |
| Bind | 1,560 | 71.2% | 72.2% | -2.9 to +0.8 | 78.8% of 958 | off |
| Fracture | 1,165 | 78.5% | 76.8% | -0.4 to +3.8 | 85.5% of 888 | off |
| Breeze | 890 | 73.6% | 71.6% | -0.5 to +4.6 | 82.5% of 618 | off |
| Abyss, old version | 495 | 69.9% | 66.5% | -0.4 to +7.5 | 78.0% of 354 | off |
| Summit | 47 | 78.7% | 72.3% | 0.0 to +13.3 | 80.5% of 41 | off |
| Foundry (made up) | 585 | 92.0% | 81.0% | +7.8 to +14.0 | 94.9% of 532 | on |

On Haven it finds 233 of 737 B plants, or 32%.

## Goals / Non-Goals

**Goals:**
- Show how readable an attack was, second by second.
- Never use anything that happened later in the round.

**Non-Goals:**
- Predicting whether they plant. The meter only answers "if they plant, where?".

## Decisions

**Same model as the prototype.** `HistGradientBoostingClassifier` with `max_iter=220`, `learning_rate=0.05`, `max_leaf_nodes=16`, `min_samples_leaf=60`, `l2_regularization=3`, one per map. Inputs are listed in section 14.5. Alternative: a neural network, which needs more data and time for a small feature.

**Only samples from before that moment.** The replay may draw a line toward a later position. The model may not, so it uses the last known position. The same goes for utility: a cast's own position is worked out with the next recorded frame, so the model takes the caster's last known position instead.

**Score a series only with a model that never saw it,** split by series as for the win chance. The series are split into five groups in five different ways, and a value is the average of the five models that never saw the series. With a single split, Pearl passed the test once and failed it five times, so the result depended on the split.

**Counting players is the bar to beat.** The simple version learns only from how many attackers are near each site. Compare both on unseen series at 20 seconds, and repeat the comparison on random groups of series to get a range. The meter is on only if that whole 95% range is above zero.

**Work it out ahead of time, not during playback.** `cloudvision site-meter` tests a map and saves one value every 5 seconds from 0 to 60 for each of its games. Alternative: at the import of a single match. That needs a saved model, and that model may have learned from the match. The meter changes in steps and doesn't slide between them.

**Practice matches for the made-up map.** Eight made-up matches are too few to test: the range started at exactly 0. The generator plays 40 more that only the meter sees. The number was fixed before their result was known. Alternative: let the made-up map skip the test, which would show judges a meter that never proved itself.

## Risks / Trade-offs

- [Lotus, Pearl and Corrode pass by less than a point, and Breeze just fails] → New matches or a small change to the inputs can switch them. The test decides again on every run.
- [The gain is too small to matter] → Leave it out. That is an accepted result.
- [Weak on B] → Say on the page which site it often misses.
- [Rounds without a plant] → The label says "if they plant", and at the end it says that the round ended before a plant. Some teams plant after they already won, so it doesn't say that they didn't plant.
