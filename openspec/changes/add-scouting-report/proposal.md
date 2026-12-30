## Why

Before a match, a coach prepares for one opponent on one map, using several of their games. The prototype does this for FlyQuest Red on Haven. This change brings the rest of the prototype to any opponent and any map that passed its tests.

## What Changes

- Pick an opponent, a map and their games, and get one report.
- A playbook: every plan with how often they ran it, how to spot it, what followed and how it lost, next to the teams they faced.
- Lost rounds, sorted by where the plant happened.
- What changed: habits game by game, with a mark when the latest game looks different.
- Similar rounds from other teams, to see how a setup ended elsewhere.
- A one-page player plan. AI can write the first draft, and the coach writes the final call.

Left out: sharing between several coaches, map veto advice, live matches, and guesses about the next match.

## Capabilities

### New Capabilities
- `scouting-report`: choosing the opponent and games, the playbook, and what changed.
- `lost-rounds`: lost rounds by side and plant site.
- `similar-rounds`: rounds from other teams with a similar setup.
- `player-plan`: the one-page plan for players.

### Modified Capabilities

None.

## Impact

- New code in `src/cloudvision/analysis/` and pages in `web/src/report/`.
- Uses plans, lineups, early signs, the Operator profile, tips and the AI writer from earlier changes.
- Similar rounds need all games of the map imported.
- If time runs short, this is the second change to drop. The three core features don't need it.
