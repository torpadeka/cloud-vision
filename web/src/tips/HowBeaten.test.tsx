// @vitest-environment jsdom
import { act, cleanup, fireEvent, render, screen, within } from '@testing-library/react';
import { afterEach, expect, it, vi } from 'vitest';
import type { Beaten, CounterBrief, PlanTip } from '../data/types';
import { serve } from '../testing';
import { HowBeaten } from './HowBeaten';

const teams = [{ id: '1', name: 'Red', agents: ['jett', 'kay/o'] }, { id: '2', name: 'Blue', agents: ['sova'] }];
const tip = (change: Partial<PlanTip> = {}): PlanTip => ({
  team: '1', side: 'attack', buy: 'gun', plan: 'Group up toward A', missing: 0, here: ['s1-1:3', 's1-1:9'], elsewhere: ['s2-1:4'],
  source: 'team', beaten: 8, games: 4, worked: 9,
  did: [
    { id: 'recon-A', text: 'Recon used near A in the first 20 seconds', beaten: 5, worked: 2, same: false, rounds: ['s1-1:3', 's2-1:4'] },
    { id: 'operator', text: 'One of them started with an Operator', beaten: 4, worked: 4, same: true, rounds: [] },
  ],
  rules: [], noRule: null,
  ended: [{ id: 'planted', text: 'The spike was planted', beaten: 1, worked: 8, same: false, rounds: ['s1-1:3'] }],
  watch: [{ round: 's2-1:4', date: '2026-01-05', teams }, { round: 's1-1:3', date: '2026-01-02', teams }],
  ...change,
});
const file = (...tips: PlanTip[]): Beaten => ({ format: 2, id: 's1-1', why: null, tips });

const brief: CounterBrief = {
  key: 'example', problem: null, canWrite: true,
  lines: [{
    kind: 'Test in practice', text: 'Rehearse using recon near A in the first 20 seconds.',
    facts: ['practice-1'], model: null, rounds: ['s1-1:3', 's2-1:3'],
  }],
};

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

async function ask(found: Beaten | null, more: { plan?: string; side?: PlanTip['side']; ownChoice?: boolean; latest?: boolean; onOpen?: () => void } = {}) {
  const { answer, asked } = serve(found ? { 'data/beaten/s1-1.json': found } : {});
  vi.stubGlobal('fetch', vi.fn(answer));
  render(<HowBeaten game="s1-1" team="1" side="attack" buy="gun" plan="Group up toward A" {...more} />);
  expect(asked, 'nothing is counted before someone asks').toEqual([]);
  await act(async () => void fireEvent.click(screen.getByRole('button', { name: /^How was this beaten/ })));
  return screen.getByRole('dialog');
}
const hrefs = (box: HTMLElement) => within(box).getAllByRole('link').map((a) => [a.textContent, a.getAttribute('href')]);

it('lists the rounds of this match first, and opens every round at 10 seconds', async () => {
  const box = await ask(file(tip()));
  expect(within(box).getByRole('heading', { level: 2 }).textContent).toBe('How "Group up toward A" was beaten');
  expect(hrefs(box)).toEqual([
    ['Round 3', '#/match/s1-1/round/3?t=10&r=s1-1%3A3&r=s1-1%3A9'],
    ['Round 9', '#/match/s1-1/round/9?t=10&r=s1-1%3A3&r=s1-1%3A9'],
    ['1 more round', '#/rounds?r=s2-1%3A4&t=10'],
    ['5 of 8', '#/rounds?r=s1-1%3A3&r=s2-1%3A4&t=10'],
    ['1 of 8', '#/rounds?r=s1-1%3A3&t=10'],
    ['Round 4', '#/match/s2-1/round/4?t=10&r=s2-1%3A4&r=s1-1%3A3'],
    ['Round 3', '#/match/s1-1/round/3?t=10&r=s2-1%3A4&r=s1-1%3A3'],
  ]);
  expect(box.textContent).toContain('Round 4 on 5 Jan 2026, Red against Blue');
  expect(box.textContent).toContain('Red: Jett, KAY/O');
});

it('shows both counts of every fact, and keeps what they did apart from how it ended', async () => {
  const box = await ask(file(tip()));
  expect(box.textContent).toContain('The counts are from 8 rounds in 4 of their games.');
  const [did, ended] = within(box).getAllByRole('table') as [HTMLElement, HTMLElement];
  const rows = (table: HTMLElement) => within(table).getAllByRole('row').slice(1).map((r) => [...r.children].map((c) => c.textContent));
  expect(within(did).getByRole('heading').textContent).toBe('What the defenders did');
  expect(rows(did)).toEqual([
    ['Recon used near A in the first 20 seconds', '5 of 8', '2 of 9'],
    ['One of them started with an Operator', '4 of 8', '4 of 9just as common when it worked'],
  ]);
  expect(within(ended).getByRole('heading').textContent).toBe('How it ended');
  expect(rows(ended)).toEqual([['The spike was planted', '1 of 8', '8 of 9']]);
});

it('names other teams as the source', async () => {
  const box = await ask(file(tip({ source: 'others', beaten: 120, games: 80, here: [], elsewhere: [] })));
  expect(box.textContent).toContain('Not beaten in this match.');
  expect(box.textContent).toContain('so the counts are from other teams with the same plan on this map: 120 rounds in 80 games.');
});

it('opens each lineup just before its throw and keeps drills at ten seconds', async () => {
  const rounds = ['s1-1:3', 's2-1:3'];
  const cue = { kind: 'Spot it' as const, text: 'Look for Sova using Owl Drone from A Main.', rounds, facts: ['spot'], model: null };
  const box = await ask(file(tip({
    sign: { player: 'p', agent: 'sova', ability: 'owl-drone', spot: 1, rounds, followed: rounds, late: [],
      place: 'A Main', times: { 's1-1:3': -14.521, 's2-1:3': 4 } },
    replays: { 's1-1': { date: '2026-01-02', teams: ['Red', 'Blue'] }, 's2-1': { date: '2026-01-05', teams: ['Red', 'Gold'] } },
    brief: { ...brief, lines: [cue, ...brief.lines] },
  })));
  const panel = within(box).getByRole('region', { name: 'Counter tip' });
  expect(hrefs(panel)).toEqual([
    ['Round 3 (2 Jan 2026, Red vs Blue)', '#/match/s1-1/round/3?t=-15.521&r=s1-1%3A3&r=s2-1%3A3'],
    ['Round 3 (5 Jan 2026, Red vs Gold)', '#/match/s2-1/round/3?t=3&r=s1-1%3A3&r=s2-1%3A3'],
    ['Round 3 (2 Jan 2026, Red vs Blue)', '#/match/s1-1/round/3?t=10&r=s1-1%3A3&r=s2-1%3A3'],
    ['Round 3 (5 Jan 2026, Red vs Gold)', '#/match/s2-1/round/3?t=10&r=s1-1%3A3&r=s2-1%3A3'],
  ]);
});

it('names both games when examples share a number and keeps the evidence after an AI failure', async () => {
  const box = await ask(file(tip({ brief })));
  const panel = within(within(box).getByRole('region', { name: 'Counter tip' }));
  expect(panel.getByRole('link', { name: 'Round 3 (s2-1)' }).getAttribute('href')).toBe('#/match/s2-1/round/3?t=10&r=s1-1%3A3&r=s2-1%3A3');
  fireEvent.click(panel.getByRole('button', { name: 'Write with AI' }));
  expect(await panel.findByRole('status')).toBeTruthy();
  expect(panel.getByText(/Rehearse using recon/)).toBeTruthy();
  expect(within(box).getAllByRole('table')).toHaveLength(2);
});

it('labels AI lines, offers another attempt and keeps the fixed note', async () => {
  const box = await ask(file(tip({ brief })));
  const ai = { ...brief, lines: brief.lines.map((line) => ({ ...line, model: 'sample-model', text: 'Try using recon near A in the first 20 seconds.' })) };
  const { answer, asked } = serve({ 'POST api/ai/tips/s1-1/example': ai });
  vi.stubGlobal('fetch', vi.fn(answer));
  fireEvent.click(within(box).getByRole('button', { name: 'Write with AI' }));
  expect(await within(box).findByText(/Written by AI/)).toBeTruthy();
  expect(box.textContent).toContain('sample-model');
  expect(box.textContent).toContain('Ideas to test in practice, not proven counters.');
  expect(within(box).getByRole('button', { name: 'Write again' })).toBeTruthy();
  expect(asked).toEqual(['POST api/ai/tips/s1-1/example']);
});

it('explains what counts mean and gives the practice role once for both drills', async () => {
  const observation = { ...brief.lines[0]!, kind: 'When it was beaten' as const, text: 'Attackers used recon.' };
  const box = await ask(file(tip({ side: 'defense', brief: { ...brief, lines: [observation, ...brief.lines, ...brief.lines] } })), { side: 'defense' });
  const panel = within(within(box).getByRole('region', { name: 'Counter tip' }));
  expect(panel.getByText(/counts alone can't tell us/)).toBeTruthy();
  expect(panel.getByText(/Play as the attackers/)).toBeTruthy();
});

it('shows practice ideas with AI off and keeps the AI button out of static exports', async () => {
  const box = await ask(file(tip({ brief: { ...brief, canWrite: false, problem: 'AI text is off.' } })));
  expect(box.textContent).toContain('AI text is off.');
  expect(box.textContent).toContain('Play as the defenders.');
  expect(box.textContent).toContain('Rehearse using recon');
  expect(within(box).queryByRole('button', { name: /Write/ })).toBeNull();
});

it('says when there is no clear answer, and still lists the rounds', async () => {
  const box = await ask(file(tip({ source: null, beaten: 8, games: 4, did: [], ended: [] })));
  expect(within(box).getByRole('heading', { name: 'No clear answer' })).toBeTruthy();
  expect(box.textContent).toContain('8 beaten rounds could be found: 3 of this team and 5 of other teams. A count needs at least 6 from 2 games, all of this team or all of other teams.');
  expect(within(box).getByRole('heading', { name: 'All rounds that were found' })).toBeTruthy();
  expect(within(box).queryByRole('table')).toBeNull();
  cleanup();
  expect((await ask(file(tip({ source: null, beaten: 0, games: 0, here: [], elsewhere: [], watch: [], did: [], ended: [] })))).textContent).toContain('No beaten round could be found');
});

it.each([tip(), tip({ source: 'others' }), tip({ source: null, did: [], ended: [] })])('always says that these are ideas, not proven counters', async (one) => {
  expect((await ask(file(one))).textContent).toContain('Ideas to test in practice, not proven counters.');
});

it('says what it leaves out', async () => {
  expect((await ask(file(tip({ missing: 2 })), { ownChoice: true })).textContent).toContain('not the games chosen on this page. 2 games of this team are not imported yet and not counted.');
  cleanup();
  expect((await ask(file(tip({ plan: 'Spread out', worked: 0 })), { plan: 'Spread out' })).textContent).toMatch(/It never worked.*"Spread out" is a mix of different setups/);
});

it('explains why there is no tip', async () => {
  expect((await ask({ ...file(), why: 'Plans are off on Bind.' })).textContent).toContain('Plans are off on Bind.');
  cleanup();
  expect((await ask(file())).textContent).toContain("The team didn't use this plan");
  cleanup();
  expect((await ask(null)).textContent).toContain('The rounds could not be loaded.');
});

it('shows a general rule, or that none was found', async () => {
  const rule = 'With two or more defenders near the site at 10 seconds, defense won 52% of rounds, against 47% with fewer (9,664 rounds).';
  const box = await ask(file(tip({ rules: [rule] })));
  expect(within(box).getByRole('heading', { name: 'Over all teams' }).nextElementSibling?.textContent).toBe(rule);
  expect(box.textContent).toContain('It is an average and no promise.');
  cleanup();
  const none = await ask(file(tip({ noRule: 'We tested 11 things. None of them held up as a general rule.' })));
  expect(within(none).queryByRole('heading', { name: 'Over all teams' })).toBeNull();
  expect(none.textContent).toContain('None of them held up as a general rule.');
});

it('closes with its button, beside it, and when a link leads away', async () => {
  for (const close of [
    (box: HTMLElement) => within(box).getByRole('button', { name: 'Close' }),
    (box: HTMLElement) => box,
    (box: HTMLElement) => within(box).getByRole('link', { name: '1 more round' }),
  ]) {
    const box = await ask(file(tip()));
    fireEvent.click(within(box).getByRole('heading', { level: 2 }));
    expect(screen.queryByRole('dialog')).toBeTruthy();
    fireEvent.click(close(box));
    expect(screen.queryByRole('dialog')).toBeNull();
    cleanup();
  }
});

it('keeps its keys away from the replay behind it', async () => {
  const replay = vi.fn();
  window.addEventListener('keydown', replay);
  const box = await ask(file(tip()));
  fireEvent.keyDown(within(box).getByRole('button', { name: 'Close' }), { key: 'ArrowRight' });
  expect(replay).not.toHaveBeenCalled();
  window.removeEventListener('keydown', replay);
});

it('speaks of their latest games where no match is open', async () => {
  const text = (await ask(file(tip()), { latest: true, ownChoice: true })).textContent;
  expect(text).toContain('This counts their latest games on this map, six at most, not the games chosen on this page.');
  expect(text).toMatch(/eaten in the latest game/);
  expect(text).not.toMatch(/open match|this match/);
});

it('says so when nothing that was counted is worth a try', async () => {
  const NOTHING = 'Nothing here to try. Nothing above was more common when the plan was beaten. Watch the rounds instead.';
  const counted = { kind: 'When it was beaten' as const, text: 'In these rounds, defenders used recon near A.', facts: ['beaten-1'], model: null, rounds: ['s1-1:3', 's2-1:3'] };
  const box = await ask(file(tip({ brief: { ...brief, lines: [counted] } })));
  expect(within(box).getByText(NOTHING)).toBeTruthy();
  expect(within(box).getByRole('heading', { level: 3, name: 'Test in practice' })).toBeTruthy();
  cleanup();
  const other = await ask(file(tip({ brief: { ...brief, lines: [counted, ...brief.lines] } })));
  expect(within(other).queryByText(NOTHING)).toBeNull();
  expect(within(other).getAllByRole('heading', { level: 3, name: 'Test in practice' })).toHaveLength(1);
});
