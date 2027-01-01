// @vitest-environment jsdom
import { act, cleanup, fireEvent, render, screen, within } from '@testing-library/react';
import { afterEach, expect, it, vi } from 'vitest';
import type { PlayerCount, PlayerCounts, WinChances } from '../data/types';
import { match, players, serve } from '../testing';
import { Players } from './Players';

const FILE = 'data/players/s1-1.json';
const chances = (on = true): WinChances => ({ format: 1, id: 's1-1', on, learned: 10, steps: [], rounds: {}, keyRounds: [] });
const counted = (id: string, change: Partial<PlayerCount> = {}): PlayerCount => ({ id, rounds: [1, 2], swing: { points: 0.3, rounds: 2 }, openingWon: [], openingLost: [], trades: [], clutches: [], ...change });
const counts = (change: Partial<PlayerCounts> = {}): PlayerCounts => ({
  format: 1,
  id: 's1-1',
  hasSwing: true,
  players: [
    counted('cat', { openingWon: [{ n: 1, t: 4 }], swing: { points: 12.4, rounds: 2 } }),
    counted('bob', { swing: { points: -6.4, rounds: 1 } }),
    counted('dan'),
    counted('ann', {
      swing: { points: 6.2, rounds: 22 },
      openingWon: [{ n: 1, t: 8 }, { n: 2, t: 9.5 }],
      trades: [{ n: 2, t: 14.25 }, { n: 2, t: 30 }],
      clutches: [{ n: 1, t: 40.5, against: 2, won: true }, { n: 2, t: 50, against: 1, won: false }],
    }),
  ],
  ...change,
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

async function show(files: Record<string, unknown>, win: WinChances | null = chances()) {
  const { answer, asked } = serve(files);
  vi.stubGlobal('fetch', vi.fn(answer));
  const page = (w: WinChances | null) => <Players match={match({ players })} order={['1', '2']} chances={w} />;
  let again = (_: WinChances | null) => {};
  await act(async () => {
    const { rerender } = render(page(win));
    again = (w) => rerender(page(w));
  });
  return { asked, again };
}

const names = () => screen.getAllByRole('rowheader').map((h) => h.firstElementChild?.nextSibling?.textContent);
const row = (name: string) => screen.getByRole('row', { name: new RegExp(`^${name}`) });
const links = (name: string) => within(row(name)).getAllByRole('link').map((a) => [a.textContent, a.getAttribute('href')]);

it('reads the swing with its rounds', async () => {
  await show({ [FILE]: counts() });
  expect(row('ann').textContent).toContain('+6 pointsper round over 22 rounds');
  expect(row('bob').textContent).toContain('−6 pointsper round over 1 round');
  expect(row('dan').textContent).toContain('0 pointsper round');
});

it('opens the rounds of every count with the player brought out, and a clutch when they were alone', async () => {
  await show({ [FILE]: counts() });
  const both = '#/rounds?r=s1-1%3A1&r=s1-1%3A2&sel=pann';
  expect(links('ann')).toEqual([
    ['+6 points', both],
    ['2', both],
    ['2', '#/match/s1-1/round/2?t=14.25&sel=pann'],
    ['1v2 won', '#/match/s1-1/round/1?t=40.5&sel=pann'],
    ['1v1 lost', '#/match/s1-1/round/2?t=50&sel=pann'],
  ]);
  expect(row('ann').textContent).toContain('1 of 2');
  expect(links('dan')).toHaveLength(1);
});

it('lists by team until the coach sorts, and always says what the numbers are not', async () => {
  await show({ [FILE]: counts() });
  expect(names()).toEqual(['ann', 'dan', 'bob', 'cat']);
  fireEvent.click(screen.getByRole('button', { name: 'Round swing' }));
  expect(names()).toEqual(['cat', 'ann', 'dan', 'bob']);
  expect(screen.getByRole('columnheader', { name: 'Round swing' }).getAttribute('aria-sort')).toBe('descending');
  expect(screen.getByText(/describe this match only/).textContent).toContain("can't see utility that did no damage");
  fireEvent.click(screen.getByRole('button', { name: 'Opening duels won' }));
  expect(names()).toEqual(['ann', 'cat', 'dan', 'bob']);
  fireEvent.click(screen.getByRole('button', { name: 'Player' }));
  expect(names()).toEqual(['ann', 'dan', 'bob', 'cat']);
});

it.each([
  ['failed its test', chances(false), 'did not pass its test on Haven'],
  ['was never worked out', null, 'missing until the rounds to watch are worked out'],
])('keeps the other numbers when the win chance %s', async (_, win, why) => {
  await show({ [FILE]: counts({ hasSwing: false, players: counts().players.map((p) => ({ ...p, swing: null })) }) }, win);
  expect(screen.queryByRole('button', { name: 'Round swing' })).toBeNull();
  expect(links('ann')).toHaveLength(4);
  expect(screen.getByText(new RegExp(why))).toBeTruthy();
});

it('adds the swing when the win chance arrives', async () => {
  let ready = false;
  const { asked, again } = await show({ [FILE]: () => counts({ hasSwing: ready }) }, null);
  expect(screen.queryByRole('button', { name: 'Round swing' })).toBeNull();
  ready = true;
  await act(async () => again(chances()));
  expect(screen.getByRole('button', { name: 'Round swing' })).toBeTruthy();
  expect(asked).toHaveLength(2);
});

it('says so when the numbers are not there', async () => {
  await show({});
  expect(screen.getByText('The numbers of each player could not be loaded.')).toBeTruthy();
});
