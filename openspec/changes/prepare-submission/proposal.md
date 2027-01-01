## Why

The best app doesn't count if judges can't open it or a required item is missing. The entry needs a public repo, a working demo, a description, a method write-up and a video, and none of them may contain licensed match data. The deadline is 13 January 2027, 02:00 WIB.

## What Changes

- A public demo that runs in the browser with made-up matches, open to everyone.
- The demo is on Vercel. With an access code, the team, judges and organizers can also use live AI there and open real matches.
- A "Start here" list that leads judges to the best parts in about two minutes.
- One command that checks everything a computer can check, and lists the rest.
- README, method write-up, description of the JetBrains tools we used, and a video of up to 3 minutes.
- Optional: a short story about building with AI, for the bonus prize.

Left out: new features. Only fixes are allowed once this change starts. The access code, live AI and real matches on the site are the exception. Also left out: a server, a database or user accounts online, and hosting match files.

## Capabilities

### New Capabilities
- `demo-site`: the hosted demo without GRID data, and what the access code opens.
- `submission-check`: the check before submitting, and what the entry must contain.

### Modified Capabilities

None.

## Impact

- New files: `LICENSE`, `README.md`, `docs/method.md`, `docs/workflow-story.md` and a workflow that publishes the demo.
- Never dropped, even if other changes are.
