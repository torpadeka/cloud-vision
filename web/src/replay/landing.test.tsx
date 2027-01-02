// @vitest-environment jsdom
import { act, cleanup, fireEvent, render, screen, within } from '@testing-library/react';
import { afterEach, beforeEach, expect, it, vi } from 'vitest';
import { App } from '../App';
import type { Landing, Vec3 } from '../data/types';
import { cast, catalog, drawing, match, played, players, series, serve, status } from '../testing';
import { useClock } from './clock';
import { estimateOf } from './landing';

beforeEach(() => {
  window.scrollTo = vi.fn();
  useClock.setState({ match: null, selected: null });
});
afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

/** One throw at 5 s, opened from its sign. It was thrown 10 m from zero on both axes, toward +y. */
async function open(ability: string, landing?: Landing, view: Vec3 = [0, 0.5, 0.2]) {
  window.location.hash = '#/match/s1-1/round/1';
  const casts = [cast('c1', 5, 'ann', ability, { view })];
  vi.stubGlobal('fetch', vi.fn(serve({
    'data/catalog.json': catalog(series('s1')),
    'data/games/s1-1.json': match({ players, rounds: [played(1, { casts })] }),
    'data/drawings/haven.json': drawing(),
    ...(landing && { 'data/landings/s1-1.json': { format: 1, id: 's1-1', rounds: { 1: { c1: landing } } } }),
  }).answer));
  const { container } = render(<App />);
  await screen.findByRole('group', { name: /^Map of/ });
  await act(async () => useClock.getState().seek(5));
  return container;
}

const point = (page: Element) => fireEvent.pointerEnter(page.querySelector('[data-cast="c1"]') as Element);
const card = (page: Element) => page.querySelector('.tip p')?.textContent;
const drawn = (page: Element) => page.querySelector('.landing');
/** Pixels per centimeter when 50 m fill a map of 600 pixels. */
const SCALE = 564 / 5000;

it('draws the area where a throw hurt someone, with its size and why', async () => {
  const page = await open('snake-bite', { label: 'estimated_area', at: [2000, 3000], radius: 500 });
  expect(drawn(page), 'only with its card, so the label is always there').toBeNull();
  point(page);
  expect(card(page)).toBe('Estimated area, 10 m wide. It hurt someone here.');
  expect(drawn(page)?.querySelector('text')?.textContent).toBe('Estimated area, 10 m wide');
  const [x = 0, y = 0] = drawn(page)?.querySelector('g')?.getAttribute('transform')?.match(/[\d.]+/g)?.map(Number) ?? [];
  expect(x).toBeCloseTo((800 - 564) / 2 + 3500 * SCALE, 0);
  expect(y).toBeCloseTo(18 + 2500 * SCALE, 0);
});

it('puts the card on the side away from the area', async () => {
  const side = async (y: number) => {
    const page = await open('snake-bite', { label: 'estimated_area', at: [1000, y], radius: 500 });
    await act(async () => useClock.getState().show(5, 'c1'));
    const style = (page.querySelector('.tip') as HTMLElement).style;
    cleanup();
    return style.left ? 'right' : 'left';
  };
  expect(await side(500)).toBe('right');
  expect(await side(3000)).toBe('left');
});

it('keeps an estimate an area of the same size in meters, with soft edges, when the coach zooms in', async () => {
  const page = await open('snake-bite', { label: 'estimated_area', at: [1000, 1000], radius: 500 });
  point(page);
  const size = () => {
    const area = drawn(page)?.querySelector('circle');
    const scale = Number(/scale\(([\d.]+)\)/.exec(area?.parentElement?.getAttribute('transform') ?? '')?.[1]);
    return Number(area?.getAttribute('r')) * scale;
  };
  const before = size();
  expect(before).toBeCloseTo(500 * SCALE, 1);
  fireEvent.click(screen.getByRole('button', { name: /Zoom in/ }));
  point(page);
  expect(size()).toBeGreaterThan(before * 1.2);
  const edge = [...drawn(page)!.querySelectorAll('defs > :first-child stop')].at(-1);
  expect([edge?.getAttribute('offset'), edge?.getAttribute('stop-opacity')]).toEqual(['1', '0']);
});

it.each([[[1, 0, 0], -90], [[0, 1, 0], 0], [[1, 1, 0], -45]] as const)('turns the line with the aim %s', async (view, turn) => {
  const page = await open('toxic-screen', { label: 'estimated_line' }, [...view]);
  point(page);
  expect(Number(/rotate\(([-\d.]+)\)/.exec(drawn(page)?.querySelector('g')?.getAttribute('transform') ?? '')?.[1])).toBeCloseTo(turn, 1);
});

it('says "used" of an ability placed on a screen, also when it hurt someone', async () => {
  const page = await open('orbital-strike', { label: 'estimated_area', at: [2000, 3000], radius: 500 });
  point(page);
  expect(page.querySelector('.tip')?.textContent).toContain('used from here');
});

it('draws a line along the aim of a wall, and the place of a device', async () => {
  let page = await open('toxic-screen', { label: 'estimated_line' });
  point(page);
  expect(card(page)).toBe('Estimated line. It follows the aim.');
  expect(drawn(page)?.querySelector('rect')).toBeTruthy();
  cleanup();
  page = await open('turret', { label: 'near_player' });
  point(page);
  expect(card(page)).toBe('Near the player. It is placed close to where they stand.');
  expect(drawn(page)?.querySelector('circle')).toBeTruthy();
  expect(estimateOf(cast('c1', 5, 'ann', 'turret'), { label: 'near_player' })).toEqual({ from: [1000, 1000], to: [1000, 1000], radius: 500 });
  expect(estimateOf(cast('c1', 5, 'ann', 'toxic-screen', { view: [0, 0.5, 0.2] }), { label: 'estimated_line' })).toMatchObject({ from: [1000, 1000], to: [1000, 5000] });
});

it.each([
  ['recon-bolt', { label: 'unknown' }, 'Not known yet. The data does not record where it landed.'],
  ['snake-bite', { label: 'unknown', hurtNobody: true }, 'Not known yet. No damage was recorded for it. It may have been destroyed, avoided or never used.'],
  ['dark-cover', { label: 'not_possible' }, 'Not possible to know. It is placed on a map screen or from far away.'],
  ['owl-drone', { label: 'not_tracked' }, 'Not tracked. The spot and the aim matter more than a landing.'],
] as [string, Landing, string][])('draws nothing for %s and says why', async (ability, landing, words) => {
  const page = await open(ability, landing);
  point(page);
  expect(card(page)).toBe(words);
  expect(drawn(page)).toBeNull();
});

it('falls back to the label of the ability without the file', async () => {
  const page = await open('snake-bite');
  point(page);
  expect(card(page), 'it does not claim that nobody was hurt').toBe('Not known yet. The data does not record where it landed.');
  expect(drawn(page)).toBeNull();
});

const CONFIRMED: Landing = { label: 'confirmed', id: 'l1', at: [2000, 3000], note: 'Lands behind the box.', date: '2027-01-02', hurt: [{ player: 'bob', amount: 30 }, { player: 'cat', amount: 12 }] };
const WORDS = 'Confirmed. Marked by hand on 2 Jan 2027. It hurt bob for 30 and cat for 12. Lands behind the box.';

it('draws a confirmed landing as a point, with its date, damage and note', async () => {
  const page = await open('snake-bite', CONFIRMED);
  point(page);
  expect(card(page)).toBe(WORDS);
  expect(drawn(page), 'no estimated area').toBeNull();
  expect(page.querySelector('.confirmed')?.textContent).toBe('Confirmed');
  const [x = 0, y = 0] = page.querySelector('.confirmed')?.getAttribute('transform')?.match(/[\d.]+/g)?.map(Number) ?? [];
  expect(x).toBeCloseTo((800 - 564) / 2 + 3500 * SCALE, 0);
  expect(y).toBeCloseTo(18 + 2500 * SCALE, 0);
  expect(estimateOf(cast('c1', 5, 'ann', 'snake-bite'), CONFIRMED)).toBeNull();
});

it('removes a confirmed landing from the drawer of a throw, and loads the labels again', async () => {
  let saved = true;
  window.location.hash = '#/match/s1-1/round/1';
  vi.stubGlobal('fetch', vi.fn(serve({
    'data/catalog.json': catalog(series('s1')),
    'api/status': status(),
    'data/games/s1-1.json': match({ players, rounds: [played(1, { casts: [cast('c1', 5, 'ann', 'snake-bite')] })] }),
    'data/drawings/haven.json': drawing(),
    'data/landings/s1-1.json': () => ({ format: 1, id: 's1-1', rounds: saved ? { 1: { c1: CONFIRMED } } : {} }),
    'DELETE api/confirmed-landings/l1': () => {
      saved = false;
      return { id: 'l1' };
    },
  }).answer));
  render(<App />);
  await screen.findByRole('group', { name: /^Map of/ });
  await act(async () => useClock.getState().show(5, 'c1'));
  const drawer = within(screen.getByRole('complementary', { name: 'Selected throw' }));
  expect(drawer.getByText('Confirmed.').parentElement?.textContent).toBe(WORDS);
  const press = (name: string) => act(async () => void fireEvent.click(drawer.getByRole('button', { name })));
  await press('Remove this landing');
  await press('Remove');
  expect(drawer.getByText('Not known yet.')).toBeTruthy();
  expect(drawer.queryByRole('button', { name: /Remove/ })).toBeNull();
});

it('offers no removal without a server', async () => {
  await open('snake-bite', CONFIRMED);
  await act(async () => useClock.getState().show(5, 'c1'));
  expect(screen.getByRole('complementary', { name: 'Selected throw' }).textContent).toContain(WORDS);
  expect(screen.queryByRole('button', { name: /Remove/ })).toBeNull();
});
