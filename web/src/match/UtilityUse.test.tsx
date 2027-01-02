// @vitest-environment jsdom
import { act, cleanup, fireEvent, render, screen, within } from '@testing-library/react';
import { afterEach, expect, it, vi } from 'vitest';
import type { Utility, UtilityRow } from '../data/types';
import { cast, match, players, round, serve } from '../testing';
import { UtilityUse } from './UtilityUse';

const row = (change: Partial<UtilityRow> = {}): UtilityRow => ({
  team: '1', side: 'defense', player: 'ann', ability: 'toxic-screen', place: 'B Site', part: 'before', rounds: 2, of: 12,
  throws: [{ n: 1, t: -5 }, { n: 2, t: 12.25 }],
  ...change,
});
const utility = (change: Partial<Utility> = {}): Utility => ({ format: 1, id: 's1-1', hasPlaces: true, rows: [row()], damage: [], ...change });

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

async function show(file: Utility | null) {
  vi.stubGlobal('fetch', vi.fn(serve(file ? { 'data/utility/s1-1.json': file } : {}).answer));
  await act(async () => {
    const casts = [cast('c1', -5, 'ann', 'poison-cloud'), cast('c2', -5, 'ann', 'toxic-screen')];
    render(<UtilityUse match={match({ players, rounds: [round(1, { casts }), round(2, { plant: null })] })} order={['1', '2']} />);
  });
}

const rowOf = (name: RegExp) => screen.getByRole('row', { name });
const links = (name: RegExp) => within(rowOf(name)).getAllByRole('link', { hidden: true }).map((a) => [a.textContent, a.getAttribute('href')]);

it('reads like a sentence, and opens every throw at its moment with the player brought out', async () => {
  await show(utility());
  const text = rowOf(/^Toxic Screen/).textContent;
  expect(text).toContain('Toxic Screen from B Site, before the round');
  expect(text).toContain('ann');
  expect(text).toContain('2 of 12 rounds');
  expect(links(/^Toxic Screen/)).toEqual([
    ['Round 1, 0:05 before the barriers drop', '#/match/s1-1/round/1?t=-5&sel=pann&cast=c2'],
    ['Round 2, 1:28', '#/match/s1-1/round/2?t=12.25&sel=pann'],
  ]);
});

it.each([
  ['early', 'in the first 20 seconds'],
  ['later', 'after 20 seconds'],
  ['planted', 'after the plant'],
] as const)('names the part of the round: %s', async (part, words) => {
  await show(utility({ rows: [row({ part, place: 'near A' })] }));
  expect(rowOf(/^Toxic Screen/).textContent).toContain(`Toxic Screen near A, ${words}`);
});

it('says on flashes that nobody knows who was flashed', async () => {
  await show(utility({ rows: [row(), row({ ability: 'paranoia' })] }));
  expect(rowOf(/^Paranoia/).textContent).toContain('Who was flashed is not recorded');
  expect(rowOf(/^Toxic Screen/).textContent).not.toContain('flashed');
});

it('shows five rows for a team and side until the coach asks for all', async () => {
  await show(utility({ rows: Array.from({ length: 7 }, (_, n) => row({ place: `Place ${n}` })) }));
  expect(screen.getAllByRole('row', { name: /^Toxic Screen/ })).toHaveLength(5);
  fireEvent.click(screen.getByRole('button', { name: 'Show all 7' }));
  expect(screen.getAllByRole('row', { name: /^Toxic Screen/ })).toHaveLength(7);
  expect(screen.getAllByText('No utility used.')).toHaveLength(3);
});

it('shows utility damage apart from weapons, and opens its moments', async () => {
  const hits = [{ n: 1, t: 30.5, ability: 'snake-bite', amount: 100 }, { n: 2, t: 41, ability: 'shock-bolt', amount: 40 }];
  await show(utility({ damage: [{ player: 'ann', amount: 140, hits }, { player: 'bob', amount: 0, hits: [] }] }));
  expect(rowOf(/^ann/).textContent).toContain('140 in 2 rounds');
  expect(links(/^ann/)).toEqual([
    ['Round 1: Snake Bite, 100', '#/match/s1-1/round/1?t=30.5&sel=pann'],
    ['Round 2: Shock Bolt, 40', '#/match/s1-1/round/2?t=41&sel=pann'],
  ]);
  expect(rowOf(/^bob/).textContent).toBe('bob0');
  expect(screen.getByText(/Weapons are not in here/)).toBeTruthy();
});

it('says when places have no names', async () => {
  await show(utility({ hasPlaces: false, rows: [row({ place: null })] }));
  expect(rowOf(/^Toxic Screen from an unknown place/)).toBeTruthy();
  expect(screen.getByText(/Places have no names until the map is built/)).toBeTruthy();
});

it('says so when the utility is not there', async () => {
  await show(null);
  expect(screen.getByText('The utility of this match could not be loaded.')).toBeTruthy();
});
