// @vitest-environment jsdom
import { act, cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { App } from '../App';
import { catalog, drawing, match, played, players, serve, series, status } from '../testing';
import { useClock } from './clock';

const gear = (...items: string[]) => ({ items, abilities: {}, loadout: 0, money: 0 });
const GEAR = { ann: gear('sheriff', 'operator', 'heavyshield', 'spike'), dan: gear('classic', 'ghost', 'lightshield') };
const GAME = match({ players, rounds: [played(1, { gear: GEAR }), played(2, { winner: '2', endReason: 'opponentEliminated' })] });
const FILES = { 'data/catalog.json': catalog(series('s1')), 'data/games/s1-1.json': GAME, 'data/drawings/haven.json': drawing() };

let frames: FrameRequestCallback[] = [];
let now = 0;

beforeEach(() => {
  window.scrollTo = vi.fn();
  frames = [];
  now = 0;
  vi.stubGlobal('requestAnimationFrame', (call: FrameRequestCallback) => frames.push(call));
  vi.stubGlobal('cancelAnimationFrame', () => (frames = []));
  vi.stubGlobal('performance', { ...performance, now: () => now });
});
afterEach(() => {
  cleanup();
  vi.useRealTimers();
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});

async function open(hash = '#/match/s1-1/round/1', files: Record<string, unknown> = FILES) {
  window.location.hash = hash;
  // Setting the hash tells the page a moment later. That must be over before the test starts.
  await new Promise((done) => setTimeout(done));
  const { answer, asked } = serve(files);
  vi.stubGlobal('fetch', vi.fn(answer));
  const page = render(<App />);
  if (hash.includes('/round/')) await screen.findByRole('group', { name: /^Map of/ });
  else await screen.findByRole('navigation', { name: 'All rounds' });
  return { asked, page: page.container };
}

const click = (name: string | RegExp) => fireEvent.click(screen.getByRole('button', { name }), { detail: 1 });
const press = (key: string, more = {}) => fireEvent.keyDown(document.activeElement ?? document.body, { key, ...more });
const seek = (time: number) => act(() => useClock.getState().seek(time));
const timer = () => screen.getByRole('timer').textContent;
const pressed = (name: RegExp) => screen.getByRole('button', { name }).getAttribute('aria-pressed');
const marks = (page: Element) => [...page.querySelectorAll('[data-player]')].map((m) => m.getAttribute('data-player')).sort();
const hash = (wanted: string) => waitFor(() => expect(window.location.hash).toBe(wanted));
const roundLink = (n: number) => within(screen.getByRole('navigation', { name: 'All rounds' })).getByRole('link', { name: new RegExp(`^Round ${n}\\.`) });
/** A click on a link, with the history entry and the event that the browser makes. */
const follow = (to: string) =>
  act(async () => {
    window.location.hash = to;
    await new Promise((done) => setTimeout(done));
  });

describe('the strip of rounds', () => {
  it('says winner, side, ending and round types in the order of the series, and opens at zero', async () => {
    await open('#/match/s1-1');
    expect(roundLink(1).getAttribute('aria-label')).toBe('Round 1. Red won on attack: spike exploded. Red: Gun round. Blue: Low buy. 1:0 after it.');
    expect(roundLink(2).getAttribute('aria-label')).toBe('Round 2. Blue won on defense: everyone eliminated. Red: Gun round. Blue: Low buy. 1:1 after it.');
    expect(roundLink(2).getAttribute('href')).toBe('#/match/s1-1/round/2');
    const [, red, blue] = roundLink(2).children;
    expect(red?.querySelector('svg'), 'the sign is in the row of the winner').toBeNull();
    expect(blue?.querySelector('svg')).toBeTruthy();
    await follow('#/match/s1-1/round/2');
    expect(timer()).toBe('1:40');
    expect(roundLink(2).getAttribute('aria-current')).toBe('true');
    expect(roundLink(1).getAttribute('aria-current')).toBeNull();
  });

  it('keeps the selection from round to round', async () => {
    await open();
    seek(20);
    click(/^cat/);
    for (const link of [roundLink(2), screen.getByRole('link', { name: 'Next round' })]) expect(link.getAttribute('href')).toBe('#/match/s1-1/round/2?sel=pcat');
  });
});

describe('the maps of a match', () => {
  it('imports the other map when it is opened, with progress, and stays in the replay', async () => {
    const game = { id: 's1-1', n: 1, map: 'haven', mapFile: 'haven', score: [13, 9] as [number, number], ready: true, whyNot: null };
    let imported = false;
    let finish = () => {};
    const { asked } = await open('#/match/s1-1/round/1', {
      ...FILES,
      'data/catalog.json': catalog(series('s1', { games: [game, { ...game, id: 's1-2', n: 2, map: 'bind', mapFile: 'bind', ready: false }] })),
      'api/status': status(),
      'data/games/s1-2.json': () => (imported ? match({ id: 's1-2', map: 'bind', players, rounds: [played()] }) : undefined),
      'POST api/games/s1-2/import': () =>
        new Promise((done) => {
          finish = () => {
            imported = true;
            done({ state: 'done', progress: 1, problem: null });
          };
        }),
    });
    // The browser opens the menu with the space bar, so the replay must leave that key alone.
    expect(fireEvent.keyDown(screen.getByText('Other maps', { selector: 'summary' }), { key: ' ' })).toBe(true);
    expect(useClock.getState().playing).toBe(false);
    const tab = await screen.findByRole('link', { name: /Bind.*not imported yet/ });
    await follow(tab.getAttribute('href') ?? '');
    expect(await screen.findByRole('progressbar')).toBeTruthy();
    act(() => finish());
    expect(await screen.findByRole('group', { name: 'Map of Bind' })).toBeTruthy();
    expect(asked.filter((a) => a.startsWith('POST'))).toEqual(['POST api/games/s1-2/import']);
  });
});

describe('money and gear', () => {
  it("shows each team's round type and loadout, and what each player held", async () => {
    await open();
    const red = screen.getByRole('region', { name: 'Red' });
    expect(within(red).getByText('Gun round. Loadout 21,000')).toBeTruthy();
    const ann = within(red).getByRole('button', { name: /^ann/ });
    expect(within(ann).getByText('Operator')).toBeTruthy();
    expect(ann.getAttribute('title')).toBe('Held Sheriff, Operator, Heavy Shield, Spike');
    expect(ann.getAttribute('aria-label')).toContain('Held Sheriff, Operator, Heavy Shield, Spike');
    expect(within(within(red).getByRole('button', { name: /^dan/ })).getByText('Ghost')).toBeTruthy();
    expect(screen.getByRole('button', { name: /^bob/ }).getAttribute('title')).toBeNull();
  });
});

describe('the filter', () => {
  const bar = () => screen.queryByRole('button', { name: /^0:35, ann killed bob/ });
  const nextFromStart = () => {
    seek(0);
    click('Next event');
    return useClock.getState().time;
  };

  it('shows one player and their events only, until Everyone or Escape', async () => {
    const { page } = await open();
    click(/^cat/);
    seek(41);
    expect(marks(page)).toEqual(['cat']);
    expect(page.querySelectorAll('.shot, .spike')).toHaveLength(0);
    expect(screen.queryByText('ann killed bob')).toBeNull();
    expect(bar()).toBeNull();
    expect(screen.queryByText('Planted')).toBeNull();
    expect(screen.getByText('2 v 1'), 'the count is still of everyone').toBeTruthy();
    expect(timer()).toBe('0:34');
    expect(nextFromStart(), 'only the end of the round').toBe(75);

    click('Everyone');
    seek(41);
    expect(marks(page)).toEqual(['ann', 'bob', 'cat', 'dan']);
    expect(page.querySelectorAll('.shot, .spike')).toHaveLength(2);
    expect(screen.getByText('ann killed bob')).toBeTruthy();
    expect(screen.getByText('Planted')).toBeTruthy();
    expect(pressed(/^Everyone/)).toBe('true');

    click(/^bob/);
    expect(marks(page)).toEqual(['bob']);
    expect(page.querySelectorAll('.shot')).toHaveLength(1);
    expect(page.querySelector('.spike'), 'ann planted it').toBeNull();
    expect(screen.getByText('ann killed bob')).toBeTruthy();
    expect(bar()).toBeTruthy();
    expect(nextFromStart()).toBe(40);
    press('Escape');
    expect(marks(page)).toHaveLength(4);
    expect(nextFromStart()).toBe(30);
  });

  it('shows one team, toggles it off, and works from a mark on the map', async () => {
    const { page } = await open();
    click(/^Blue/);
    seek(31);
    expect(marks(page)).toEqual(['bob', 'cat']);
    expect(page.querySelector('.spike'), 'the other team planted').toBeNull();
    click(/^Blue/);
    expect(marks(page)).toHaveLength(4);
    click(/^Red/);
    expect(marks(page)).toEqual(['ann', 'dan']);
    expect(page.querySelector('.spike')).toBeTruthy();
    click('Everyone');
    fireEvent.click(page.querySelector('[data-player="dan"]') as Element);
    expect(marks(page)).toEqual(['dan']);
    expect(pressed(/^dan/)).toBe('true');
  });

  it('gives a plant by nobody known to the attackers', async () => {
    const rounds = [played(1, { plant: { t: 30, player: null, pos: [3400, 0] } })];
    const { page } = await open('#/match/s1-1/round/1?t=31&sel=t1', { ...FILES, 'data/games/s1-1.json': match({ players, rounds }) });
    expect(page.querySelector('.spike')).toBeTruthy();
    click(/^Blue/);
    expect(page.querySelector('.spike')).toBeNull();
  });

  it('does not confuse a player and a team with the same ID', async () => {
    const same = players.map((p) => (p.id === 'bob' ? { ...p, id: '1' } : p));
    const rounds = [played(1, { positions: { ann: [[0, 0, 0]], dan: [[0, 100, 100]], '1': [[0, 0, 4000]], cat: [[0, 0, 3000]] } })];
    const files = { ...FILES, 'data/games/s1-1.json': match({ players: same, rounds }) };
    const { page } = await open('#/match/s1-1/round/1?sel=p1', files);
    expect(marks(page)).toEqual(['1']);
    await follow('#/match/s1-1/round/1?sel=t1');
    expect(marks(page)).toEqual(['ann', 'dan']);
  });
});

describe('the address', () => {
  it('opens the moment and the selection it names', async () => {
    const { page } = await open('#/match/s1-1/round/1?t=40&sel=pbob');
    expect(timer()).toBe('0:35');
    expect(marks(page)).toEqual(['bob']);
    expect(screen.getByText('ann killed bob')).toBeTruthy();
  });

  it('follows seeking and selecting without new history entries', async () => {
    await open();
    const entries = window.history.length;
    seek(18.24);
    click(/^ann/);
    await hash('#/match/s1-1/round/1?t=18.24&sel=pann');
    seek(0);
    click('Everyone');
    await hash('#/match/s1-1/round/1');
    expect(window.history.length).toBe(entries);
  });

  it('brings back round, time and selection on going back', async () => {
    const { page } = await open();
    seek(41);
    click(/^Red/);
    await hash('#/match/s1-1/round/1?t=41&sel=t1');
    await follow(screen.getByRole('link', { name: 'Next round' }).getAttribute('href') ?? '');
    expect(screen.getByText('Round 2 of 2')).toBeTruthy();
    expect(timer()).toBe('1:40');
    act(() => window.history.back());
    await screen.findByText('Round 1 of 2');
    await waitFor(() => expect(timer()).toBe('0:34'));
    expect(marks(page)).toEqual(['ann', 'dan']);
  });

  it('takes a link to another moment of the same round', async () => {
    await open();
    await follow('#/match/s1-1/round/1?t=40');
    expect(timer()).toBe('0:35');
    await follow(roundLink(1).getAttribute('href') ?? '');
    expect(timer()).toBe('1:40');
  });

  it('does not write over a link that was not read yet', async () => {
    await open();
    await act(async () => {
      window.location.hash = '#/match/s1-1/round/1?t=50';
      useClock.getState().seek(10);
      expect(window.location.hash).toBe('#/match/s1-1/round/1?t=50');
      await new Promise((done) => setTimeout(done));
    });
    expect(useClock.getState().time).toBe(50);
  });

  it.each([
    ['?t=soon&sel=pnobody', 0, '#/match/s1-1/round/1'],
    ['?t=9999&sel=x1', 82, '#/match/s1-1/round/1?t=82'],
    ['?t=-9999&sel=p%E0%A4%A', -30, '#/match/s1-1/round/1?t=-30'],
  ])('shrugs off %s', async (query, time, written) => {
    await open(`#/match/s1-1/round/1${query}`);
    expect(useClock.getState().time).toBe(time);
    expect(pressed(/^Everyone/)).toBe('true');
    await hash(written);
  });

  it('does not break on a mistyped match', async () => {
    window.location.hash = '#/match/%E0%A4%A/round/1';
    vi.stubGlobal('fetch', vi.fn(serve(FILES).answer));
    render(<App />);
    expect(await screen.findByText('This match is not in the list')).toBeTruthy();
  });

  it('is written fewer than 100 times in 30 seconds while it plays', async () => {
    await open();
    vi.useFakeTimers({ toFake: ['setTimeout', 'clearTimeout', 'Date'] });
    const writes = vi.spyOn(window.history, 'replaceState');
    click('Play');
    for (let i = 0; i < 1875; i++) {
      act(() => {
        now += 16;
        vi.advanceTimersByTime(16);
        for (const call of frames.splice(0)) call(now);
      });
    }
    // Thirty seconds went by.
    expect(writes.mock.calls.length).toBeGreaterThanOrEqual(30);
    expect(writes.mock.calls.length).toBeLessThan(100);
    click('Pause');
    act(() => void vi.advanceTimersByTime(400));
    expect(window.location.hash).toBe('#/match/s1-1/round/1?t=30');
  });
});
