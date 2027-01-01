// @vitest-environment jsdom
import { act, cleanup, fireEvent, render, screen, within } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { App } from '../App';
import { catalog, drawing, match, played, players, serve, series, status } from '../testing';
import { useClock } from './clock';

const FILES = {
  'data/catalog.json': catalog(series('s1')),
  'data/games/s1-1.json': match({ players, rounds: [played(1), played(2), played(3, { positions: {} })] }),
  'data/drawings/haven.json': drawing(),
};
const PLACE = { left: -1000, top: 5000, width: 6000, height: 6000 };
const WITH_MINIMAP = { ...FILES, 'data/minimaps/haven.json': PLACE, 'data/minimaps/haven.png': () => new Response('image') };

let frames: FrameRequestCallback[] = [];
let now = 0;

beforeEach(() => {
  window.scrollTo = vi.fn();
  frames = [];
  now = 0;
  vi.stubGlobal('requestAnimationFrame', (call: FrameRequestCallback) => frames.push(call));
  vi.stubGlobal('cancelAnimationFrame', () => (frames = []));
  vi.stubGlobal('performance', { ...performance, now: () => now });
  vi.stubGlobal('createImageBitmap', async () => ({ width: 100, height: 100 }));
  vi.spyOn(HTMLCanvasElement.prototype, 'getContext').mockReturnValue(null);
});
afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});

async function open(files: Record<string, unknown> = FILES, hash = '#/match/s1-1/round/1') {
  window.location.hash = hash;
  const { answer, asked } = serve(files);
  vi.stubGlobal('fetch', vi.fn(answer));
  const page = render(<App />);
  await screen.findByRole('group', { name: /^Map of/ });
  return { asked, page: page.container };
}

const go = (hash: string) =>
  act(async () => {
    window.location.hash = hash;
    window.dispatchEvent(new HashChangeEvent('hashchange'));
  });
const press = (key: string, more = {}) => fireEvent.keyDown(document.activeElement ?? document.body, { key, ...more });
const click = (name: string | RegExp) => fireEvent.click(screen.getByRole('button', { name }), { detail: 1 });
const timer = () => screen.getByRole('timer').textContent;
const seek = (time: number) => act(() => useClock.getState().seek(time));
const mark = (page: Element, id: string) => page.querySelector(`[data-player="${id}"]`);
/** Let real time go by while it plays. */
const wait = (seconds: number) =>
  act(() => {
    for (let left = seconds; left > 1e-9; left -= 0.1) {
      now += 100;
      const drawn = frames;
      frames = [];
      for (const call of drawn) call(now);
    }
  });

describe('opening a round', () => {
  it('works from the table of rounds, paused, also with reduced motion', async () => {
    vi.stubGlobal('matchMedia', (query: string) => ({ matches: query.includes('reduce'), addEventListener() {}, removeEventListener() {} }));
    window.location.hash = '#/match/s1-1';
    vi.stubGlobal('fetch', vi.fn(serve(FILES).answer));
    render(<App />);
    const link = await screen.findByRole('link', { name: '2' });
    expect(link.getAttribute('href')).toBe('#/match/s1-1/round/2');
    await go('#/match/s1-1/round/2');
    expect(await screen.findByText('Round 2 of 3')).toBeTruthy();
    expect(screen.getByRole('button', { name: 'Play' })).toBeTruthy();
    expect(frames, 'nothing moves by itself').toEqual([]);
    expect(timer()).toBe('1:40');
  });

  it('moves between rounds, and says so when there is no such round or no positions', async () => {
    const { page } = await open();
    expect(screen.queryByRole('link', { name: 'Previous round' })).toBeNull();
    seek(50);
    await go(screen.getByRole('link', { name: 'Next round' }).getAttribute('href') ?? '');
    expect(screen.getByText('Round 2 of 3')).toBeTruthy();
    expect(timer(), 'each round starts when the barriers drop').toBe('1:40');
    expect(mark(page, 'ann')).toBeTruthy();
    await go('#/match/s1-1/round/3');
    expect(screen.getByText('This round has no positions.')).toBeTruthy();
    await go('#/match/s1-1/round/9');
    expect(screen.getByText('This match has no round 9')).toBeTruthy();
    expect(screen.getByRole('link', { name: 'Show all rounds' }).getAttribute('href')).toBe('#/match/s1-1');
  });
});

describe('the map', () => {
  it("shows Riot's minimap in the right place, with the marks on it", async () => {
    const { page } = await open(WITH_MINIMAP);
    const image = page.querySelector<HTMLElement>('canvas.minimap');
    expect(page.querySelector('.own')).toBeNull();
    // 800 by 600 pixels show the 50 meters of the drawing, 564 pixels high.
    const scale = 564 / 5000;
    expect(Number.parseFloat(image?.style.width ?? '')).toBeCloseTo(PLACE.width * scale);
    // At second 0, ann was last seen at GRID's (0, 0).
    const [x = 0, y = 0] = (mark(page, 'ann')?.getAttribute('transform') ?? '').match(/[\d.]+/g)?.map(Number) ?? [];
    const left = Number.parseFloat(image?.style.left ?? '');
    const top = Number.parseFloat(image?.style.top ?? '');
    expect(left - PLACE.left * scale).toBeCloseTo(x, 0);
    expect(top + PLACE.top * scale).toBeCloseTo(y, 0);
    expect(screen.getByText(/The minimap belongs to Riot Games/)).toBeTruthy();
    expect(screen.getByText(/^CloudVision isn't endorsed by Riot Games and doesn't reflect/)).toBeTruthy();
    expect(screen.getByText('A Lobby')).toBeTruthy();
  });

  it('draws outline, heights, ledges, boxes and sites itself where there is no minimap', async () => {
    const { page } = await open();
    expect(page.querySelector('canvas')).toBeNull();
    expect(page.querySelector('.own .wall')?.getAttribute('d')).toBe('M-500 500L-500 -4500L4500 -4500L4500 500Z');
    const levels = [...page.querySelectorAll<SVGElement>('.own .level')].map((l) => l.style.fill);
    expect(new Set(levels).size, 'two heights and a ramp').toBe(3);
    expect(page.querySelectorAll('.own .block')).toHaveLength(1);
    expect(page.querySelector('.own .ledge')?.getAttribute('d')).toBe('M0 -3000L1000 -3000');
    expect([...page.querySelectorAll('.labels .site')].map((s) => s.textContent)).toEqual(['A', 'B']);
    expect(screen.queryByText(/The minimap belongs/)).toBeNull();
    expect(screen.getByText(/^CloudVision isn't endorsed by Riot Games/), 'the notice does not depend on pictures').toBeTruthy();
  });

  it('works for a made-up match from plain files, and never asks for a minimap', async () => {
    const files = {
      'data/catalog.json': catalog(series('s1', { madeUp: true, games: [{ id: 's1-1', n: 1, map: 'foundry', mapFile: 'foundry', score: [13, 9], ready: true, whyNot: null }] })),
      'data/games/s1-1.json': match({ map: 'foundry', madeUp: true, players, rounds: [played()] }),
      'data/drawings/foundry.json': drawing({ map: 'foundry', madeUp: true }),
    };
    const { asked, page } = await open(files);
    expect(screen.getByText(/Made-up match/)).toBeTruthy();
    expect(mark(page, 'ann')).toBeTruthy();
    expect(asked.filter((path) => path.includes('minimap'))).toEqual([]);
  });

  it('opens a match without any results from plain files, says what is missing, and asks only for its own files', async () => {
    const old = series('s1');
    const game = { ...old.games[0]!, map: 'abyss', mapFile: 'abyss-old' };
    const { asked, page } = await open({
      'data/catalog.json': catalog({ ...old, games: [game, { ...game, id: 's1-2', n: 2, map: 'bind', mapFile: 'bind' }] }),
      'data/games/s1-1.json': match({ map: 'abyss', players, rounds: [played()] }),
      'data/games/s1-2.json': match({ id: 's1-2', map: 'bind' }),
      'data/drawings/abyss.json': drawing(),
      'data/drawings/bind.json': drawing(),
    });
    expect(mark(page, 'ann')).toBeTruthy();
    expect(screen.getByText('There is no picture of this map yet.')).toBeTruthy();
    expect(screen.getByText('The site meter of this match is not on this page.')).toBeTruthy();
    await go('#/match/s1-1');
    expect(await screen.findByText('They were not saved with this page.'), 'rounds to watch').toBeTruthy();
    expect(screen.getByText('The plans of this match could not be loaded.')).toBeTruthy();
    expect(asked).toContain('data/drawings/abyss-old.json');
    const others = asked.filter((path) => /^data\/[^/]+\//.test(path) && !/\/(s1-1|abyss-old)\.(json|png)$/.test(path));
    expect(others).toEqual([]);
  });

  it('still replays where no map was built, and says how to build it', async () => {
    const { 'data/drawings/haven.json': _, ...bare } = FILES;
    const { page } = await open({ ...bare, 'api/status': status() });
    expect(screen.getByText('uv run cloudvision build-map haven')).toBeTruthy();
    expect(mark(page, 'ann')).toBeTruthy();
  });
});

describe('the players', () => {
  it('have a shape per team and a letter', async () => {
    const { page } = await open();
    expect(mark(page, 'ann')?.querySelector('circle.body')).toBeTruthy();
    expect(mark(page, 'bob')?.querySelector('rect.body')).toBeTruthy();
    expect(['ann', 'dan', 'bob', 'cat'].map((id) => mark(page, id)?.textContent)).toEqual(['So', 'Sa', 'J', 'O']);
  });

  it('fade when they were not seen for a while, and leave a cross when they die', async () => {
    const { page } = await open();
    seek(27);
    expect(mark(page, 'cat')?.classList.contains('faded')).toBe(true);
    fireEvent.pointerEnter(mark(page, 'cat') as Element);
    expect(page.querySelector('.tip')?.textContent).toBe('cat, OmenAlive, last seen 7 s ago');
    fireEvent.pointerLeave(mark(page, 'cat') as Element);
    expect(page.querySelector('.tip')).toBeNull();
    seek(41);
    expect(mark(page, 'bob')?.querySelector('.cross')).toBeTruthy();
    expect(page.querySelectorAll('.shot')).toHaveLength(1);
    expect(screen.getByText('ann killed bob')).toBeTruthy();
    expect(screen.getByText('2 v 1')).toBeTruthy();
    const cross = mark(page, 'bob')?.getAttribute('transform');
    seek(82);
    expect(mark(page, 'bob')?.querySelector('.cross')).toBeTruthy();
    expect(mark(page, 'bob')?.getAttribute('transform'), 'the cross stays').toBe(cross);
  });

  it('can be named from the list with the keyboard', async () => {
    const { page } = await open();
    const list = within(screen.getByRole('region', { name: 'Blue' }));
    act(() => list.getByRole('button', { name: /^cat/ }).focus());
    expect(page.querySelector('.tip')?.textContent).toContain('cat, Omen');
    fireEvent.click(list.getByRole('button', { name: /^cat/ }));
    act(() => (document.activeElement as HTMLElement).blur());
    expect(page.querySelector('.tip')?.textContent, 'it stays selected').toContain('cat, Omen');
    expect(useClock.getState().selected).toEqual({ kind: 'player', id: 'cat' });
  });
});

describe('playing', () => {
  it('shows the time that is left', async () => {
    await open();
    seek(-12.5);
    expect(timer()).toBe('0:13');
    expect(screen.getByText('until the barriers drop')).toBeTruthy();
    seek(29.9);
    expect(timer()).toBe('1:11');
    seek(30);
    expect(timer()).toBe('0:45');
    expect(screen.getByText('until the spike explodes')).toBeTruthy();
    seek(80);
    expect(timer()).toBe('0:00');
    expect(screen.getByText('Red won: spike exploded')).toBeTruthy();
  });

  it('works with the mouse', async () => {
    await open();
    click('4x');
    click('Play');
    wait(1);
    expect(useClock.getState().time).toBeCloseTo(4);
    click('Pause');
    wait(1);
    expect(useClock.getState().time).toBeCloseTo(4);
    click('Next event');
    expect(useClock.getState().time).toBe(30);
    click(/ann killed bob/);
    expect(useClock.getState().time).toBe(40);
    click('Previous event');
    expect(useClock.getState().time).toBe(30);
    fireEvent.change(screen.getByRole('slider'), { target: { value: '12' } });
    expect(timer()).toBe('1:28');
    expect(screen.getByRole('slider').getAttribute('aria-valuetext')).toBe('1:28');
    click('1x');
  });

  it('works with the keyboard', async () => {
    await open();
    press(' ');
    wait(1);
    expect(useClock.getState().time).toBeCloseTo(1);
    press(' ');
    expect(useClock.getState().playing).toBe(false);
    press('ArrowRight');
    press('ArrowRight');
    press('ArrowLeft');
    expect(useClock.getState().time).toBeCloseTo(2);
    press('ArrowRight', { shiftKey: true });
    expect(useClock.getState().time).toBe(30);
    press('ArrowLeft', { shiftKey: true });
    expect(useClock.getState().time).toBe(0);
    const play = screen.getByRole('button', { name: 'Play' });
    play.focus();
    expect(press(' '), 'the browser presses the button itself').toBe(true);
    expect(useClock.getState().playing).toBe(false);
  });

  it('lets the space bar play again after a click', async () => {
    await open();
    screen.getByRole('button', { name: '2x' }).focus();
    click('2x');
    press(' ');
    expect(useClock.getState()).toMatchObject({ playing: true, speed: 2 });
    click('1x');
  });

  it('stops when the coach leaves', async () => {
    await open();
    click('Play');
    await go('#/match/s1-1');
    expect(useClock.getState().playing).toBe(false);
  });
});
