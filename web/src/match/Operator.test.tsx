// @vitest-environment jsdom
import { act, cleanup, fireEvent, render, screen, within } from '@testing-library/react';
import { afterEach, expect, it, vi } from 'vitest';
import type { OperatorProfile, OperatorSide } from '../data/types';
import { match, players, round, serve } from '../testing';
import { Operator } from './Operator';

const side = (change: Partial<OperatorSide> = {}): OperatorSide => ({ team: '1', side: 'attack', rounds: 12, holders: [], early: [], kills: [], won: [], lost: [], ...change });
const held = side({
  holders: [{ player: 'ann', rounds: [1, 2], won: [2] }],
  early: [{ player: 'ann', place: 'A Main', pos: [0, 0], rounds: 2, times: [{ n: 1, t: 10 }, { n: 2, t: 10 }] }, { player: 'ann', place: null, pos: [900, 0], rounds: 1, times: [{ n: 3, t: 10 }] }],
  kills: [{ player: 'ann', place: 'B Site', pos: [0, 900], rounds: 1, times: [{ n: 2, t: 20.5 }, { n: 2, t: 22 }] }],
  won: [{ n: 2, t: 20.5, killer: 'ann', victim: 'bob', with: 'operator', place: 'B Site' }],
  lost: [{ n: 1, t: 8, killer: 'cat', victim: 'ann', with: 'vandal', place: 'near A' }],
});
const profile = (...sides: OperatorSide[]): OperatorProfile => ({ format: 1, id: 's1-1', hasPlaces: true, sides });

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

async function show(file: OperatorProfile | null) {
  const gear = { ann: { items: ['operator', 'classic'], abilities: {}, loadout: 5000, money: 0 }, dan: { items: ['classic', 'phantom', 'heavyshield'], abilities: {}, loadout: 4000, money: 0 } };
  vi.stubGlobal('fetch', vi.fn(serve(file ? { 'data/operator/s1-1.json': file } : {}).answer));
  await act(async () => {
    render(<Operator match={match({ players, rounds: [1, 2, 3].map((n) => round(n, { gear, plant: null })) })} mapFile="haven" order={['1', '2']} />);
  });
}

const both = '#/rounds?r=s1-1%3A1&r=s1-1%3A2';
const href = (name: string | RegExp) => screen.getByRole('link', { name }).getAttribute('href');

it('shows who started with it, out of all rounds on that side, and how they ended', async () => {
  await show(profile(held, side({ side: 'defense' })));
  expect(href('2 of 12 rounds')).toBe(`${both}&sel=pann`);
  expect(within(screen.getByRole('row', { name: /^ann/ })).getByRole('link', { name: '1' }).getAttribute('href')).toBe('#/match/s1-1/round/2?sel=pann');
  expect(screen.getByText('Nobody started a round with one.')).toBeTruthy();
});

it('says so when a team never had one, instead of empty tables', async () => {
  await show(profile(held, side({ team: '2' }), side({ team: '2', side: 'defense' })));
  expect(screen.getByText('Blue never started a round with an Operator.')).toBeTruthy();
  cleanup();
  await show(profile(side(), side({ team: '2' })));
  expect(screen.getAllByText(/never started a round with an Operator/)).toHaveLength(2);
  expect(screen.queryByRole('table')).toBeNull();
  expect(screen.queryByRole('group', { name: 'Map of Haven' })).toBeNull();
});

it('lists opening duels with who, from where and with what', async () => {
  await show(profile(held));
  const text = (title: string) => screen.getByText((_, e) => e?.className === 'duels' && !!e.textContent?.startsWith(title)).textContent;
  expect(text('Opening duels won')).toBe('Opening duels won: 1Round 2, 1:20: ann killed bob from B Site with Operator');
  expect(text('Opening duels lost')).toBe('Opening duels lost: 1Round 1, 1:32: cat killed ann near A with Vandal');
  expect(screen.getAllByRole('link', { name: 'Round 1, 1:32' })[0]?.getAttribute('href')).toBe('#/match/s1-1/round/1?t=8&sel=pann');
});

it('shows what the others had, without the Operator player', async () => {
  await show(profile(held));
  const row = screen.getByRole('row', { name: /^Round 2 / , hidden: true });
  expect(row.textContent).toBe('Round 221,000dan: Phantom, Heavy Shield');
});

it('shows the holding spots on the map and as a list, and opens their rounds', async () => {
  await show(profile(held));
  const map = screen.getByRole('group', { name: 'Map of Haven' });
  const mark = within(map).getByRole('link', { name: 'ann, A Main, 2 rounds' });
  expect(mark.textContent).toContain('2');
  expect(mark.getAttribute('href')).toBe(`${both}&t=10&sel=pann`);
  expect(within(map).getByRole('link', { name: 'ann, a place without a name, 1 round' }).getAttribute('href')).toBe('#/match/s1-1/round/3?t=10&sel=pann');
  expect(href('2 rounds')).toBe(`${both}&t=10&sel=pann`);

  fireEvent.click(screen.getByRole('button', { name: 'At each Operator kill' }));
  expect(within(map).getAllByRole('link')).toHaveLength(1);
  expect(screen.getByText('2 kills')).toBeTruthy();
  expect(href('Round 2, 1:18')).toBe('#/match/s1-1/round/2?t=22&sel=pann');
});

it('starts with the side that had it most, and can show the others', async () => {
  const other = side({ team: '2', side: 'defense', holders: [{ player: 'bob', rounds: [1], won: [] }], early: [{ player: 'bob', place: 'C Site', pos: [0, 0], rounds: 1, times: [{ n: 1, t: 10 }] }] });
  await show(profile(other, held));
  const choice = screen.getByRole<HTMLSelectElement>('combobox', { name: 'Team and side' });
  expect(choice.selectedOptions[0]?.textContent).toBe('Red on attack');
  fireEvent.change(choice, { target: { value: 'defense 2' } });
  expect(screen.getByRole('link', { name: 'bob, C Site, 1 round' })).toBeTruthy();
  fireEvent.click(screen.getByRole('button', { name: 'At each Operator kill' }));
  expect(screen.getByText('No kill with an Operator.')).toBeTruthy();
});

it('says so when the file is not there', async () => {
  await show(null);
  expect(screen.getByText('The Operator rounds of this match could not be loaded.')).toBeTruthy();
});
