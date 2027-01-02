## 1. Demo

- [x] 1.1 Let the generator use the Haven map file and make the demo matches there. If the organizers said no, keep the made-up map
- [ ] 1.2 Build the app as plain files with these matches, and publish them on Vercel (GitHub Pages is the backup)
- [ ] 1.3 Prepare and save AI text for the made-up matches, and read every line (written and checked by code, one of us still has to read it)
- [ ] 1.4 Add the "Start here" screen with four links and the video link (the screen is done, and the video's address goes in `web/src/start/video.ts`)
- [x] 1.5 Search the published files for real IDs, names and keys
- [ ] 1.6 Let GitHub Actions build, search the files and deploy, and stop if the search finds something
- [ ] 1.7 Turn on Standard Protection, and check that the address of an older deployment asks for a login
- [ ] 1.8 Check the access code in a function, with one firewall rule that limits tries (#49)
- [ ] 1.9 Add live AI with its limits and a $10 spending cap (#51)
- [ ] 1.10 Open real matches in the browser, with the end date, the switch and the backup message (#50). Needs the map files from #52
- [ ] 1.11 Publish only map files without match content and remove them if the organizers object (#2, #52)
- [ ] 1.12 Just before submitting, leave out whatever of 1.8 to 1.11 doesn't work

## 2. Repo

- [x] 2.1 Agree on the license and add `LICENSE`
- [x] 2.2 Write `check-submission`, including the search through the git history
- [x] 2.3 Write the README: what it is, screenshots, quick start, GRID data steps, optional AI setup, limits, credits
- [x] 2.4 Write `docs/method.md`: import, maps, plans, landings, tips and all test results
- [x] 2.5 Check `.idea` for personal paths and settings, then commit the shared part
- [x] 2.6 Check Riot's current text for fan projects and add the notices it asks for. The public demo and the video use our own drawing, not the official minimaps

## 3. Try it as a stranger

- [ ] 3.1 Follow the README on another PC from an empty folder
- [ ] 3.2 Watch someone use the demo without help, and fix what confuses them

## 4. Video and texts

- [ ] 4.1 Write the script: problem, one round, a throw in 3D, the summary, a tip, how it is built
- [ ] 4.2 Record, cut to under 3 minutes, and upload it as public
- [ ] 4.3 Write the description with the JetBrains tools and what each one did
- [ ] 4.4 Optional: write the workflow story from `docs/build-log.md` for the bonus prize

## 5. Submit

- [ ] 5.1 Read the Official Rules once more: team size, countries and required items
- [ ] 5.2 Run `check-submission`, then make the repo public
- [ ] 5.3 Submit on 11 January, open every link in a private window, and fix problems on 12 January
- [ ] 5.4 After judging ends, stop using the match data and the models made from it. Check that the site no longer opens real matches
