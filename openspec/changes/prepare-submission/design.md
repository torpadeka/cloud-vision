## Context

From the hackathon text:
- At least one JetBrains tool is required. GRID data is optional.
- Judges look at how we used JetBrains tools, the design, the problem it solves, how original it is, and how clearly we show it working.
- Committing `.idea`, `.junie` or `.air` is encouraged as proof.

From the data license and its README:
- Match data may not be published, not even in a private repo. Code, charts, screenshots and totals may.
- The data may be used until judging ends.
- We get no right to use the names, logos or trademarks of Cloud9, JetBrains, GRID or Riot.

## Goals / Non-Goals

**Goals:**
- A judge understands the app in two minutes without installing anything.
- A judge with the GRID data can run the full app from the README.
- Everything is submitted one day early.

**Non-Goals:**
- Hosting real matches or a public server.

## Decisions

**The demo is static files on GitHub Pages,** built from the same app in read-only mode. Alternative: hosting the Python server, which would need licensed data and an API key online.

**The demo's made-up matches are played on Haven.** The generator can use any finished map file, so judges see a map they know. If the organizers say no to public map shapes, the demo uses the made-up map.

**Extra, if time allows: a real match in the public demo.** A web page may load match files straight from Cloud9's GitHub repo (checked on 30 December 2026), so we would host no data ourselves. The license even says that projects should load the data from there. It needs the import to run in the browser, which is not planned yet.

**AI text in the demo is prepared on our PC** from the made-up matches, saved with them and marked as written by AI. No key is online.

**The video shows the app with real matches.** The data README says that screenshots and charts may be public. The video never shows raw files, folders or keys. The demo site stays with made-up matches.

**Our code gets the MIT license,** if the team agrees. It is short and widely known. The README says that it doesn't cover match data or game names.

**Proof of JetBrains tools:** the shared part of `.idea`, the run configurations in `.run/`, HTTP request files for the local server, and `docs/build-log.md` with what was done where.

**`prototype/` and `.github/modernize/` stay out of the public repo.** The first has licensed data, the second has nothing to do with the app.

**If time runs short,** drop `add-site-prediction` first, then `add-scouting-report`.

## Risks / Trade-offs

- [Data slipped into an old commit] → Check the whole history before the repo goes public. If something is found, start a clean history. Deleting the file is not enough.
- [The app runs only on our PC] → Follow the README on another PC, starting from an empty folder.
- [Upload problems on the last evening] → Submit on 11 January and use the last day for fixes only.
- [Judges think the demo is all there is] → The first screen says that it uses made-up matches and links to the video with real ones.

## Open Questions

- Is the MIT license fine for everyone on the team?
- Do the organizers agree that map shapes may be public? The license text points to yes. Ask once before publishing.
- Team size and country limits are in the Official Rules tab. Has someone checked them?
