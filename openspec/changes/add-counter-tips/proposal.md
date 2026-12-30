## Why

Knowing that a team likes to group up toward A is half the job. A coach also wants to see how others dealt with it. CloudVision finds the rounds where that plan was beaten, shows what the other team did, and lets AI turn it into a short tip the coach can check in a few minutes.

## What Changes

- A "How was this beaten?" button on every plan, in the replay, the match summary and the plan list.
- Evidence from this match first, then from the team's other games, then from other teams that used the same plan on the same map.
- Facts about what the other team did, always next to how often the same thing happened when the plan worked.
- A short tip written by AI from those facts, checked by code, with rounds to watch and ideas to test in practice.
- "No clear answer" when there are too few rounds.
- Works for attack and defense plans, and without AI.

Left out: promises that something works, a list of "best" setups, and guesses about what a team will do next.

## Capabilities

### New Capabilities
- `counter-tips`: finding beaten rounds, building facts from them, and writing a checked tip.

### Modified Capabilities

None. It uses `ai-writer` as it is.

## Impact

- New code in `src/cloudvision/analysis/` and a tip panel in `web/src/tips/`.
- Needs plans from `add-match-analysis`, early signs and game sets from `add-lineups`, and tested map areas from `add-map-geometry`.
- With this change, all three core features are complete.
