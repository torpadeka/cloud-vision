// @vitest-environment jsdom
import { act, cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, expect, it, vi } from 'vitest';
import type { PlanGroup, TeamPlans } from '../data/types';
import { match, round, serve } from '../testing';
import { useClock } from './clock';
import { RoundPlans } from './RoundPlans';

const group = (team: string, change: Partial<PlanGroup>): PlanGroup => ({ mapFile: 'haven', team, side: 'attack', buy: 'gun', rounds: 1, plans: [{ name: 'Lean A', rounds: ['s1-1:2'], won: [] }], ...change });
const plans = (change: Partial<TeamPlans> = {}): TeamPlans => ({
  format: 1, id: 's1-1', why: null, sites: ['A', 'B', 'C'],
  groups: [group('1', {}), group('1', { buy: 'pistol', plans: [{ name: 'Spread out', rounds: ['s1-1:1'], won: [] }] }), group('2', { side: 'defense', plans: [{ name: 'Heavy C', rounds: ['s1-1:2'], won: [] }] })], ...change,
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

async function show(n: number, file: TeamPlans) {
  const { answer, asked } = serve({ 'data/plans/s1-1.json': file });
  vi.stubGlobal('fetch', vi.fn(answer));
  const rounds = [round(1), round(2), round(3)];
  await act(async () => void render(<RoundPlans match={match({ rounds })} round={rounds[n - 1]!} teams={['1', '2']} />));
  return asked;
}

it('names the plan of both teams in this round, and pauses to show how one was beaten', async () => {
  const asked = await show(2, plans());
  expect([...document.querySelectorAll('.round-plans p > span')].map((s) => s.textContent)).toEqual(['Lean A', 'Heavy C']);
  useClock.setState({ playing: true });
  await act(async () => void fireEvent.click(screen.getByRole('button', { name: 'How was this beaten? Heavy C' })));
  expect(useClock.getState().playing).toBe(false);
  expect(screen.getByRole('dialog')).toBeTruthy();
  expect(asked.at(-1)).toBe('data/beaten/s1-1.json');
});

const rows = () => [...document.querySelectorAll('.round-plans p')].map((p) => [p.querySelector('span')!.textContent, ...[...p.querySelectorAll('button')].map((b) => b.getAttribute('aria-label'))]);
const summary = () => document.querySelector('.round-plans summary')?.textContent;

it('offers similar rounds next to a gun round only', async () => {
  await show(2, plans());
  expect(summary()).toBe('Plans at 10 seconds');
  expect(rows()).toEqual([
    ['Lean A', 'How was this beaten? Lean A', 'Find similar rounds: this round, Red'],
    ['Heavy C', 'How was this beaten? Heavy C'],
  ]);
});

it('asks for the similar rounds of the match, and pauses the clock', async () => {
  const asked = await show(2, plans());
  useClock.setState({ playing: true });
  await act(async () => void fireEvent.click(screen.getByRole('button', { name: 'Find similar rounds: this round, Red' })));
  expect(useClock.getState().playing).toBe(false);
  expect(screen.getByRole('dialog')).toBeTruthy();
  expect(asked).toEqual(['data/plans/s1-1.json', 'data/similar/s1-1.json']);
});

it('shows a gun round without a known plan', async () => {
  await show(1, plans());
  expect(rows()).toEqual([
    ['Spread out', 'How was this beaten? Spread out', 'Find similar rounds: this round, Red'],
  ]);
  cleanup();
  await show(3, plans());
  expect(summary()).toBe('At 10 seconds');
  expect(rows()).toEqual([['No plan known', 'Find similar rounds: this round, Red']]);
  cleanup();
  await show(2, plans({ why: 'Plans are off.', groups: [] }));
  expect(summary()).toBe('At 10 seconds');
  expect(rows()).toEqual([['No plan known', 'Find similar rounds: this round, Red']]);
});

it('stays away without a plan or a gun round, and while the plans load', async () => {
  const low = { side: 'attack' as const, buy: 'low' as const, loadout: 3000, money: 900 };
  const one = round(3, { teams: { '1': low, '2': low } });
  vi.stubGlobal('fetch', vi.fn(serve({ 'data/plans/s1-1.json': plans() }).answer));
  await act(async () => void render(<RoundPlans match={match({ rounds: [one] })} round={one} teams={['1', '2']} />));
  expect(document.querySelector('.round-plans')).toBeNull();
  cleanup();
  vi.stubGlobal('fetch', vi.fn(() => new Promise<Response>(() => {})));
  render(<RoundPlans match={match({ id: 's9-1' })} round={round(1)} teams={['1', '2']} />);
  expect(document.querySelector('.round-plans')).toBeNull();
});
