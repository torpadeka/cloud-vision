// @vitest-environment jsdom
import { act, cleanup, fireEvent, render, screen, within } from '@testing-library/react';
import { afterEach, beforeEach, expect, it, vi } from 'vitest';
import { App } from '../App';
import type { Round } from '../data/types';
import { cast, catalog, drawing, mapFile, match, played, players, series, serve } from '../testing';
import { toCast } from '../ui/route';
import { placeSigns, SHAPES } from './CastMark';
import { useClock } from './clock';

const KILL = { with: 'blade-storm', kind: 'enemy' as const, assists: [], first: false };
/** Two kills at 18.2 s, and ann's kill of bob at 40 s. */
const busy = (n: number) =>
  played(n, {
    start: -90,
    kills: [
      { ...KILL, t: 18.2, killer: 'bob', victim: 'dan', pos: [100, 100], killerPos: [450, 4000] },
      { ...KILL, t: 18.2, killer: 'ann', victim: 'cat', with: 'phantom', pos: [0, 3450], killerPos: [2700, 0] },
    ],
    casts: [
      cast('c1', -80, 'dan', 'barrier-orb'),
      cast('c2', 12, 'ann', 'recon-bolt', { view: [0, 1, 0], precision: 'rough' }),
      cast('c3', 13, 'bob', 'moon-beam', { view: null }),
      cast('c4', 14, 'cat', 'dark-cover', { pos: null, precision: 'none' }),
      cast('c5', 50, 'ann', 'owl-drone', { pos: [-50_000, 0, 0] }),
    ],
    plant: { t: 30, player: 'ann', pos: [3400, 0] },
    defuse: { t: 60, player: 'bob', pos: [3400, 0] },
    endReason: 'bombDefused',
  });

beforeEach(() => {
  window.scrollTo = vi.fn();
  useClock.setState({ match: null, selected: null });
});
afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

async function open(rounds: Round[] = [busy(1), busy(2)], more = {}) {
  window.location.hash = '#/match/s1-1/round/1';
  vi.stubGlobal('fetch', vi.fn(serve({
    'data/catalog.json': catalog(series('s1')),
    'data/games/s1-1.json': match({ players, rounds }),
    'data/drawings/haven.json': drawing(),
    ...more,
  }).answer));
  const { container } = render(<App />);
  await screen.findByRole('group', { name: /^Map of/ });
  return container;
}

const seek = (time: number) => act(() => useClock.getState().seek(time));
const list = () => {
  fireEvent.click(screen.getByRole('button', { name: 'Events' }));
  return within(screen.getByRole('list', { name: 'Events' }));
};
const drawn = (page: Element) => [...page.querySelectorAll('[data-cast]')].map((c) => c.getAttribute('data-cast'));
const named = (page: Element) => [...page.querySelectorAll('.mark.named')].map((p) => p.getAttribute('data-player')).sort();

it('lists kills, plants, defuses and utility in order', async () => {
  await open();
  expect(list().getAllByRole('button').map((b) => b.getAttribute('aria-label'))).toEqual([
    '1:20 before the barriers drop, dan used Barrier Orb: Wall. Near the player',
    '1:28, ann used Recon Bolt: Recon. Not known yet',
    '1:27, bob used Moon Beam: Other. Not known yet',
    '1:26, cat used Dark Cover: Smoke. Not possible to know. No position recorded',
    '1:22, bob killed dan: Blade Storm (Jett), 39 m',
    '1:22, ann killed cat: Phantom, 44 m',
    '0:45, Spike planted on A: by ann',
    '0:25, ann used Owl Drone: Recon. Not tracked',
    '0:15, Spike defused: by bob',
  ]);
});

it('jumps to the exact moment of a kill and marks both players', async () => {
  const page = await open();
  const events = list();
  act(() => useClock.getState().play());
  fireEvent.click(events.getByRole('button', { name: /ann killed cat/ }));
  expect(useClock.getState()).toMatchObject({ time: 18.2, playing: false });
  expect(named(page)).toEqual(['ann', 'cat']);
  expect(events.getByRole('button', { current: true }).textContent).toContain('ann killed cat');
  fireEvent.click(events.getByRole('button', { name: /bob killed dan/ }));
  expect(named(page), 'another kill at the same time').toEqual(['bob', 'dan']);
  expect(events.getByRole('button', { current: true }).textContent).toContain('bob killed dan');
  fireEvent.keyDown(document.body, { key: 'ArrowRight', shiftKey: true });
  expect(useClock.getState(), 'the next event is the plant').toMatchObject({ time: 30, event: 'plant' });
  seek(18.2);
  expect(named(page)).toEqual([]);
  seek(17);
  fireEvent.keyDown(document.body, { key: 'ArrowRight', shiftKey: true });
  expect(named(page), 'stepping to a kill marks its players too').toEqual(['ann', 'cat']);
});

it('marks both players from the bar too, and keeps the chosen player', async () => {
  const page = await open();
  const bar = within(screen.getByRole('group', { name: 'Playback' }));
  fireEvent.click(bar.getByRole('button', { name: /ann killed cat/ }));
  expect(named(page)).toEqual(['ann', 'cat']);
  const selected = { kind: 'player', id: 'cat' } as const;
  act(() => useClock.getState().select(selected));
  fireEvent.click(bar.getByRole('button', { name: /ann killed cat/ }));
  expect(named(page)).toEqual(['cat']);
  expect(useClock.getState().selected).toEqual(selected);
});

it('applies the replay filter to both utility signs and the event list', async () => {
  const page = await open();
  seek(13);
  const events = list();
  expect(drawn(page)).toEqual(['c2', 'c3']);
  act(() => useClock.getState().select({ kind: 'player', id: 'ann' }));
  expect(drawn(page)).toEqual(['c2']);
  expect(events.queryByRole('button', { name: /bob used Moon Beam/ })).toBeNull();
  expect(events.queryByRole('button', { name: /bob killed dan/ })).toBeNull();
  expect(events.getByRole('button', { name: /ann used Recon Bolt/ })).toBeTruthy();
  act(() => useClock.getState().select({ kind: 'team', id: '2' }));
  expect(drawn(page)).toEqual(['c3']);
  expect(events.getByRole('button', { name: /bob used Moon Beam/ })).toBeTruthy();
});

it('shows a cast where the player stood, with shape, letter, aim and card', async () => {
  const page = await open();
  seek(11.9);
  expect(drawn(page)).toEqual([]);
  seek(12);
  expect(drawn(page)).toEqual(['c2']);
  const mark = page.querySelector('[data-cast="c2"]') as Element;
  // 800 by 600 pixels show 50 by 50 meters, and the mark is 10 m from zero on both axes.
  const scale = 564 / 5000;
  const [x = 0, y = 0] = (mark.getAttribute('transform') ?? '').match(/[\d.]+/g)?.map(Number) ?? [];
  expect(x).toBeCloseTo((800 - 564) / 2 + 1500 * scale, 0);
  expect(y).toBeCloseTo(18 + 3500 * scale, 0);
  expect(mark.textContent).toBe('So');
  expect(mark.querySelector('.type')?.getAttribute('d')).toBe(SHAPES.recon);
  expect(mark.querySelector('.aim')?.getAttribute('transform'), 'y points right').toMatch(/^rotate\(-?0\.0\)$/);
  expect(page.querySelector('image'), 'no icons on this computer').toBeNull();
  expect(screen.queryByText(/icons belong/)).toBeNull();
  expect(page.querySelector('.tip')).toBeNull();
  fireEvent.pointerEnter(mark);
  expect(page.querySelector('.tip')?.textContent).toBe('Recon Boltann, Sova. Recon, thrown from here (rough position)Not known yet. The data does not record where it landed.');
  fireEvent.pointerLeave(mark);
  seek(16.9);
  expect(drawn(page), 'no arrow without an aim, and no mark without a position').toEqual(['c2', 'c3']);
  expect(page.querySelector('[data-cast="c3"] .aim')).toBeNull();
  expect(page.querySelector('[data-cast="c3"] .type')?.getAttribute('d')).toBe(SHAPES.other);
  seek(17);
  expect(drawn(page)).toEqual(['c3']);
  seek(50);
  expect(drawn(page), "not in Iso's arena far away").toEqual([]);
});

it('has no arrow where the aim says nothing, and says that the data does not know', async () => {
  const page = await open([played(1, { casts: [cast('c1', 5, 'cat', 'dark-cover'), cast('c2', 6, 'cat', 'paranoia')] })]);
  seek(6);
  expect(page.querySelector('[data-cast="c1"] .aim')).toBeNull();
  expect(page.querySelector('[data-cast="c2"] .aim')).toBeTruthy();
  fireEvent.pointerEnter(page.querySelector('[data-cast="c1"]') as Element);
  expect(page.querySelector('.tip')?.textContent).toBe('Dark Covercat, Omen. Smoke, used from hereNot possible to know. It is placed on a map screen or from far away.');
});

it('goes to the moment of a sign that is clicked, and closes its card when it is gone', async () => {
  const page = await open();
  seek(14.5);
  const mark = page.querySelector('[data-cast="c2"]') as Element;
  fireEvent.pointerEnter(mark);
  seek(40);
  seek(14.5);
  expect(page.querySelector('.tip'), 'the pointer is not known to be there any more').toBeNull();
  fireEvent.click(page.querySelector('[data-cast="c2"]') as Element);
  expect(useClock.getState()).toMatchObject({ time: 12, event: 'c2' });
  expect(page.querySelector('.tip')?.textContent).toContain('Recon Bolt');
});

it('shows the icon behind the player and in the list, where there is one', async () => {
  const casts = [cast('c1', 5, 'ann', "hunter's-fury", { view: [1, 0, 0] }), cast('c2', 5, 'bob', 'moon-beam')];
  const page = await open([played(1, { casts })], { 'data/ability-icons.json': ["hunter's-fury"] });
  await screen.findByText(/The ability icons belong to Riot Games/);
  seek(5);
  const [icon, ...others] = page.querySelectorAll('.stage image');
  expect(others, 'the other one keeps our sign alone').toEqual([]);
  expect(icon?.getAttribute('href')).toBe('data/ability-icons/hunters-fury.png');
  const sign = page.querySelector('[data-cast="c1"] .sign');
  expect(sign?.getAttribute('transform'), 'the aim is up, so the icon is below').toBe('translate(0.0 22.0)');
  expect(sign?.querySelector('.type'), 'one sign for each use').toBeNull();
  expect(page.querySelector('[data-cast="c2"] .type')?.getAttribute('d')).toBe(SHAPES.other);
  const rows = list().getAllByRole('button');
  expect(rows.slice(0, 2).map((row) => !!row.querySelector('image'))).toEqual([true, false]);
  fireEvent.click(icon as Element);
  expect(useClock.getState()).toMatchObject({ time: 5, event: 'c1' });
});

it('points the arrow up along GRID x', async () => {
  const page = await open([played(1, { casts: [cast('c1', 5, 'ann', 'recon-bolt', { view: [1, 0, 0] })] })]);
  seek(5);
  expect(page.querySelector('.aim')?.getAttribute('transform')).toBe('rotate(-90.0)');
});

it('jumps to utility from before the bar starts, and opens its card', async () => {
  const page = await open();
  fireEvent.click(list().getByRole('button', { name: /Barrier Orb/ }));
  expect(useClock.getState()).toMatchObject({ time: -80, from: -30 });
  expect(screen.getByRole('timer').textContent).toBe('1:20');
  expect(page.querySelector('.tip')?.textContent).toBe('Barrier Orbdan, Sage. Wall, thrown from hereNear the player. It is placed close to where they stand.');
  fireEvent.keyDown(document.body, { key: 'ArrowLeft' });
  expect(useClock.getState().time, 'back does not go forward').toBe(-80);
  act(() => {
    useClock.getState().play();
    useClock.getState().tick(0.1);
  });
  expect(useClock.getState().time, 'it plays on from there').toBeCloseTo(-79.9);
});

it('keeps the list open in the next round, and forgets the clicked event', async () => {
  await open();
  fireEvent.click(list().getByRole('button', { name: /ann killed cat/ }));
  await act(async () => {
    window.location.hash = '#/match/s1-1/round/2';
    window.dispatchEvent(new HashChangeEvent('hashchange'));
  });
  expect(screen.getByRole('list', { name: 'Events' })).toBeTruthy();
  expect(useClock.getState()).toMatchObject({ round: 2, time: 0, event: null });
});

it('opens the 2D facts from a sign when the map is missing and keeps the scrubbed moment and filter on close', async () => {
  const page = await open();
  const selected = { kind: 'player', id: 'ann' } as const;
  act(() => {
    useClock.getState().select(selected);
    useClock.getState().seek(13);
    useClock.getState().play();
  });
  fireEvent.click(page.querySelector('[data-cast="c2"]')!);
  const card = within(screen.getByRole('complementary', { name: 'Selected throw' }));
  expect(await card.findByText(/no 3D shape/)).toBeTruthy();
  expect(card.getByText(/rough position/)).toBeTruthy();
  expect(card.getByText(/Aim · 0.000, 1.000, 0.000/)).toBeTruthy();
  expect(useClock.getState()).toMatchObject({ time: 12, playing: false });
  fireEvent.change(screen.getByRole('slider'), { target: { value: '26' } });
  fireEvent.click(card.getByRole('button', { name: 'Close' }));
  expect(useClock.getState()).toMatchObject({ time: 26, selected, event: 'c2', inspecting: null });
});

it('keeps the throw through event steps and kill marks until another throw or Close', async () => {
  await open();
  const events = list();
  fireEvent.click(events.getByRole('button', { name: /cat used Dark Cover/ }));
  fireEvent.keyDown(document.body, { key: 'ArrowRight', shiftKey: true });
  expect(useClock.getState()).toMatchObject({ time: 18.2, inspecting: 'c4' });
  expect(events.getByRole('button', { current: true }).textContent).toContain('ann killed cat');
  const bar = within(screen.getByRole('group', { name: 'Playback' }));
  fireEvent.click(bar.getByRole('button', { name: /bob killed dan/ }));
  expect(screen.getByLabelText('Selected throw').textContent).toContain('Dark Cover');
  fireEvent.click(events.getByRole('button', { name: /ann used Recon Bolt/ }));
  expect(useClock.getState()).toMatchObject({ time: 12, inspecting: 'c2' });
  fireEvent.click(events.getByRole('button', { name: /Spike planted/ }));
  fireEvent.keyDown(document.body, { key: 'Escape' });
  expect(useClock.getState()).toMatchObject({ time: 30, event: 'plant', inspecting: null });
});

it('opens an event with no recorded position without requesting the map', async () => {
  await open();
  fireEvent.click(list().getByRole('button', { name: /cat used Dark Cover/ }));
  expect(screen.getByText(/No exact 3D position/)).toBeTruthy();
  expect(screen.queryByLabelText('3D map of the throw')).toBeNull();
  expect(vi.mocked(fetch).mock.calls.some(([url]) => String(url).startsWith('data/maps/'))).toBe(false);
});

it('opens the exact throw from a list link and respects the map quality check', async () => {
  const second = cast('c2', 15, 'bob', 'recon-bolt');
  const round = played(1, { casts: [cast('c1', 15, 'ann', 'toxic-screen'), second] });
  const map = mapFile({ map: 'haven', madeUp: false });
  map.check.use3d = false;
  map.check.why2d = 'Too little floor measured.';
  await open([round], { 'data/maps/haven.json': map });
  await act(async () => {
    window.history.pushState(null, '', toCast('s1-1', 1, second));
    window.dispatchEvent(new HashChangeEvent('hashchange'));
  });
  expect(await screen.findByText(/Too little floor measured/)).toBeTruthy();
  expect(useClock.getState()).toMatchObject({ time: 15, event: 'c2', playing: false });
  fireEvent.keyDown(document.body, { key: 'Escape' });
  expect(screen.queryByLabelText('Selected throw')).toBeNull();
});

it('keeps signs from the same spot apart, and each in one place the whole time', () => {
  const casts = Array.from({ length: 12 }, (_, n) => cast(`c${n}`, 10 + n / 4, 'ann', 'recon-bolt', { view: [1, 0, 0] }));
  const at = (): [number, number] => [300, 300];
  const place = (some: typeof casts) => placeSigns(some, at, () => 11, 5);
  const all = [...place(casts).values()];
  all.forEach(([x, y], n) => {
    expect(y, 'never in front of the player').toBeGreaterThan(-1);
    expect(Math.hypot(x, y), 'not on the player').toBeGreaterThan(21);
    for (const [x2, y2] of all.slice(0, n)) expect(Math.hypot(x - x2, y - y2)).toBeGreaterThan(21.9);
  });
  expect(place(casts.slice(0, 5)), 'a later sign moves none of the earlier ones').toEqual(new Map([...place(casts)].slice(0, 5)));
  const late = cast('late', 60, 'ann', 'recon-bolt', { view: [1, 0, 0] });
  expect(place([...casts, late]).get('late'), 'signs that are gone take no room').toEqual(all[0]);
  const crowd = placeSigns([late], at, () => 11, 5, () => [[300, 322]]).get('late');
  expect(Math.hypot(crowd![0], crowd![1] - 22), 'not behind another player').toBeGreaterThan(19);
});
