// @vitest-environment jsdom
import { act, cleanup, render, screen, within } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { App } from '../App';
import type { SiteChances } from '../data/types';
import { catalog, drawing, match, played, players, serve, series, status } from '../testing';
import { useClock } from './clock';

/** `played` plants on A after 30 seconds. */
const chances = (rounds: SiteChances['rounds'], change: Partial<SiteChances> = {}): SiteChances => ({
  format: 1,
  id: 's1-1',
  map: 'haven',
  sites: ['A', 'B'],
  learned: 5731,
  test: { rounds: 5208, right: 3354, counting: 3218, sure: 2150, sureRight: 1806, weak: { site: 'B', found: 228, planted: 737 } },
  rounds,
  planted: { '1': 'A' },
  ...change,
});

const UNSURE = [50, 50];
const A = [80, 20];
const B = [20, 80];

const files = (values: number[][], round = {}) => ({
  'data/catalog.json': catalog(series('s1')),
  'data/games/s1-1.json': match({ players, rounds: [played(1, round), played(2)] }),
  'data/drawings/haven.json': drawing(),
  'data/site-chances/s1-1.json': chances({ '1': values }),
});

beforeEach(() => {
  window.scrollTo = vi.fn();
  vi.spyOn(HTMLCanvasElement.prototype, 'getContext').mockReturnValue(null);
});
afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});

async function open(served: Record<string, unknown>) {
  window.location.hash = '#/match/s1-1/round/1';
  const { answer, asked } = serve(served);
  vi.stubGlobal('fetch', vi.fn(answer));
  render(<App />);
  await screen.findByRole('group', { name: /^Map of/ });
  // Let the file arrive, or fail to.
  await act(() => new Promise((done) => setTimeout(done, 0)));
  return { asked };
}

const seek = (time: number) => act(() => useClock.getState().seek(time));
const meter = () => screen.getByRole('group', { name: 'Site meter' });
const says = (text: string | RegExp) => within(meter()).queryByText(text);
const steps = () =>
  within(within(meter()).getByRole('list', { name: 'Every 5 seconds' }))
    .queryAllByRole('listitem')
    .map((li) => li.textContent?.replace(/^.*?\d+ s: /, ''));
const bars = () => {
  const list = within(meter()).queryByRole('list', { name: 'Chance for each site' });
  return list && within(list).getAllByRole('listitem').map((li) => li.textContent);
};
const go = (hash: string) =>
  act(async () => {
    window.location.hash = hash;
    window.dispatchEvent(new HashChangeEvent('hashchange'));
    await new Promise((done) => setTimeout(done, 0));
  });

describe('the site meter', () => {
  it('names a site from 70%, and not at 69%', async () => {
    await open(files([[69, 31], [70, 30]]));
    expect(says('If they plant')).toBeTruthy();
    expect(says("Can't tell yet")).toBeTruthy();
    expect(bars()).toEqual(['A69%', 'B31%']);
    seek(5);
    expect(says('Looks like A')).toBeTruthy();
    expect(bars()).toEqual(['A70%', 'B30%']);
  });

  it('changes exactly every 5 seconds', async () => {
    await open(files([UNSURE, A, B]));
    seek(4.999);
    expect(says("Can't tell yet")).toBeTruthy();
    expect(says('As the barriers drop')).toBeTruthy();
    seek(5);
    expect(says('Looks like A')).toBeTruthy();
    expect(says('After 5 s')).toBeTruthy();
    seek(9.999);
    expect(says('Looks like A')).toBeTruthy();
    seek(10);
    expect(says('Looks like B')).toBeTruthy();
    expect(says('After 10 s')).toBeTruthy();
  });

  it('never shows a later value before its time', async () => {
    await open(files([UNSURE, A, B]));
    expect(steps()).toEqual(["can't tell"]);
    expect(meter().textContent).not.toMatch(/80%|Looks like|5 s: [AB]/);
    seek(7);
    expect(steps()).toEqual(["can't tell", 'A']);
    seek(-3);
    expect(steps()).toEqual([]);
    expect(says('Starts when the barriers drop')).toBeTruthy();
    expect(bars()).toBeNull();
  });

  it.each([
    ['from when it did', [UNSURE, B, UNSURE, A, A, A], 'It pointed to A from 15 s on'],
    ['another site', [A, B], 'It pointed to B before that'],
    ['lost it', [UNSURE, A, UNSURE], "It pointed to A at 5 s, then couldn't tell"],
    ['never', [UNSURE, UNSURE], 'It never pointed to A'],
  ])('shows the real site at the plant and stops: %s', async (_, values, sentence) => {
    await open(files(values));
    seek(30);
    expect(says('Planted on A')).toBeTruthy();
    expect(says(sentence)).toBeTruthy();
    expect(says('If they plant')).toBeNull();
    expect(bars()).toBeNull();
    expect(steps()).toHaveLength(values.length);
    seek(50);
    expect(says('Planted on A')).toBeTruthy();
  });

  it('knows the site on a map without a drawing', async () => {
    await open({ ...files([UNSURE, A]), 'data/drawings/haven.json': undefined });
    seek(30);
    expect(says('Planted on A')).toBeTruthy();
  });

  it('says only that they planted when the data does not say where', async () => {
    await open({ ...files([A], { plant: { t: 30, player: 'ann', pos: null } }), 'data/site-chances/s1-1.json': chances({ '1': [A] }, { planted: {} }) });
    seek(30);
    expect(says('Planted')).toBeTruthy();
    expect(says(/pointed/)).toBeNull();
  });

  it('waits for a plant that comes after the round is decided', async () => {
    await open(files([UNSURE, A, A, A], { decided: 24, plant: { t: 30, player: 'ann', pos: [3400, 0] } }));
    seek(24);
    expect(says('The round ended before a plant')).toBeTruthy();
    expect(bars()).toBeNull();
    seek(30);
    expect(says('Planted on A')).toBeTruthy();
    expect(says('It pointed to A from 5 s on')).toBeTruthy();
  });

  it('says so when the round ended without a plant', async () => {
    await open(files([UNSURE, A], { plant: null, decided: 40 }));
    seek(39.9);
    expect(says('Looks like A')).toBeTruthy();
    seek(40);
    expect(says('The round ended before a plant')).toBeTruthy();
    expect(bars()).toBeNull();
  });

  it('always names the site it misses most, and explains how good it is with counts', async () => {
    await open(files([UNSURE]));
    expect(says('Misses B most: found 228 of 737 plants there')).toBeTruthy();
    const text = meter().textContent;
    expect(text).toContain('At 20 s it was right in 3,354 of 5,208 (64%) rounds.');
    expect(text).toContain('Counting players near each site was right in 3,218 of 5,208 (62%).');
    expect(text).toContain('When it named a site, it was right in 1,806 of 2,150 (84%).');
    expect(text).toContain('It was built from 5,731 rounds on this map. For this match, it used only rounds from other matches.');
  });

  it.each([
    ['missing', undefined],
    ['not JSON', '{'],
    ['of another match', chances({ '1': [A] }, { id: 's9-1' })],
    ['cut short', { format: 1, id: 's1-1', sites: ['A', 'B'] }],
    ['without this round', chances({ '2': [A] })],
  ])('is not there when the file is %s', async (why, file) => {
    const { asked } = await open({ ...files([A]), 'data/site-chances/s1-1.json': file });
    expect(asked).toContain('data/site-chances/s1-1.json');
    expect(screen.queryByRole('group', { name: 'Site meter' })).toBeNull();
    expect(screen.queryByText(/If they plant/)).toBeNull();
    const isMissing = why !== 'without this round';
    expect(!!screen.queryByText('The site meter of this match is not on this page.'), 'plain files say so').toBe(isMissing);
  });

  it('says nothing about a missing meter on a PC, where the map may have failed its test', async () => {
    await open({ ...files([A]), 'data/site-chances/s1-1.json': undefined, 'api/status': status() });
    expect(screen.queryByText(/meter/)).toBeNull();
  });

  it("never shows one match's values in another", async () => {
    const two = series('s1');
    const [game] = two.games;
    two.games = [game!, { ...game!, id: 's1-2', n: 2 }];
    await open({ ...files([A]), 'data/catalog.json': catalog(two), 'data/games/s1-2.json': match({ id: 's1-2', number: 2, players, rounds: [played(1)] }) });
    expect(says('Looks like A')).toBeTruthy();
    await go('#/match/s1-2/round/1');
    expect(screen.getByText('Round 1 of 1')).toBeTruthy();
    expect(screen.queryByRole('group', { name: 'Site meter' })).toBeNull();
  });
});
