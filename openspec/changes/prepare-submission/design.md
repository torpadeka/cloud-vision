> The team agreed on the plan for the site on 1 January 2027 (#46).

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
- The team, the judges and the organizers can open real matches on the site with an access code.

**Non-Goals:**
- Hosting match files, or anything made from a single real match.
- Running our Python server online.
- Opening real matches to everyone, or to coaches outside the team.

## Decisions

**The site is static files on Vercel**, built from the same app in read-only mode. Two small functions come later: one checks the access code, one asks for AI text. Alternative: GitHub Pages. It can host the same files, but it can't keep a secret, so it has no access code and no live AI. It stays the backup for the made-up matches.

| | Everyone | With the access code | On localhost |
| --- | --- | --- | --- |
| Made-up matches | yes | yes | yes |
| AI text | prepared ahead of time | also live, for made-up and real matches | live, with the user's own key |
| Real matches | no | yes, until judging ends | yes, until judging ends |

**Who gets the code**: the team, the judges and the organizers. The data license lets us share the data inside the team (4a) and show the project to judges and organizers (4b). It gives no right to show it to other coaches. Judges get it in Devpost's testing instructions, where the rules ask for login details. The code is never in the repo, the page, the video or the public Devpost text.

**The browser loads real matches straight from Cloud9's data repo**, at a fixed commit, and imports them there. The license asks for this: projects "should otherwise load the Data from this repository rather than bundle it". Our site never receives, stores or passes on a match file. Alternative: import on a PC and host the results behind the code. That uploads match data, which 3(a) forbids.

**The code is a fence, not a safe, for real matches.** The importer is open source and Cloud9's repo is public, so someone skilled could do the same without us. The code makes sure that *our site* shows real matches only to people who may see them. For live AI it is a real lock, because the function checks it before it uses the key.

**When real matches and live AI are allowed**:
- Real matches: only with the code, only until judging ends, and only after the made-up demo is online and the map files are available.
- Live AI: a main reason for the code. It works for made-up matches too, even if the real maps are unavailable. Only with the code, a fixed model and instructions, a request limit, and a hard spending cap on the key: $10 in total for now, on an OpenRouter key used only for the site. The function gets counted facts, never match files, and neither stores nor logs them.
- Each has its own switch. Real matches also have an end date, 3 February 2027 at 15:00 PT (4 February, 06:00 WIB), when judging ends. They switch off even if everyone forgets.
- A changed setting reaches Vercel only with the next deployment, and older deployments keep the old values. So Standard Protection stays on, which closes the older addresses, and every change of a code or switch is followed by a new deployment.

**What the site doesn't have, and why**:
- *No FastAPI server.* Online it would have to hold match files, which we may not upload. The browser can do the import itself. The function for AI text may reuse the Python code in `ai/`, but it is one function, not the app's server.
- *No database.* Nothing needs to be shared between visitors. Imported matches stay in the visitor's browser, and prepared AI text is a file. Vercel's firewall counts requests.
- *No user accounts.* Everyone with access may see the same things, so one code is enough. Accounts would also make us store personal data.
- *No Next.js.* The React page already runs as plain files, here and on localhost. Next.js would mean a rewrite for pages that need no server.

**Results from a PC: map files only**. Map files hold no match content, and the team decided to publish them under the plan in #2. The site meter's file for a match names the match and the site of every plant, so it *is* match content and stays on the PC. The same goes for win chances per round. The site says that they are missing. Alternative: serve them behind the code. 4(b) lets us show results to judges, but these files would be match data on a website, which 3(a) and our own first rule forbid. It would need Cloud9's written permission.

**Two commands, which also work on their own** (#52). `collect-maps` gathers the real maps in `site-maps` in the output folder: 13 maps, 17.8 MB, about 0.6 MB to download. A match loads only its own map, about 0.05 MB. `check-site FOLDER` checks the whole folder before a deploy, without GRID data. It knows every kind of file the site may have and every field a map may have, so anything new is stopped until someone allows it. It can't search for the names of real teams, because that needs the GRID list. `find-real-names` does that (#35). Left out:
- *Summit*, which comes from 3 matches. A real map needs at least 10. That limit is a guess, and the next smallest map has 18.
- *Place names*, because the list they come from is never published. The site draws real maps without them.

**The build downloads the real maps from a GitHub release**, [site-maps-1](https://github.com/torpadeka/cloud-vision/releases/tag/site-maps-1). It can't make them, because it has no GRID data. Unpack `site-maps.zip` on top of the site, then run `check-site`. Alternative: commit them, but git keeps a file in its history even after it is removed. If the organizers object, delete the release and its tag, and deploy again without the maps.

**Real matches need our map drawings.** The team decided to publish its own map shapes without asking the organizers (#2). Riot's minimaps stay local. If the organizers object, remove the real map files and switch the demo to the made-up map. The access code still opens live AI for made-up matches.

**One command makes the files**: `uv run cloudvision save-demo` writes the built app and the made-up matches to `demo` in the output folder. It reads the match list without the GRID folder, so no real match can be in it, and it never copies Riot's pictures or the AI settings. The server counts players, plans, utility and the Operator when a page asks, so here those counts are saved as files. A test compares each file with the server's answer.

**GitHub Actions builds, checks and then deploys** with `vercel deploy --prebuilt`. The search for match data and keys runs on the exact files that go online, and a hit stops the deployment. Alternative: let Vercel build from the repo. Its docs don't mention uv, and the files would be checked on a different machine than ours. The Vercel project belongs to `torpadeka`, who also owns the repo. The free Hobby plan allows personal and non-commercial use only.

**The search for real names reads three small tables** (#35): `games.csv`, `teams.csv` and `players.csv` from the public data repo, at the commit we use. The build downloads them after the demo is finished and never publishes them. They hold names and IDs, no events of a match. Without them the search fails, so it can't pass by mistake. Two limits:
- Many players are called like normal words or agents, such as Viper. A player's name counts only when it is a whole value in a data file with exactly these letters, not inside a sentence or in code.
- Team names under four letters, such as T1, count only in data files, because shortened code uses the same letters.

**The first publish is not proven yet.** We write Vercel's output folder ourselves, with the searched files and the smallest settings file its docs allow. The docs don't say whether `--prebuilt` accepts a folder that `vercel build` didn't make. If it doesn't, the deploy step fails and nothing goes online.

**Of the real maps, only Haven is in the demo.** Nothing on the site uses the others until real matches open in the browser (#50), so that change adds them to the build.

**If the import in the browser fails**, for one visitor or for all, the made-up matches still work and a message says what happened. Judges see real matches in the video, and can run the desktop app from the README. We never fall back to hosting match files. There is no earlier cutoff: work on the site goes on until we submit, and what doesn't work then is left out of the entry.

**The demo's made-up matches are played on Haven.** The generator can use a finished map file, so judges see a map they know. Another map also needs the two places where teams start, in `SPAWNS`. If the organizers say no to public map shapes, the demo uses the made-up map.

- `save-demo --map haven` copies the finished map from `site-maps`, which the build gets from our release, and plays on its floor. Upper floors above other floors are left out. Nothing is learned from real matches, except where teams stand when a round starts: one point per side, the middle of 60 matches.
- These matches, their models and tests get a folder of their own, `demo-on-haven`. In the normal folder they would share the name `haven` with the real map and its tests, and overwrite them.
- With three sites, each team has its own way to defend and attack, and defenders react sooner and wait for the last one before a retake. Without that, attackers won 132 of 173 rounds in a trial. In 60 real matches on Haven they won 50.6% of 1,258 rounds and planted in 67%.
- Sites on Haven lie closer together than the ways to them, so an attacker counts only for the site that is nearest on foot. Defenders change their call when the attack shows up elsewhere. Before that, about a third of the calls were wrong, and in some rounds all five defenders waited at another site.
- Guesses, chosen so that the matches look like real ones: attackers are noticed 40 m on foot from a site, defenders react within 5 s and hold the site if they are within 25 m, a retake starts 2 s after the last one can be there, attackers wait at 42% of their way, and of ten slow attacks four start together, four spread out and two are feints. With these, attackers win 56.0% of 1,033 rounds and plant in 79%, a bit more than real teams.
- Attackers start together, spread out, or feint. When they always started together, the nearest players gave the site away in every round, and the site meter couldn't beat a plain count.
- The app on a PC keeps the made-up map for its made-up matches, so they need no real map file.

**The links of "Start here" are picked by rule when the demo is made** (#36), so they can't break when the made-up matches change:
- The round has the biggest swing in win chance of all matches, and the summary is of the same match.
- The throw did the most damage. It counts only if the player used that ability once in the round and the damage came within 10 seconds, because GRID doesn't say which throw hurt somebody. That limit is a guess. Abilities whose aim says nothing are left out.
- The tip is the plan with the most beaten rounds of the team itself. Attack plans come first, because "Lean B" explains itself and "2-3" doesn't. A tip is left out if one of its practice ideas was more common when the plan worked.

Alternative: fixed links in the page. They would break without a word the next time the generator changes.

**Without the code, the demo has only made-up matches.** The browser can import GRID directly from Cloud9, but a fresh browser would have to start Python and download about 12 MiB of runtime before opening a real match. The desktop app and the submission video are the real-match paths. See the browser import experiment below. This is for everyone without the access code. With it, Python starts only when someone opens a real match, so nobody else waits for it.

**AI text for the made-up matches is prepared on our PC,** saved with them and marked as written by AI. Showing it needs no key. The key for live AI is a secret setting on Vercel and never reaches the browser.

`src/cloudvision/ai/prepared.json` pairs each counted sentence with the AI's words for it, so a person can read both next to each other:
- It covers every short tip and the player plan over all matches of each team. With fewer matches chosen, a plan shows the counted sentences, except where a sentence is the same.
- When the demo is made, each line goes through the same checks as live AI text. If a count has changed, the line finds no pair and the counted sentence shows. `save-demo` says how many lines are in the demo.
- The PC that made them has no AI service set up, so Claude Code wrote the lines with the app's own instructions. Tips differ only in their opening words, because the app allows no more.

Alternative: save the app's own AI files from a PC. They are found by a fingerprint of all facts of a text, so one changed count would drop all its lines, and nobody can read them easily.

**The video shows the app with real matches.** The data README says that screenshots and charts may be public. The video never shows raw files, folders or keys. The demo site shows real matches only with the access code.

**Our code gets the MIT license.** The team agreed on 1 January 2027. It is short and widely known. The README says that it doesn't cover match data, map shapes built from it or game names.

**Proof of JetBrains tools:** the shared part of `.idea`, the run configurations in `.run/`, HTTP request files for the local server, and `docs/build-log.md` with what was done where.

**`check-submission` looks at what git has, not at the disk** (#37). Three things came out of building it:
- It goes through the changes of every commit, for a merge those to each parent. The quick way, `git rev-list --objects`, names only one path for each content, and some of our rules depend on the folder.
- Commits of pull requests stay public on GitHub, also without a branch. The command asks GitHub which ones there are, and fails if one isn't here. A commit that was replaced by a forced push can't be found this way.
- It knows Riot's pictures only on a PC that has downloaded them once.

The access code (#49) doesn't exist yet. When it does, the search of the built site has to look for it too.

**`prototype/` and `.github/modernize/` stay out of the public repo.** The first has licensed data, the second has nothing to do with the app.

**If time runs short,** drop the landing estimates in `add-lineups` first (#24), then `add-scouting-report`. The site meter (#34) is important and already built, so it stays. On the site, the demo with made-up matches (#35, #36) is never dropped. Then come the access code (#49) with live AI (#51), then real matches (#50) with the map files (#52).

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

**Second run, 1 January 2027,** to test Safari's engine and the largest files. Six maps, among them maps from the three largest match files and the two largest imported maps. Headless Chrome 159, Firefox 159 and WebKit 27.2 on a MacBook with an M4 Pro and 24 GB. All 18 imports matched desktop Python on the same Mac.

| Browser | First start | GRID fetch time | Import |
| --- | ---: | ---: | ---: |
| Chrome | 1.19 s | 0.01–0.23 s | 0.23–1.89 s |
| Firefox | 1.62 s | 0.01–1.25 s | 0.29–2.29 s |
| WebKit | 1.17 s | 0.06–0.32 s | 0.22–2.03 s |

The largest download was 4.17 MiB, and the WebAssembly heap reached 104 MiB. With the connection slowed to about 10 Mbit/s, a fresh Chrome opened the largest match in 10.8 s and the next one in 1.8 s.

**What this means for the plan:**
- Cloud9's files can be read from any site: GitHub's raw file server answers with `access-control-allow-origin: *`.
- The browser can build the match list. The `ability_supplement` column in `series.csv` is empty for the one series without ability data, so no folder listing is needed.
- GitHub may limit how fast one address can download. Opening a match takes four files, or two once the list is saved. Nobody has hit a limit in our tests.
- Only the import was tested. Pyodide 0.29.4 has older versions of NumPy, SciPy and scikit-learn than `pyproject.toml` asks for, so features that need them must be tested again. Phones were not tested.
- The made-up matches and everything they need were built in 24 s on the same Mac, without GRID data.

## Risks / Trade-offs

- [Data slipped into an old commit] → Check the whole history before the repo goes public. If something is found, start a clean history. Deleting the file is not enough.
- [The app runs only on our PC] → Follow the README on another PC, starting from an empty folder.
- [Upload problems on the last evening] → Submit on 11 January and use the last day for fixes only.
- [The code leaks] → Change it and deploy again, which locks everyone who used the old one. The spending cap limits what live AI can cost.
- [Cloud9's repo or Pyodide's download address can't be reached] → The made-up matches need neither.
- [The site takes time from the features judges look at] → The made-up demo goes online first, and the drop order above.
- [Judges think the demo is all there is] → The first screen says that it uses made-up matches and links to the video with real ones.

## Open Questions

- None. On 1 January 2027 we decided to publish map shapes without asking the organizers, and confirmed that everyone on the team meets the entry conditions. See `docs/rules-check.md`.
