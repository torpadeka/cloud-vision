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

**The public demo stays with made-up matches.** The browser can import GRID directly from Cloud9, but a fresh browser would have to start Python and download about 12 MiB of runtime before opening a real match. The desktop app and the submission video are the real-match paths. See the browser import experiment below.

**AI text in the demo is prepared on our PC** from the made-up matches, saved with them and marked as written by AI. No key is online.

**The video shows the app with real matches.** The data README says that screenshots and charts may be public. The video never shows raw files, folders or keys. The demo site stays with made-up matches.

**Our code gets the MIT license,** if the team agrees. It is short and widely known. The README says that it doesn't cover match data or game names.

**Proof of JetBrains tools:** the shared part of `.idea`, the run configurations in `.run/`, HTTP request files for the local server, and `docs/build-log.md` with what was done where.

**`prototype/` and `.github/modernize/` stay out of the public repo.** The first has licensed data, the second has nothing to do with the app.

**If time runs short,** drop the landing estimates in `add-lineups` first (#24), then `add-scouting-report`.

## Browser import experiment

**Result:** yes. Pyodide 0.29.4 ran the existing importer in a Web Worker. All five maps produced the same match and import report as desktop Python, apart from the report's elapsed time. The test hashes the complete parsed results with consistent key order.

Measured on a Windows 11 laptop with an i7-10750H and 8 GiB RAM, in headless Chrome 159 and Firefox 162.0.1. The first import used a fresh browser profile. The other four reused the worker. The Pyodide runtime and wheels totaled 12.12 MiB before HTTP encoding. The GRID payload includes the two catalog files, the match feed and the ability file.

| Map tested | GRID payload | Windows Python | Chrome import | Firefox import | Result |
| --- | ---: | ---: | ---: | ---: | --- |
| 1 | 1.90 MiB | 702 ms | 660 ms | 998 ms | Match in both |
| 2 | 1.58 MiB | 681 ms | 455 ms | 587 ms | Match in both |
| 3 | 1.64 MiB | 1661 ms | 771 ms | 1629 ms | Match in both |
| 4 | 1.53 MiB | 7436 ms | 473 ms | 791 ms | Match in both |
| 5 | 2.21 MiB | 2773 ms | 1788 ms | 2830 ms | Match in both |

| Browser | First start | GRID fetch time | Largest WebAssembly heap | Largest gap in 50 ms UI timer |
| --- | ---: | ---: | ---: | ---: |
| Chrome | 3.68 s | 0.44–0.72 s | 87.19 MiB | 171 ms |
| Firefox | 5.99 s | 0.12–0.23 s | 87.19 MiB | 58 ms |

The import times exclude setup, fetching and hashing. WebAssembly heap capacity excludes JavaScript, network buffers and browser overhead. The input could receive focus during all ten imports. These are single-pass measurements on one laptop.

To reproduce, run `uv run python -m http.server 8786 --bind 127.0.0.1` from the project root and open [the test page](http://127.0.0.1:8786/experiments/browser-import/). Enter a series ID and map number separated by a hyphen. In a second terminal, run `uv run python experiments/browser-import/benchmark.py <map-id>` and compare the SHA-256 values. The five measurements sampled the first, quarter, middle, three-quarter and last rows of the pinned VALORANT catalog after keeping finished matches from valid sessions with ability files. On the desktop, the benchmark uses a temporary folder. In the browser, files live in the worker.

## Risks / Trade-offs

- [Data slipped into an old commit] → Check the whole history before the repo goes public. If something is found, start a clean history. Deleting the file is not enough.
- [The app runs only on our PC] → Follow the README on another PC, starting from an empty folder.
- [Upload problems on the last evening] → Submit on 11 January and use the last day for fixes only.
- [Judges think the demo is all there is] → The first screen says that it uses made-up matches and links to the video with real ones.

## Open Questions

- Is the MIT license fine for everyone on the team?
- Do the organizers agree that map shapes may be public? The license text points to yes. Ask once before publishing.
- Team size and country limits are in the Official Rules tab. Has someone checked them?
