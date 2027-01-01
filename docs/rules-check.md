# Rules check

What the hackathon, the match data license and Riot ask of us. All pages were read on **1 January 2027**. Apart from one short quote and Riot's notices, the rules are in our own words. Read the linked page before relying on a detail.

The event is "Cloud9 x JetBrains: Sky's The Limit Hackathon **2026**", at [cloud9.devpost.com](https://cloud9.devpost.com/). `cloud9-25.devpost.com` is last year's event and has other rules.

**Decided on 1 January 2027:**

- The team agreed to the MIT license.
- Everyone on the team meets the entry conditions.
- Map shapes may be public. We did not ask the organizers.
- The README has both of Riot's notices, and every page of the app has the developer one.
- We don't contact Riot for now. Tasks 2.6 and 2.7 in `prepare-submission` stay open.

## Official Rules

Source: [cloud9.devpost.com/rules](https://cloud9.devpost.com/rules). If another hackathon page disagrees, the rules win (section 11).

| Topic | What the rules say | Section |
| --- | --- | --- |
| Team size | No maximum is given. A team names one representative, who submits for everyone | 3, 4 |
| Age | Every member must have reached the age of majority where they live when the team enters | 3 |
| Countries | Open worldwide, except where US or local law forbids taking part or getting a prize. Named examples: Brazil, Quebec, Russia, Crimea, Cuba, Iran, North Korea, and countries under full US sanctions. It is about where a member lives | 3 |
| Conflicts | Not open to staff or agents of Cloud9, Devpost, JetBrains or GRID, to judges, or to their close family and household | 3 |
| Own work | The entry must be the team's own work and belong only to the team. Open-source parts are fine if we follow their licenses | 4 |
| Riot | Projects that use Riot's games must follow Riot's [developer policies](https://developer.riotgames.com/policies/general) | 4 |
| Deadline | 12 January 2027, 11:00 PT (13 January, 02:00 WIB) | 1 |
| Judging | 27 January to 3 February 2027, both 15:00 PT. The project must stay free and open to test until it ends | 1, 4 |

### Required items

Sources: section 4 of the rules and [Submission Specifics](https://cloud9.devpost.com/details/submission-specifics).

- [ ] Public repo on GitHub, GitLab or Bitbucket, with all source code, assets and instructions
- [ ] Open-source license file at the root. "This license should be detectable and visible at the top of the repository page" (section 4)
- [ ] At least one JetBrains tool used. Committing `.idea`, `.junie` or `.air` is encouraged
- [ ] Link to a working demo for a website, otherwise a build the judges can open. A private site needs login details in the testing instructions
- [ ] Text description of the features, the JetBrains tools and what each one did
- [ ] Method write-up: our approach and how it solves the category's problem
- [ ] YouTube video, public and **shorter** than 3 minutes, that shows the project working. No third-party trademarks, music or other material without permission
- [ ] One category: VALORANT Tactical Scouting, Utility Placement & Operator Profiler
- [ ] At least one useful insight backed by data, with its evidence, such as the number of rounds (Submission Specifics, category 1)
- [ ] Everything in English, or with an English translation
- [ ] Optional bonus prize: a link to the AI workflow story

## License

MIT fits the rules. They ask for an open-source license that GitHub can detect, and name no particular one. Keep `LICENSE` as the plain MIT text, because extra text can stop GitHub from detecting it. What it doesn't cover belongs in the README.

**Dependencies.** Checked every package in `uv.lock` on PyPI and every one in `web/package-lock.json`. None uses the GPL, LGPL or AGPL.

| Part | Licenses |
| --- | --- |
| Python packages | MIT, BSD, Apache-2.0, PSF-2.0, 0BSD and CC0 terms. orjson also has MPL-2.0 parts |
| Web packages in the built app | MIT only (React, React DOM, Scheduler, Zustand) |
| Web tools used only to build and test | MIT, MIT-0, Apache-2.0, BSD, ISC, BlueOak, CC0. lightningcss is MPL-2.0 |
| Mona Sans, in the repo | SIL OFL 1.1. It keeps its own license, which is in `web/src/fonts/LICENSE.txt` |

MPL-2.0 covers changes to those packages' own files. We install them unchanged, so our code can be MIT. A published build contains React, Zustand and Mona Sans, so it has to include their license texts.

**Match data.** The [data license](https://github.com/cloud9esports/stl-hackathon-2026-grid-starter/blob/main/LICENSE.md) lets us keep the rights to our own code (section 5). It forbids commercial use of anything made from the data (section 3b), but MIT allows commercial use. So real map shapes must not fall under MIT, even if the organizers let us publish them.

The README says what the license doesn't cover.

## Map shapes

The data license counts a derived dataset as Data only if the original content is still in it or can be rebuilt from it (section 1). A map file has neither, which points to yes. But section 3a also bans sharing any derivative, and section 6 ends our rights when judging ends. Any use the license doesn't allow needs written permission from Cloud9 through the official organizer channels (section 9).

**Question, not sent.** We decided not to ask, because other websites use these maps too. That doesn't answer the license question: this license is about shapes built from this data, and other sites may have other sources or permission. If we change our mind, send this with "Email the hackathon manager" on the [hackathon page](https://cloud9.devpost.com/), so the answer is in writing:

> Subject: May map shapes built from many GRID games be public?
>
> Hi! We're building a VALORANT scouting tool for Category 1 of Sky's The Limit 2026, and have one question about the data license. Could you pass it on to Cloud9 if they need to decide?
>
> May we publish map shapes that we built from the hackathon data, in our public GitHub repo and our public demo, and leave them there after judging ends?
>
> Each map combines player positions from at least 18 games. The file holds the outline, floor heights on a 50 cm grid, boxes, bomb sites, walking distances, and which site players in each area usually went on to attack. It also has the number of games used and our accuracy results. It has no players, teams, matches, times or single positions, and no match can be rebuilt from it. We would mark the files as non-commercial and keep them out of our open-source license.
>
> We ask because section 1 of the license seems to allow this, while section 3(a) also mentions "any derivative". Until we hear from you, we only publish a made-up map.
>
> Thank you!

Summit is left out, because its map comes from only 3 games.

## Riot

**[Developer policies](https://developer.riotgames.com/policies/general)**, last updated 29 May 2025. The Official Rules point to this page. It asks for this text where players can easily see it:

> [Your product] isn't endorsed by Riot Games and doesn't reflect the views or opinions of Riot Games or anyone officially involved in producing or managing Riot Games properties. Riot Games, and all associated properties are trademarks or registered trademarks of Riot Games, Inc.

**[Legal Jibber Jabber](https://www.riotgames.com/en/legal)**, the fan project policy, last updated August 2018. It asks for this text on shared projects:

> [The title of your Project] was created under Riot Games' "Legal Jibber Jabber" policy using assets owned by Riot Games. Riot Games does not endorse or sponsor this project.

Where we stand:

- The README has both texts with our name in them.
- In the app, the first text is at the foot of every page. The replay has no foot, so there it opens with "Riot's notice".
- The fan policy allows free community projects, but section 3 says not to use Riot's IP, maps included, in games or apps. Its notice alone doesn't give us permission.
- The developer policies ask to register every product. The [VALORANT page](https://developer.riotgames.com/docs/valorant) asks this even of products that don't use Riot's API, if they serve players.
- The VALORANT page lists scouting, meaning an opponent's stats before a match, among uses Riot won't approve. The hackathon asks for exactly that with GRID data. Only Riot can say whether its rule covers us (task 2.7 in `prepare-submission`).
- Riot can stop a fan project at any time.
