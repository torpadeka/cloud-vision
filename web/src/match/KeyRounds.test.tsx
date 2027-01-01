// @vitest-environment jsdom
import { act, cleanup, render, screen } from '@testing-library/react';
import { afterEach, expect, it, vi } from 'vitest';
import type { WinChances } from '../data/types';
import { match, serve } from '../testing';
import { comesSoon, KeyRounds } from './KeyRounds';
import { useWinChances } from './useWinChances';

const FILE = 'data/win-chances/s1-1.json';
const chances = (change: Partial<WinChances> = {}): WinChances => ({
  format: 1,
  id: 's1-1',
  on: true,
  learned: 30446,
  steps: [{ from: 60, moments: 900, said: 65, won: 590 }, { from: 70, moments: 3000, said: 75, won: 2251 }],
  rounds: {},
  keyRounds: [
    { id: 's1-1:2', n: 2, t: 48.125, why: 'swing', team: '2', swing: 0.5, text: 'bob killed ann in a 1v2. Blue went from 20% to 70%.' },
    { id: 's1-1:1', n: 1, t: 0, why: 'comeback', team: '1', swing: 0.3, text: 'Red won from 12%, in a 5v5.' },
  ],
  ...change,
});

afterEach(() => {
  cleanup();
  vi.useRealTimers();
  vi.unstubAllGlobals();
});

function Page({ madeUp, hasServer }: { madeUp: boolean; hasServer: boolean }) {
  const opened = match({ madeUp });
  return <KeyRounds match={opened} order={['1', '2']} chances={useWinChances(opened.id, comesSoon(opened, hasServer))} hasServer={hasServer} />;
}

async function show(files: Record<string, unknown>, { madeUp = false, hasServer = true } = {}) {
  const { answer, asked } = serve(files);
  vi.stubGlobal('fetch', vi.fn(answer));
  await act(async () => void render(<Page madeUp={madeUp} hasServer={hasServer} />));
  return asked;
}

it('lists the key rounds in the order of the file, and each opens at its moment', async () => {
  await show({ [FILE]: chances() });
  const links = screen.getAllByRole('link');
  expect(links.map((a) => a.getAttribute('href'))).toEqual(['#/match/s1-1/round/2?t=48.125', '#/match/s1-1/round/1']);
  expect(links[0]?.textContent).toBe('Round 2at 0:52bob killed ann in a 1v2. Blue went from 20% to 70%.');
});

it('says what the chance is made of, with counts', async () => {
  await show({ [FILE]: chances() });
  expect(screen.getByText(/comes from 30,446 rounds of other matches/).textContent).toContain('When it gave attackers 70 to 80%, they won 2,251 of 3,000 times.');
});

it('hides the rounds where the test failed, and says why', async () => {
  await show({ [FILE]: chances({ on: false, steps: [], keyRounds: [] }) });
  expect(screen.getByText(/did not pass its test on Haven/)).toBeTruthy();
  expect(screen.queryByRole('link')).toBeNull();
});

it.each([
  ['a real match', { madeUp: false }, 'Not worked out for this match yet.'],
  ['a page without a server', { madeUp: true, hasServer: false }, 'They were not saved with this page.'],
])('says why they are missing on %s, and asks only once', async (_, options, text) => {
  vi.useFakeTimers();
  const asked = await show({}, options);
  expect(screen.getByText(new RegExp(text))).toBeTruthy();
  await act(() => vi.advanceTimersByTimeAsync(20_000));
  expect(asked).toEqual([FILE]);
});

it('shows them as soon as the app has worked out a made-up match', async () => {
  vi.useFakeTimers();
  let ready = false;
  const asked = await show({ [FILE]: () => (ready ? chances() : undefined) }, { madeUp: true });
  expect(screen.getByText(/still working them out/)).toBeTruthy();
  ready = true;
  await act(() => vi.advanceTimersByTimeAsync(5000));
  expect(screen.getAllByRole('link')).toHaveLength(2);
  await act(() => vi.advanceTimersByTimeAsync(20_000));
  expect(asked).toHaveLength(2);
});

it('treats a damaged file as missing', async () => {
  await show({ [FILE]: { ...chances(), keyRounds: [{ n: 'x' }] } });
  expect(screen.getByText(/Not worked out for this match yet/)).toBeTruthy();
});
