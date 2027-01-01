// @vitest-environment jsdom
import { act, cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { App } from '../App';
import type { Series } from '../data/types';
import { catalog, drawing, match, played, players, serve, series, status } from '../testing';
import { useClock } from './clock';

const game = (id: string, change: Partial<Series['games'][number]> = {}) => ({ id, n: 1, map: 'haven', mapFile: 'haven', score: [13, 9] as [number, number], ready: true, whyNot: null, ...change });
/** Red also plays Green. There, Red is the second team. */
const GREEN = [{ id: '3', name: 'Green' }, { id: '1', name: 'Red' }];
const others = [...players.filter((p) => p.team === '1'), { id: 'eve', name: 'eve', team: '3', agent: 'jett' }];
const sides = { '1': { side: 'defense' as const, buy: 'gun' as const, loadout: 21_000, money: 0 }, '3': { side: 'attack' as const, buy: 'gun' as const, loadout: 21_000, money: 0 } };
const FILES = {
  'data/catalog.json': catalog(
    series('s1'),
    series('s2', { date: '2026-03-04', teams: GREEN, games: [game('s2-1')] }),
    series('s3', { games: [game('s3-1', { mapFile: 'haven-old' })] }),
  ),
  'data/games/s1-1.json': match({ players, rounds: [played(1), played(2, { winner: '2', kills: [], decided: 50 }), played(3)] }),
  'data/games/s2-1.json': match({
    id: 's2-1', date: '2026-03-04', players: others, teams: GREEN.map((t) => ({ ...t, score: 9 })),
    rounds: [played(4, { id: 's2-1:4', teams: sides, kills: [], positions: { ann: [[0, 0, 0]], dan: [[0, 100, 100]], eve: [[0, 2000, 2000]] } })],
  }),
  'data/drawings/haven.json': drawing(),
};

beforeEach(() => {
  window.scrollTo = vi.fn();
});
afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

async function open(hash: string, files: Record<string, unknown> = FILES) {
  window.location.hash = hash;
  // Setting the hash tells the page a moment later. That must be over before the test starts.
  await new Promise((done) => setTimeout(done));
  const { answer, asked } = serve(files);
  vi.stubGlobal('fetch', vi.fn(answer));
  const page = render(<App />);
  return { asked, page: page.container };
}
async function together(hash: string, files?: Record<string, unknown>) {
  const opened = await open(hash, files);
  await screen.findByRole('group', { name: 'Map of Haven' });
  return opened;
}
const follow = (to: string | null) =>
  act(async () => {
    window.location.hash = to ?? '';
    await new Promise((done) => setTimeout(done));
  });
const link = (name: string | RegExp) => screen.getByRole('link', { name }).getAttribute('href');
const click = (name: string | RegExp) => fireEvent.click(screen.getByRole('button', { name }), { detail: 1 });
const seek = (time: number) => act(() => useClock.getState().seek(time));
const timer = () => screen.getByRole('timer').textContent;
const hash = (wanted: string) => waitFor(() => expect(window.location.hash).toBe(wanted));
const dots = (page: Element) => [...page.querySelectorAll('[data-player]')].map((m) => `${m.getAttribute('data-round')} ${m.getAttribute('data-player')}`).sort();
const dot = (page: Element, round: string, player: string) => page.querySelector(`[data-round="${round}"][data-player="${player}"]`) as Element;

describe('many rounds together', () => {
  it('shows everyone at the moment of the link, and a click on a dot opens their round there', async () => {
    const { page } = await together('#/rounds/s1-1:1,2?t=10');
    expect(timer()).toBe('1:30');
    expect(dots(page)).toEqual(['s1-1:1 ann', 's1-1:1 bob', 's1-1:1 cat', 's1-1:1 dan', 's1-1:2 ann', 's1-1:2 bob', 's1-1:2 cat', 's1-1:2 dan']);
    fireEvent.click(dot(page, 's1-1:2', 'bob'));
    await hash('#/match/s1-1/round/2/of/s1-1:1,2?t=10');
    expect(await screen.findByText('Round 2, 2 of 2 in the list')).toBeTruthy();
    expect(timer()).toBe('1:30');
  });

  it('goes through the list one by one at the same moment, across matches, and back', async () => {
    await together('#/rounds/s1-1:1,3;s2-1:4?t=10');
    await follow(link('One by one'));
    expect(await screen.findByText('Round 1, 1 of 3 in the list')).toBeTruthy();
    expect(screen.queryByRole('link', { name: 'Previous round' })).toBeNull();
    await follow(link('Next round'));
    expect(await screen.findByText('Round 3, 2 of 3 in the list')).toBeTruthy();
    await follow(link('Next round'));
    expect(await screen.findByText('Round 4, 3 of 3 in the list')).toBeTruthy();
    expect(timer()).toBe('1:30');
    expect(screen.queryByRole('link', { name: 'Next round' })).toBeNull();
    expect(link('Show 3 rounds together')).toBe('#/rounds/s1-1:1,3;s2-1:4?t=10');
  });

  it('keeps the list, the time and the filter in the address', async () => {
    const { page } = await together('#/rounds/s1-1:1,2');
    const entries = window.history.length;
    seek(12.5);
    click('Players');
    click('ann');
    await hash('#/rounds/s1-1:1,2?t=12.5&sel=pann');
    expect(window.history.length).toBe(entries);
    expect(dots(page)).toEqual(['s1-1:1 ann', 's1-1:2 ann']);
    cleanup();
    const again = await together(window.location.hash);
    expect(timer()).toBe('1:28');
    expect(dots(again.page)).toEqual(['s1-1:1 ann', 's1-1:2 ann']);
    fireEvent.keyDown(document.body, { key: 'Escape' });
    expect(dots(again.page)).toHaveLength(8);
  });

  it('takes decided rounds off the map and says how many', async () => {
    const { page } = await together('#/rounds/s1-1:1,2?t=51');
    expect(new Set(dots(page).map((d) => d.split(' ')[0]))).toEqual(new Set(['s1-1:1']));
    expect(screen.getByText('1 already decided, so not on the map.')).toBeTruthy();
    seek(10);
    expect(dots(page)).toHaveLength(8);
  });

  it('gives a team that is in every match one color, also when a round is opened', async () => {
    const { page } = await together('#/rounds/s1-1:1;s2-1:4?t=10');
    for (const round of ['s1-1:1', 's2-1:4']) expect(dot(page, round, 'ann').classList.contains('one')).toBe(true);
    expect(dot(page, 's1-1:1', 'bob').classList.contains('two')).toBe(true);
    expect(dot(page, 's2-1:4', 'eve').classList.contains('two')).toBe(true);
    click('Players');
    expect(screen.getByRole('region', { name: 'Opponents' })).toBeTruthy();
    fireEvent.click(dot(page, 's2-1:4', 'eve'));
    await screen.findByText('Round 4, 2 of 2 in the list');
    await screen.findByRole('group', { name: 'Map of Haven' });
    expect(page.querySelector('[data-player="ann"]')?.classList.contains('one')).toBe(true);
  });

  it('names the round of a dot and brings it out, from the map and from the list', async () => {
    const { page } = await together('#/rounds/s1-1:1;s2-1:4?t=10');
    fireEvent.pointerEnter(dot(page, 's2-1:4', 'eve'));
    fireEvent.pointerOver(dot(page, 's2-1:4', 'eve'));
    expect(page.querySelector('.tip')?.textContent).toBe('eve, JettRound 4 against Red, 4 Mar 2026. Alive, last seen 10 s ago');
    expect(page.querySelectorAll('.of-round')).toHaveLength(3);
    fireEvent.pointerOut(dot(page, 's2-1:4', 'eve'));
    const list = within(screen.getByRole('list', { name: 'Rounds in the list' }));
    fireEvent.focus(list.getByRole('link', { name: /^Round 1/ }));
    expect(new Set([...page.querySelectorAll('.of-round')].map((m) => m.getAttribute('data-round')))).toEqual(new Set(['s1-1:1']));
  });

  it('does not keep the others dimmed once the round that is pointed at is decided', async () => {
    const { page } = await together('#/rounds/s1-1:1,2?t=49');
    fireEvent.pointerOver(dot(page, 's1-1:2', 'bob'));
    expect(page.querySelector('.pointing')).toBeTruthy();
    // The dot disappears under the pointer, and the browser never says that the pointer left.
    seek(51);
    expect(page.querySelector('.pointing')).toBeNull();
    fireEvent.focus(screen.getByRole('link', { name: /^Round 2/ }));
    expect(page.querySelector('.pointing'), 'from the list too').toBeNull();
  });

  it('says which rounds it had to leave out', async () => {
    const { page, asked } = await together('#/rounds/s1-1:1,99;s3-1:1,2;gone:1');
    expect(screen.getByText('1 of 5 rounds are shown.').closest('p')?.textContent).toContain("Left out: 2 on another map or an older version of it, 2 that can't be opened here.");
    expect(dots(page)).toHaveLength(4);
    expect(asked).not.toContain('data/games/s3-1.json');
  });

  it('never steps into a round that was left out', async () => {
    await together('#/rounds/s1-1:1,99;gone:1;s3-1:1;s2-1:4?t=10');
    await follow(link('One by one'));
    expect(await screen.findByText('Round 1, 1 of 2 in the list')).toBeTruthy();
    await follow(link('Next round'));
    expect(await screen.findByText('Round 4, 2 of 2 in the list')).toBeTruthy();
    expect(screen.queryByRole('link', { name: 'Next round' })).toBeNull();
  });

  it('imports matches that were never opened', async () => {
    let imported = false;
    const { page } = await together('#/rounds/s1-1:1;s2-1:4', {
      ...FILES,
      'api/status': status(),
      'data/games/s2-1.json': () => (imported ? FILES['data/games/s2-1.json'] : undefined),
      'POST api/games/s2-1/import': () => {
        imported = true;
        return { state: 'done', progress: 1, problem: null };
      },
    });
    expect(dots(page)).toHaveLength(7);
  });

  it.each(['#/rounds', '#/rounds/nonsense', '#/rounds/gone:1,2', '#/rounds/s1-1:98,99'])('explains that %s has nothing to show', async (address) => {
    await open(address);
    expect(await screen.findByText("These rounds can't be opened")).toBeTruthy();
  });
});

describe('links to rounds', () => {
  it('opens all rounds or one side from the match page', async () => {
    await open('#/match/s1-1');
    await screen.findByText('all 3 rounds');
    expect(link('all 3 rounds')).toBe('#/rounds/s1-1:1,2,3');
    expect(link('3 rounds with Red on attack')).toBe('#/rounds/s1-1:1,2,3');
    expect(screen.queryByText(/Blue on attack/)).toBeNull();
  });

  it('opens the rounds behind a gap in the data, if they can be read', async () => {
    const gaps = [{ what: 'a', text: 'No plant spot.', rounds: [1, 3] }, { what: 'b', text: 'One bad round.', rounds: [2] }, { what: 'c', text: 'Not readable.', rounds: [3, 9] }];
    await open('#/match/s1-1', { ...FILES, 'data/reports/s1-1.json': { format: 1, gaps } });
    await screen.findByText('Rounds 1, 3');
    expect(link('Rounds 1, 3')).toBe('#/rounds/s1-1:1,3');
    expect(link('Round 2')).toBe('#/match/s1-1/round/2');
    expect(screen.queryByRole('link', { name: 'Rounds 3, 9' })).toBeNull();
    expect(screen.getByText('Rounds 3, 9')).toBeTruthy();
  });

  it('opens the whole match together from a round, at the same moment', async () => {
    await together('#/match/s1-1/round/2?t=10&sel=t1');
    expect(link('All together')).toBe('#/rounds/s1-1:1,2,3?t=10&sel=t1');
  });
});
