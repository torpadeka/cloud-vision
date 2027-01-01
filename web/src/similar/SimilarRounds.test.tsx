// @vitest-environment jsdom
import { act, cleanup, fireEvent, render, screen, within } from '@testing-library/react';
import { afterEach, expect, it, vi } from 'vitest';
import type { MatchSimilar, NearRound, PlanSimilar, Similar } from '../data/types';
import { serve } from '../testing';
import { type Asked, SimilarRounds } from './SimilarRounds';

const teams = [{ id: '7', name: 'Red', agents: ['jett', 'kay/o'] }, { id: '8', name: 'Blue', agents: ['sova'] }];
const near = (round: string, apart = 5.3): NearRound => ({ round, apart, date: '2026-01-05', teams });
const similar = (change: Partial<Similar> = {}): Similar => ({
  from: 's1-1:7', closest: 50, closestLost: 21, teams: 34, usual: { rounds: 6000, lost: 3060 },
  lost: [near('a-1:4'), near('b-1:12', 6)], won: [near('c-1:2')], ...change,
});
const TEST = { rounds: 4926, agree: 2931, site: 'C', base: 2123 };
const plan: Asked = { of: 'plan', team: '1', side: 'attack', plan: 'Group up toward C', games: ['s2-1', 's1-1'] };
const round: Asked = { of: 'round', match: 's1-1', round: 's1-1:7', team: '1', name: 'Home' };
const planFile = (change: Partial<PlanSimilar> = {}, one: Partial<Similar & { side: 'attack' | 'defense' }> = {}): PlanSimilar => ({
  format: 1, team: '1', games: ['s1-1', 's2-1'], why: null, test: TEST, plans: [{ ...similar(), side: 'attack', plan: 'Group up toward C', ...one }], ...change,
});
const matchFile = (change: Partial<MatchSimilar> = {}): MatchSimilar => ({
  format: 1, id: 's1-1', why: null, test: TEST,
  rounds: [{ ...similar({ from: 's1-1:7', closestLost: 3 }), team: '2', side: 'defense' }, { ...similar(), team: '1', side: 'attack' }], ...change,
});
const PLANS = 'data/similar-plans/1_s1-1_s2-1.json';
const MATCH = 'data/similar/s1-1.json';

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

async function ask(asked: Asked, files: Record<string, unknown>) {
  const server = serve(files);
  vi.stubGlobal('fetch', vi.fn(server.answer));
  render(<SimilarRounds asked={asked} />);
  expect(server.asked, 'nothing is loaded before someone asks').toEqual([]);
  await act(async () => void fireEvent.click(screen.getByRole('button', { name: /^Find similar rounds/ })));
  return screen.getByRole('dialog');
}
const hrefs = (box: HTMLElement) => within(box).getAllByRole('link').map((a) => [a.textContent, a.getAttribute('href')]);
const headings = (box: HTMLElement) => within(box).getAllByRole('heading').map((h) => h.textContent);

const LIST = '&r=a-1%3A4&r=b-1%3A12&r=c-1%3A2';
const NEAR = [
  ['Round 4', `#/match/a-1/round/4?t=10&sel=t7${LIST}`],
  ['Round 12', `#/match/b-1/round/12?t=10&sel=t7${LIST}`],
  ['Round 2', `#/match/c-1/round/2?t=10&sel=t7${LIST}`],
  ['Open all 3 together with the round they are compared to', '#/rounds?r=s1-1%3A7&r=a-1%3A4&r=b-1%3A12&r=c-1%3A2&t=10'],
];

it('compares a plan with their most typical round of it, and lists lost rounds first', async () => {
  const box = await ask(plan, { [PLANS]: planFile() });
  expect(headings(box)).toEqual(['Rounds like "Group up toward C"', 'The 2 closest lost rounds', 'The closest won round']);
  expect(box.textContent).toContain('Compared with their most typical round of this plan: Round 7.');
  expect(hrefs(box)).toEqual([['Round 7', '#/match/s1-1/round/7?t=10&sel=t1'], ...NEAR]);
  expect(box.textContent).toContain('Round 4 on 5 Jan 2026, Red against Blue5.3 m apart per player on averageRed: Jett, KAY/OBlue: Sova');
  expect(box.textContent).toContain('6.0 m apart');
});

it('compares one round of one team', async () => {
  const box = await ask(round, { [MATCH]: matchFile() });
  expect(headings(box)[0]).toBe('Rounds like this one');
  expect(box.textContent).not.toContain('most typical');
  expect(box.textContent).toContain('Lost 21 of the 50 closest rounds');
  expect(hrefs(box)).toEqual(NEAR);
});

it('sets what others lost next to what is usual, and says what was tested', async () => {
  const text = (await ask(plan, { [PLANS]: planFile() })).textContent;
  expect(text).toContain('Lost 21 of the 50 closest rounds, by 34 teams. Usually, teams lose 51% of gun rounds on attack on this map (3,060 of 6,000).');
  expect(text).toContain('Every game with this team is left out, and only gun rounds count.');
  expect(text).toContain("doesn't predict anything");
  expect(text).toContain('On this map, the 15 closest attack rounds agreed on the plant site 60% of the time. Always naming C would be right 43% of the time.');
  expect(text).not.toContain('Only attack rounds were tested.');
});

it('says on defense that only attack rounds were tested', async () => {
  const text = (await ask({ ...plan, side: 'defense' }, { [PLANS]: planFile({}, { side: 'defense' }) })).textContent;
  expect(text).toContain('gun rounds on defense on this map');
  expect(text).toContain('Only attack rounds were tested.');
});

it('says when no lost or no won round is there', async () => {
  const box = await ask(plan, { [PLANS]: planFile({}, { lost: [], won: [] }) });
  expect(headings(box).slice(1)).toEqual(['Closest lost rounds', 'Closest won rounds']);
  expect(box.textContent).toContain('There is no lost round to show.');
  expect(box.textContent).toContain('There is no won round to show.');
  expect(hrefs(box)).toEqual([['Round 7', '#/match/s1-1/round/7?t=10&sel=t1']]);
});

it.each([
  ['a file that is missing', plan, {}, 'The rounds could not be loaded. Check that CloudVision is still running.'],
  ['a file for other games', plan, { [PLANS]: planFile({ games: ['s1-1'] }) }, 'The rounds could not be loaded.'],
  ['a feature that is off', plan, { [PLANS]: planFile({ why: 'Similar rounds are off on Bind.', plans: [] }) }, 'Similar rounds are off on Bind.'],
  ['a plan without an entry', plan, { [PLANS]: planFile({ plans: [] }) }, 'There is no round of this plan to compare in these games.'],
  ['a round without an entry', { ...round, round: 's1-1:8' }, { [MATCH]: matchFile() }, "This round can't be compared."],
  ['no rounds of other teams', plan, { [PLANS]: planFile({}, { closest: 0, closestLost: 0, teams: 0, lost: [], won: [] }) }, 'There are no rounds of other teams on this map to compare with.'],
] satisfies [string, Asked, Record<string, unknown>, string][])('explains %s', async (_, asked, files, words) => {
  expect((await ask(asked, files)).textContent).toContain(words);
});

it('shows that it is loading', async () => {
  vi.stubGlobal('fetch', vi.fn(() => new Promise<Response>(() => {})));
  render(<SimilarRounds asked={round} />);
  fireEvent.click(screen.getByRole('button', { name: 'Find similar rounds: this round, Home' }));
  expect(screen.getByRole('status').textContent).toContain('Looking through the rounds.');
});
