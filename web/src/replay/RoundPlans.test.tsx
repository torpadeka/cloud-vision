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

it('shows only what is known', async () => {
  await show(1, plans());
  expect(document.querySelectorAll('.round-plans p')).toHaveLength(1);
  cleanup();
  await show(3, plans());
  expect(document.querySelector('.round-plans')).toBeNull();
  cleanup();
  await show(2, plans({ why: 'Plans are off.', groups: [] }));
  expect(document.querySelector('.round-plans')).toBeNull();
});
