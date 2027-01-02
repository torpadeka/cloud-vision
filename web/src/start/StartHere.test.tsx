// @vitest-environment jsdom
import { act, cleanup, render, screen, within } from '@testing-library/react';
import { afterEach, beforeEach, expect, it, vi } from 'vitest';
import { App } from '../App';
import type { Start } from '../data/types';
import { catalog, serve, series, status } from '../testing';
import { StartHere } from './StartHere';

const MADE_UP = catalog(series('demo-1', { madeUp: true, games: [{ id: 'demo-1-1', n: 1, map: 'foundry', mapFile: 'foundry', score: [13, 7], ready: true, whyNot: null }] }));
const START: Start = {
  format: 1,
  round: { match: 'demo-1-1', n: 13, t: 20.504, text: 'Red won from 19%, in a 3v4.', learned: 4807 },
  throw: { match: 'demo-1-1', n: 2, cast: 'c7', t: 31.2, player: 'ann', ability: 'Snake Bite', amount: 50, hurt: 2 },
  summary: { match: 'demo-1-1' },
  tip: { team: '1', name: 'Red', map: 'foundry', side: 'attack', plan: 'Lean A', beaten: 6, worked: 1 },
};

beforeEach(() => vi.stubGlobal('scrollTo', vi.fn()));
afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  window.location.hash = '';
});

async function open(files: Record<string, unknown>) {
  const { answer, asked } = serve({ 'data/catalog.json': MADE_UP, ...files });
  vi.stubGlobal('fetch', vi.fn(answer));
  await act(async () => void render(<App />));
  return asked;
}

it('leads to four things in the public demo, each at its moment', async () => {
  await open({ 'data/start.json': START });
  expect(screen.getByRole('heading', { level: 1 }).textContent).toBe('Start here');
  expect(screen.getByText('All matches here are made up.')).toBeTruthy();
  const links = within(await screen.findByRole('list', { name: 'Four things to try' })).getAllByRole('link');
  expect(links.map((a) => a.getAttribute('href'))).toEqual([
    '#/match/demo-1-1/round/13?t=20.504',
    '#/match/demo-1-1/round/2?t=31.2&cast=c7',
    '#/match/demo-1-1',
    '#/scouting?team=1&map=foundry&side=attack&plan=Lean+A&tip=true',
  ]);
  expect(links[0]!.textContent).toContain('The round with the biggest swing: Red won from 19%, in a 3v4. The chance comes from 4,807 rounds of other matches.');
  expect(links[1]!.textContent).toContain('Snake Bite by ann, which hurt 2 opponents.');
  expect(links[3]!.textContent).toContain('Red played "Lean A" on Foundry and lost 6 of 7 gun rounds with it.');
  expect(screen.getByRole('heading', { level: 2, name: 'All matches' })).toBeTruthy();
});

it('leaves out what the demo has no example for, and works without the file', async () => {
  await open({ 'data/start.json': { ...START, throw: null, tip: null } });
  expect(within(await screen.findByRole('list', { name: 'Four things to try' })).getAllByRole('link')).toHaveLength(2);
  cleanup();
  await open({});
  expect(screen.getByText('All matches here are made up.')).toBeTruthy();
  expect(screen.queryByRole('list', { name: 'Four things to try' })).toBeNull();
  expect(screen.getByRole('link', { name: /Foundry/ })).toBeTruthy();
});

it('is not on a computer that runs the app', async () => {
  const asked = await open({ 'api/status': status(), 'data/start.json': START });
  expect(screen.getByRole('heading', { level: 1 }).textContent).toBe('Matches');
  expect(asked.some((a) => a.includes('start.json'))).toBe(false);
});

it('never says that real matches are made up', async () => {
  await open({ 'data/catalog.json': catalog(series('demo-1', { madeUp: true }), series('s1')), 'data/start.json': START });
  expect(screen.getByRole('heading', { level: 1 }).textContent).toBe('Matches');
  expect(screen.queryByText('All matches here are made up.')).toBeNull();
});

it('links the video once there is one', () => {
  vi.stubGlobal('fetch', vi.fn(serve({}).answer));
  render(<StartHere catalog={MADE_UP} video="" />);
  expect(screen.getByText(/A video with real matches follows/)).toBeTruthy();
  cleanup();
  render(<StartHere catalog={MADE_UP} video="https://youtu.be/x" />);
  expect(screen.getByRole('link', { name: 'Watch the video with real matches' }).getAttribute('href')).toBe('https://youtu.be/x');
});
