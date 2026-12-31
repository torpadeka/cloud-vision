## Why

After watching a match, a coach still has to work out what the teams kept doing, who changed rounds, and which utility mattered. CloudVision can count all of that automatically, link every number to its rounds, and let an AI model write a short summary from the counted facts.

## What Changes

- Name each team's plan in every round from where its five players stand 10 seconds in, and show which plans were used most and how often they won.
- Show which utility was used most, by whom, where and when.
- Show each player's impact: round swing, opening duels, trades, clutches and utility damage.
- Show the key rounds, where the chance to win swung the most.
- Add an Operator profile: who buys it, where they hold, their opening duels, and the team's buys around it.
- Add a match summary written by AI from these facts. Code checks every number and name, and the summary also works without AI.
- Let the user pick the AI in the app: OpenRouter, a model on their own PC, or another service, with their own key.

Left out: early signs (they need repeated lineups, so they come with `add-lineups`), advice (comes with `add-counter-tips`), and ratings of how good a player is.

## Capabilities

### New Capabilities
- `team-plans`: naming and counting plans per side and round type.
- `utility-usage`: who used what, where and when.
- `player-impact`: the win-chance model, player numbers and key rounds.
- `operator-profile`: everything about a team's Operator.
- `ai-writer`: turning counted facts into checked text with AI.
- `ai-settings`: picking the AI service, model and key in the app.
- `match-summary`: the page that brings it together.

### Modified Capabilities

None.

## Impact

- New code in `src/cloudvision/analysis/` and `src/cloudvision/ai/`. New dependency: httpx2. scikit-learn is already used for the maps.
- Needs the bulk import, so the win-chance model can learn from many maps.
- AI text needs a key for a service such as OpenRouter, or a model running on the PC. Everything else works without it.
- The AI gets only counted facts, never match files.
