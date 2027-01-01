## 1. Plans

- [ ] 1.1 Name plans on Haven with the rules from section 14.5, with a test for every rule
- [ ] 1.2 Name plans on other maps from the learned areas
- [ ] 1.3 Count plans per side and round type, and compare with section 14.6

## 2. Utility

- [ ] 2.1 Count utility by team, player, ability, area and part of the round
- [ ] 2.2 Add utility damage per player
- [ ] 2.3 Build the utility table with links to heatmap, replay and 3D

## 3. Player impact

- [x] 3.1 Build the win-chance training table from all imported maps
- [x] 3.2 Train the four models by series and store the check results
- [x] 3.3 Compute round swing, with the test that nothing gets lost
- [x] 3.4 Count opening duels, trades and clutches, with tests for close timings
- [x] 3.5 Find the key rounds and write their one-line reason
- [x] 3.6 Build the player table

## 4. Operator

- [ ] 4.1 Count Operator rounds, holding spots, duels and team buys
- [ ] 4.2 Build the Operator page with 2D and 3D spots

## 5. AI text

- [ ] 5.1 Build facts with ID, sentence, numbers, names and rounds
- [x] 5.2 Write one adapter for OpenAI-style services with a fixed answer shape, and treat every failure as "no AI text"
- [x] 5.3 Write the checks for facts, numbers, names and banned claims, and test them with bad answers on purpose
- [ ] 5.4 Save and reuse texts with the model's name, and add "Write again" and the version without AI
- [ ] 5.5 Compare three or four models on five real matches: lines kept, lines removed, time and real cost. Read every kept line against its rounds, then suggest one model

## 6. AI settings

- [x] 6.1 Read `.env`, add `.env.example` without a key, and save app settings in the output folder
- [x] 6.2 Build the settings page: service, address, key, model list with prices, and the test
- [x] 6.3 Protect the key: last four characters only, removed with a new address, changes only from our own page, https only. Test each one
- [x] 6.4 Ask OpenRouter for no storage and no training, with a test that checks every request
- [x] 6.5 Try it with OpenRouter and with one model running on the PC

## 7. Summary page

- [ ] 7.1 Build the page in the order from the spec
- [ ] 7.2 Extend the sample matches with an Operator round, a clutch, a trade and a comeback, and train their win-chance model on extra made-up games

## 8. Check

- [ ] 8.1 Confirm all ten Haven plan counts match section 14.6
- [x] 8.2 Confirm the win-chance check passes on every map with at least 50 games
- [ ] 8.3 Click every number on one match page and confirm it opens the right rounds
- [ ] 8.4 Turn off AI and confirm the page is complete
