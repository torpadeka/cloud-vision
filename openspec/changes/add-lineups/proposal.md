## Why

Players throw the same utility from the same spot again and again, and a team can prepare for that. The prototype found 81 such lineups for FlyQuest Red on Haven. CloudVision should find them for any team on any map, show them in 3D, and show which ones came right before a certain plan.

## What Changes

- Find every lineup a team repeats on a map, from the games the coach picks.
- Show who throws it, from where, when and how often, and open it in the replay or in 3D.
- Say which abilities come from fixed spots and which ones they mix up, so nobody practices against the wrong thing.
- Add early signs to plans: a lineup in the first 8 seconds that usually came before the same plan.
- Estimate where mollies and shock bolts land from similar throws in other games, but only where a test on unseen games passes.
- Save a landing that someone confirmed in a custom game, and use it for every round with that lineup.

Left out: landings of smokes, recon and flashes that nobody confirmed, and suggesting lineups that no team has thrown.

## Capabilities

### New Capabilities
- `lineups`: finding, counting and showing repeated throws.
- `landing-estimates`: landing areas learned from similar throws in other games.

### Modified Capabilities
- `team-plans`: adds early signs.
- `utility-landing`: adds confirmed landings, estimates from other games, and the label of a lineup.

## Impact

- New code in `src/cloudvision/analysis/`. Landing models are saved in the output folder.
- Needs all games of a map imported, because the landing models learn from every team.
- Confirmed landings are saved in the output folder. They contain recorded positions, so they stay out of git too.
