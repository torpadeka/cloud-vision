## Why

In a replay, it helps to see when an attack became readable: at which second did the positions give the site away? The prototype has a meter for this on Haven. It is the least important feature, so it comes last and stays only if it proves itself.

## What Changes

- A meter in the replay that shows, for attack rounds, how likely a plant on each site looks from the positions so far.
- "Can't tell yet" whenever no site reaches 70%.
- A test per map. Where the meter doesn't beat simply counting players near each site, it isn't shown.

Left out: predicting a plant at all, predicting the next round, and live matches.

## Capabilities

### New Capabilities
- `site-prediction`: the model, its test and the meter.

### Modified Capabilities

None.

## Impact

- New code in `src/cloudvision/analysis/` and one meter in the replay. Models stay in the output folder.
- Needs all games of a map imported, plus sites and walking distance from `add-map-geometry`.
- First change to drop if time runs short. Nothing else depends on it.
