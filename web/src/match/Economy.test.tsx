// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen, within } from '@testing-library/react';
import { afterEach, expect, it } from 'vitest';
import type { Buy, Round } from '../data/types';
import { match, round } from '../testing';
import { Economy } from './Economy';

afterEach(cleanup);

const has = (side: 'attack' | 'defense', buy: Buy, loadout: number, money: number) => ({ side, buy, loadout, money });
const bought = (n: number, one: [Buy, number, number], two: [Buy, number, number], winner = '1'): Round =>
  round(n, { winner, teams: { '1': has('attack', ...one), '2': has('defense', ...two) } });
const rounds = [
  bought(1, ['pistol', 4000, 0], ['pistol', 3000, 100], '2'),
  bought(2, ['gun', 20_000, 5000], ['low', 2000, 9000]),
  bought(3, ['gun', 22_000, 6000], ['gun', 10_000, 1000], '2'),
  bought(4, ['gun', 21_000, 7000], ['gun', 25_000, 2000]),
  bought(13, ['pistol', 4000, 0], ['pistol', 4000, 0]),
];
const show = (list = rounds) => render(<Economy match={match({ rounds: list })} order={['1', '2']} />);
const heights = (n: number) => [...screen.getByRole('link', { name: new RegExp(`^Round ${n}\\.`) }).querySelectorAll<HTMLElement>('.mark')].map((m) => parseFloat(m.style.top));

it('draws both teams in every round and opens it', () => {
  show();
  const second = screen.getByRole('link', { name: 'Round 2. Red won. Red: gun round, loadout 20,000, 5,000 left. Blue: low buy, loadout 2,000, 9,000 left.' });
  expect(second.getAttribute('href')).toBe('#/match/s1-1/round/2');
  // The top is 25,000 at 200 pixels.
  expect(heights(2)).toEqual([40, 184]);
  expect(heights(4)[1]).toBe(0);
  expect(document.querySelectorAll('.plot .gun'), 'the line for gun rounds, in both halves').toHaveLength(2);
});

it('breaks the lines at halftime', () => {
  show();
  const halves = [...document.querySelectorAll('.half')];
  expect(halves.map((h) => h.querySelectorAll('a').length)).toEqual([4, 1]);
  expect(halves[0]?.querySelector('path.one')?.getAttribute('d')).toBe('M0.5 168L1.5 40L2.5 24L3.5 32');
});

it('switches to the money left, and to both added up', () => {
  show();
  expect(screen.getByText('14,200 on average')).toBeTruthy();
  fireEvent.click(screen.getByRole('button', { name: 'Money left' }));
  expect(screen.getByText('3,600 on average')).toBeTruthy();
  expect(heights(2)).toEqual([100, 20]);
  expect(document.querySelector('.plot .gun'), 'the line is only about loadout').toBeNull();
  fireEvent.click(screen.getByRole('button', { name: 'Both together' }));
  expect(screen.getByText('17,800 on average')).toBeTruthy();
});

it('counts how the rounds went for each kind of buy, and opens them', () => {
  show();
  const row = (name: string) => within(screen.getByRole('row', { name: new RegExp(`^${name}`) })).getAllByRole('cell');
  const text = (name: string) => row(name).map((c) => c.textContent);
  expect(text('Both had a gun round')).toEqual(['2', '1', '1']);
  expect(text('Only Red had a gun round')).toEqual(['1', '1', '0']);
  expect(text('Only Blue had a gun round')).toEqual(['0', '0', '0']);
  expect(text('Both bought low')).toEqual(['0', '0', '0']);
  expect(text('Pistol rounds')).toEqual(['2', '1', '1']);
  const links = row('Both had a gun round').map((c) => c.querySelector('a')?.getAttribute('href'));
  expect(links).toEqual(['#/rounds?r=s1-1%3A3&r=s1-1%3A4', '#/match/s1-1/round/4', '#/match/s1-1/round/3']);
});
