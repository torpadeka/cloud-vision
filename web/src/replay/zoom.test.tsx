// @vitest-environment jsdom
import { act, cleanup, fireEvent, render, screen, within } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { App } from '../App';
import type { Spot } from '../data/types';
import { cast, catalog, drawing, match, played, players, series, serve } from '../testing';
import { useClock } from './clock';
import { type Camera, fit, MAX_ZOOM, moved, showing, zoomed } from './view';

const BOUNDS = { minX: 0, minY: 0, maxX: 5000, maxY: 5000 };
const look = (camera: Camera | null) => fit(BOUNDS, 800, 600, camera);

describe('the camera', () => {
  it('keeps what lies under the pointer where it is', () => {
    const before = look({ zoom: 2, center: [2500, 2500] });
    const spot = before.spot([300, 200]);
    const [x, y] = look(zoomed(before, 1.5, [300, 200])).at(spot);
    expect(x).toBeCloseTo(300);
    expect(y).toBeCloseTo(200);
  });

  it('keeps the map in the picture, and stops at the whole map and at the closest look', () => {
    const corner = look({ zoom: 3, center: [99_999, -99_999] });
    const [x, y] = corner.at([5000, 0]);
    expect(x > 100 && x < 400 && y > 100 && y < 300, 'the corner comes in far enough to get past the buttons').toBe(true);
    expect(look({ zoom: 1, center: [0, 0] }).center, 'the whole map stays in the middle').toEqual([2500, 2500]);
    expect(zoomed(corner, 0.1)).toBeNull();
    expect(zoomed(corner, 100)?.zoom).toBe(MAX_ZOOM);
    expect(moved(look(null), 50, 50), 'the whole map has nowhere to go').toBeNull();
  });

  it('follows the hand', () => {
    const before = look({ zoom: 4, center: [2500, 2500] });
    const [x, y] = look(moved(before, 30, -20)).at(before.spot([400, 300]));
    expect([x, y].map(Math.round)).toEqual([430, 280]);
  });

  it('moves only for spots outside the picture, and zooms out only if they do not fit', () => {
    const view = look({ zoom: 4, center: [1000, 1000] });
    expect(showing(view, [[1000, 1100]])).toEqual({ zoom: 4, center: view.center });
    expect(showing(view, [[4000, 4000]])).toEqual({ zoom: 4, center: [4000, 4000] });
    const far: Spot[] = [[200, 200], [4800, 4800]];
    const both = look(showing(view, far));
    expect(both.zoom).toBeLessThan(4);
    for (const [x, y] of far.map(both.at)) expect(x > 0 && x < 800 && y > 0 && y < 600).toBe(true);
  });
});

beforeEach(() => {
  window.scrollTo = vi.fn();
  useClock.setState({ match: null, selected: null });
});
afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

async function open() {
  const rounds = [1, 2].map((n) => played(n, { casts: [cast('c1', 5, 'ann', 'recon-bolt', { pos: [4500, 500, 0] }), cast('c2', 9, 'bob', 'moon-beam', { pos: [200, 4500, 0] })] }));
  window.location.hash = '#/match/s1-1/round/1';
  vi.stubGlobal('fetch', vi.fn(serve({
    'data/catalog.json': catalog(series('s1')),
    'data/games/s1-1.json': match({ players, rounds }),
    'data/drawings/haven.json': drawing(),
  }).answer));
  render(<App />);
  const map = await screen.findByRole('group', { name: /^Map of/ });
  act(() => useClock.getState().seek(5));
  return map;
}
const placeOf = (map: Element, id: string) => (map.querySelector(`[data-cast="${id}"]`)?.getAttribute('transform')?.match(/-?[\d.]+/g) ?? []).map(Number) as [number, number];
const button = (name: string) => screen.getByRole('button', { name });
const isOff = (name: string) => button(name).getAttribute('aria-disabled');

it('zooms with the buttons, and back to the whole map', async () => {
  const map = await open();
  const start = placeOf(map, 'c1');
  const ring = map.querySelector('.type')?.getAttribute('d');
  expect([isOff('Zoom in'), isOff('Zoom out'), isOff('Show the whole map')]).toEqual(['false', 'true', 'true']);
  fireEvent.click(button('Zoom in'));
  expect(placeOf(map, 'c1')).not.toEqual(start);
  expect(map.querySelector('.type')?.getAttribute('d'), 'signs keep their size, so they move apart').toBe(ring);
  expect([isOff('Zoom out'), isOff('Show the whole map')]).toEqual(['false', 'false']);
  for (let i = 0; i < 6; i++) fireEvent.click(button('Zoom in'));
  expect(isOff('Zoom in')).toBe('true');
  fireEvent.click(button('Show the whole map'));
  expect(placeOf(map, 'c1')).toEqual(start);
});

it('zooms to the pointer with the wheel', async () => {
  const map = await open();
  const [clientX, clientY] = placeOf(map, 'c1');
  expect(fireEvent.wheel(map, { deltaY: -400, clientX, clientY }), 'the page does not scroll').toBe(false);
  const [x, y] = placeOf(map, 'c1');
  expect(Math.hypot(x - clientX, y - clientY)).toBeLessThan(40);
  fireEvent.wheel(map, { deltaY: 4000, clientX, clientY });
  expect(placeOf(map, 'c1')).toEqual([clientX, clientY]);
});

it('leaves the wheel to a page that scrolls', async () => {
  const map = await open();
  const start = placeOf(map, 'c1');
  vi.spyOn(document.documentElement, 'scrollHeight', 'get').mockReturnValue(2000);
  expect(fireEvent.wheel(map, { deltaY: -400 })).toBe(true);
  expect(placeOf(map, 'c1')).toEqual(start);
  expect(fireEvent.wheel(map, { deltaY: -40, ctrlKey: true }), 'a pinch on a trackpad').toBe(false);
  expect(placeOf(map, 'c1')).not.toEqual(start);
  vi.restoreAllMocks();
});

it('drags the map without clicking the sign under the pointer', async () => {
  const map = await open();
  const sign = () => map.querySelector('[data-cast="c1"]') as Element;
  const [clientX, clientY] = placeOf(map, 'c1');
  fireEvent.wheel(map, { deltaY: -400, clientX, clientY });
  act(() => useClock.getState().seek(6));
  const [x, y] = placeOf(map, 'c1');
  const at = (clientX: number, clientY: number) => ({ pointerId: 1, button: 0, clientX, clientY });
  fireEvent.pointerEnter(sign());
  expect(map.querySelector('.tip')).toBeTruthy();
  fireEvent.pointerDown(sign(), at(100, 100));
  fireEvent.pointerMove(sign(), at(80, 90));
  expect(map.querySelector('.tip'), 'a drag closes the card').toBeNull();
  fireEvent.pointerUp(sign(), at(80, 90));
  fireEvent.click(sign(), { detail: 1 });
  const [x2, y2] = placeOf(map, 'c1');
  expect([x2 - x, y2 - y].map(Math.round)).toEqual([-20, -10]);
  expect(useClock.getState().event).toBeNull();
  fireEvent.pointerDown(sign(), at(100, 100));
  fireEvent.pointerMove(sign(), at(102, 100));
  fireEvent.pointerUp(sign(), at(102, 100));
  fireEvent.click(sign(), { detail: 1 });
  expect(useClock.getState().event, 'a hand that shakes still clicks').toBe('c1');
});

it('zooms with two fingers', async () => {
  const map = await open();
  const finger = (pointerId: number, clientX: number) => ({ pointerId, button: 0, clientX, clientY: 300 });
  const gap = () => placeOf(map, 'c1')[0];
  const start = gap();
  fireEvent.pointerDown(map, finger(1, 350));
  fireEvent.pointerDown(map, finger(2, 450));
  fireEvent.pointerMove(map, finger(2, 500));
  expect(gap()).not.toEqual(start);
  expect(isOff('Zoom out')).toBe('false');
});

it('works with the keyboard, and the arrows move the map only when it has the focus', async () => {
  const map = await open();
  const key = (target: Element, name: string) => fireEvent.keyDown(target, { key: name });
  expect(map.tabIndex).toBe(-1);
  key(document.body, '+');
  expect(map.tabIndex).toBe(0);
  const [x] = placeOf(map, 'c1');
  key(map, 'ArrowRight');
  expect(placeOf(map, 'c1')[0]).toBeLessThan(x);
  expect(useClock.getState().time).toBe(5);
  key(document.body, 'ArrowLeft');
  expect(useClock.getState().time).toBe(4);
  key(document.body, '0');
  expect(isOff('Show the whole map')).toBe('true');
});

it('brings a clicked event into the picture, and stays close in the next round', async () => {
  const map = await open();
  for (let i = 0; i < 3; i++) fireEvent.click(button('Zoom in'));
  fireEvent.click(button('Events'));
  const events = within(screen.getByRole('list', { name: 'Events' }));
  for (const [id, name] of [['c1', /Recon Bolt/], ['c2', /Moon Beam/]] as const) {
    fireEvent.click(events.getByRole('button', { name }));
    const [x, y] = placeOf(map, id);
    expect(x >= 0 && x <= 800 && y >= 0 && y <= 600, id).toBe(true);
    expect(map.querySelector('.tip')).toBeTruthy();
  }
  await act(async () => {
    window.location.hash = '#/match/s1-1/round/2';
    window.dispatchEvent(new HashChangeEvent('hashchange'));
  });
  expect(isOff('Show the whole map')).toBe('false');
});
