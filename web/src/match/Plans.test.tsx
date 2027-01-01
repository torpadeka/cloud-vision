// @vitest-environment jsdom
import { act, cleanup, render, screen, within } from '@testing-library/react';
import { afterEach, expect, it, vi } from 'vitest';
import type { PlanGroup, TeamPlans } from '../data/types';
import { match, round, serve } from '../testing';
import { Plans } from './Plans';

const ids = (...rounds: number[]) => rounds.map((n) => `s1-1:${n}`);
const group = (change: Partial<PlanGroup> = {}): PlanGroup => ({
  mapFile: 'haven', team: '1', side: 'attack', buy: 'gun', rounds: 12,
  plans: [
    { name: 'Group up toward A', rounds: ids(2, 3, 5, 6), won: ids(3, 6) },
    { name: 'Spread out', rounds: ids(7, 8), won: [] },
    { name: 'Lean C', rounds: ids(9), won: ids(9) },
  ],
  ...change,
});
const plans = (change: Partial<TeamPlans> = {}): TeamPlans => ({ format: 1, id: 's1-1', why: null, sites: ['A', 'B', 'C'], groups: [group()], ...change });

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

async function show(file: TeamPlans | null, map = 'haven') {
  vi.stubGlobal('fetch', vi.fn(serve(file ? { 'data/plans/s1-1.json': file } : {}).answer));
  await act(async () => {
    render(<Plans match={match({ map, rounds: [2, 3, 5, 6, 7, 8, 9].map((n) => round(n)) })} order={['1', '2']} />);
  });
}

const row = (name: string) => screen.getByRole('row', { name: new RegExp(`^${name}`) });
const links = (name: string) => within(row(name)).queryAllByRole('link').map((a) => [a.textContent, a.getAttribute('href')]);

it('shows every count with its total, and opens its rounds at 10 seconds with the team brought out', async () => {
  await show(plans());
  expect(links('Group up toward A')).toEqual([
    ['4 of 12 rounds', '#/rounds?r=s1-1%3A2&r=s1-1%3A3&r=s1-1%3A5&r=s1-1%3A6&t=10&sel=t1'],
    ['2', '#/rounds?r=s1-1%3A3&r=s1-1%3A6&t=10&sel=t1'],
  ]);
  expect(links('Lean C')).toEqual([
    ['1 of 12 rounds', '#/match/s1-1/round/9?t=10&sel=t1'],
    ['1', '#/match/s1-1/round/9?t=10&sel=t1'],
  ]);
});

it('leads to the early signs', async () => {
  await show(plans());
  expect(screen.getByRole('link', { name: 'Early signs of each plan' }).getAttribute('href')).toBe('#/match/s1-1/lineups');
});

it('marks plans seen once or twice', async () => {
  await show(plans());
  expect(row('Spread out').textContent).toContain('2 of 12 rounds' + 'only once or twice');
  expect(row('Lean C').textContent).toContain('only once or twice');
  expect(row('Group up toward A').textContent).not.toContain('only once or twice');
  expect(links('Spread out')).toHaveLength(1);
});

it('keeps round types apart', async () => {
  const pistol = group({ buy: 'pistol', rounds: 1, plans: [{ name: 'Lean A', rounds: ids(2), won: [] }] });
  const low = group({ buy: 'low', rounds: 2, plans: [{ name: 'Lean A', rounds: ids(3, 5), won: [] }] });
  await show(plans({ groups: [group(), low, pistol, { ...pistol, side: 'defense' }] }));
  expect(screen.getByText('2 low buys and 1 pistol round')).toBeTruthy();
  expect(screen.getAllByRole('table')).toHaveLength(4);
  expect(screen.getByText('1 of 1 round', { selector: 'details:not(:has(summary + table + table)) a' })).toBeTruthy();
  expect(screen.getAllByText('No gun rounds.')).toHaveLength(3);
});

it.each([
  ['haven', ['A', 'B', 'C'], '"Other shapes" is everything else.'],
  ['lotus', ['A', 'B', 'C'], '"2-1-2" means 2 defenders closest to A on foot, 1 closest to B and 2 closest to C.'],
  ['ascent', ['A', 'B'], '"3-2" means 3 defenders closest to A on foot, 2 closest to B.'],
])('explains the plans on %s, as what they did', async (map, sites, text) => {
  await show(plans({ sites }), map);
  const said = screen.getByText(/10 seconds after the barriers dropped/).textContent;
  expect(said).toContain(text);
  expect(said).toContain('what they did in this match, not what they will do');
});

it('says why plans are off', async () => {
  await show(plans({ why: 'Plans are off on Bind.', sites: [], groups: [] }));
  expect(screen.getByText('Plans are off on Bind.')).toBeTruthy();
  expect(screen.queryByRole('table')).toBeNull();
});

it('says so when the plans are not there', async () => {
  await show(null);
  expect(screen.getByText('The plans of this match could not be loaded.')).toBeTruthy();
});
