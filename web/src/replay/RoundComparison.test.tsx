// @vitest-environment jsdom
import { act, cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { App } from '../App';
import { catalog, drawing, match, played, players, series, serve, status } from '../testing';
import { parse, toRound, toRounds, writeList } from '../ui/route';

const FIRST = 's1-1:1';
const SECOND = 's2-1:4';
const first = series('s1');
const second = series('s2');
const at = toRounds([FIRST, SECOND], 10);
const LIST = writeList([FIRST, SECOND]);
const game = (id: string, n: number) => match({
  id,
  players,
  rounds: [played(n, { id: `${id}:${n}`, positions: { ann: [[0, 1000, 1000], [10, 2000, 2000]], bob: [[0, 1000, 3000], [10, 2000, 3000]] } })],
});
const files = {
  'data/catalog.json': catalog(first, second),
  'data/games/s1-1.json': game('s1-1', 1),
  'data/games/s2-1.json': game('s2-1', 4),
  'data/drawings/haven.json': drawing(),
};

beforeEach(() => { window.scrollTo = vi.fn(); });
afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});
function open(hash: string, source: Record<string, unknown> = files) {
  window.location.hash = hash;
  const { answer, asked } = serve(source);
  vi.stubGlobal('fetch', vi.fn(answer));
  const page = render(<App />);
  return { ...page, asked };
}
function go(hash: string) {
  return act(async () => {
    window.location.hash = hash;
    window.dispatchEvent(new HashChangeEvent('hashchange'));
  });
}
const map = () => screen.findByRole('group', { name: 'Map of Haven' }, { timeout: 4000 });
const marks = (view: HTMLElement) => [...view.querySelectorAll('a[data-round]')].map((link) => link.getAttribute('data-round'));

it('makes a round count open the complete set', async () => {
  open('#/match/s1-1', { ...files, 'data/games/s1-1.json': match({ players, rounds: [played(1), played(2)] }) });
  const count = await screen.findByRole('link', { name: 'Open 2 rounds together' }, { timeout: 4000 });
  expect(count.getAttribute('href')).toBe(toRounds([FIRST, 's1-1:2']));
  await go(count.getAttribute('href')!);
  expect(marks(await map())).toContain(FIRST);
});

it('compares exact rounds from different matches and opens a dot at that time', async () => {
  const { asked } = open(at);
  const view = await map();
  expect(marks(view)).toEqual([FIRST, FIRST, SECOND, SECOND]);
  expect((screen.getByRole('slider') as HTMLInputElement).valueAsNumber).toBe(10);
  expect(asked.filter((url) => url === 'data/games/s1-1.json')).toHaveLength(1);
  const dot = view.querySelector(`a[data-round="${SECOND}"]`);
  expect(dot?.getAttribute('href')).toBe(toRound('s2-1', 4, { t: 10, list: LIST }));
  await go(dot!.getAttribute('href')!);
  expect(await screen.findByText('Round 4, 2 of 2 in the list', {}, { timeout: 4000 })).toBeTruthy();
  expect((screen.getByRole('slider') as HTMLInputElement).valueAsNumber).toBe(10);
});

it('can show rounds one by one and restore the full list and moment from the link', async () => {
  open(at);
  const view = await map();
  fireEvent.click(screen.getByRole('button', { name: 'One round' }));
  expect(marks(view)).toEqual([FIRST, FIRST]);
  fireEvent.change(screen.getByLabelText('Round'), { target: { value: '1' } });
  expect(marks(view)).toEqual([SECOND, SECOND]);
  fireEvent.change(screen.getByRole('slider'), { target: { value: '15.25' } });
  const copied = window.location.hash;
  expect(copied).toBe(toRounds([FIRST, SECOND], 15.25));
  cleanup();
  open(copied);
  expect(marks(await map())).toEqual([FIRST, FIRST, SECOND, SECOND]);
  expect((screen.getByRole('slider') as HTMLInputElement).valueAsNumber).toBe(15.25);
  const links = within(screen.getByText('Watch a round').parentElement!);
  expect(links.getByText(/Round 4/).getAttribute('href')).toBe(toRound('s2-1', 4, { t: 15.25, list: LIST }));
});

it('keeps round order, ignores duplicate IDs, and fetches each match once', async () => {
  const extra = 's1-1:8';
  const source = { ...files, 'data/games/s1-1.json': match({ players, rounds: [played(1), played(8, { id: extra })] }) };
  const { asked } = open(toRounds([extra, FIRST, extra]), source);
  await map();
  expect(parse(window.location.hash)).toEqual({ page: 'rounds', ids: [extra, FIRST], selected: null });
  expect(screen.getByRole('heading', { name: '2 rounds on Haven' })).toBeTruthy();
  expect(asked.filter((url) => url === 'data/games/s1-1.json')).toHaveLength(1);
});

it('keeps different map versions out of the same comparison', async () => {
  const other = { ...second, games: second.games.map((g) => ({ ...g, mapFile: 'haven-old' })) };
  const { asked } = open(at, { ...files, 'data/catalog.json': catalog(first, other) });
  expect(await screen.findByText('Choose rounds played on the same version of one map.')).toBeTruthy();
  expect(asked.some((request) => request.startsWith('data/games/'))).toBe(false);
});

it('imports a missing match if the local app is available', async () => {
  let imported = false;
  const { asked } = open(at, {
    ...files,
    'api/status': status(),
    'data/games/s2-1.json': () => imported ? game('s2-1', 4) : undefined,
    'POST api/games/s2-1/import': () => {
      imported = true;
      return { state: 'done', progress: 1, problem: null };
    },
  });
  expect(marks(await map())).toContain(SECOND);
  expect(asked.filter((url) => url === 'POST api/games/s2-1/import')).toHaveLength(1);
});

it('plays a saved made-up round without a server or Riot minimap', async () => {
  const sample = series('s1', { madeUp: true, games: first.games.map((game) => ({ ...game, map: 'foundry', mapFile: 'foundry', ready: true })) });
  const { asked } = open(toRounds([FIRST], 10), {
    'data/catalog.json': catalog(sample),
    'data/games/s1-1.json': { ...game('s1-1', 1), map: 'foundry', madeUp: true },
    'data/drawings/foundry.json': drawing({ map: 'foundry', madeUp: true }),
  });
  const view = await screen.findByRole('group', { name: 'Map of Foundry' });
  expect(marks(view)).toEqual([FIRST, FIRST]);
  expect(screen.getByText('Made-up match')).toBeTruthy();
  expect(asked.some((url) => url.startsWith('POST ') || url.includes('minimaps/'))).toBe(false);
});

it('reports a round removed from a saved match', async () => {
  open(toRounds(['s1-1:9']));
  expect(await screen.findByText('Round 9 is missing from one of the matches.')).toBeTruthy();
});

describe('a round that was opened from a list', () => {
  const link = (name: string | RegExp) => screen.queryByRole('link', { name })?.getAttribute('href') ?? null;

  it('goes on to the next round of the list at the same moment, across matches, and back to all of them', async () => {
    open(toRound('s1-1', 1, { t: 10, list: LIST }));
    expect(await screen.findByText('Round 1, 1 of 2 in the list', {}, { timeout: 4000 })).toBeTruthy();
    // The links take the time of the clock, which is set right after the first drawing.
    await waitFor(() => expect(screen.getByRole('timer').textContent).toBe('1:30'));
    expect(link('Previous round')).toBeNull();
    await go(link('Next round')!);
    expect(await screen.findByText('Round 4, 2 of 2 in the list', {}, { timeout: 4000 })).toBeTruthy();
    await waitFor(() => expect(screen.getByRole('timer').textContent).toBe('1:30'));
    expect(link('Next round')).toBeNull();
    expect(link('Back to the 2 rounds together')).toBe(at);
  });

  it('keeps the list after moving in the round and a reload', async () => {
    open(toRound('s1-1', 1, { t: 10, list: LIST }));
    await map();
    fireEvent.change(screen.getByRole('slider'), { target: { value: '12' } });
    await waitFor(() => expect(window.location.hash).toBe(toRound('s1-1', 1, { t: 12, list: LIST })));
    const copied = window.location.hash;
    cleanup();
    open(copied);
    expect(await screen.findByText('Round 1, 1 of 2 in the list', {}, { timeout: 4000 })).toBeTruthy();
  });

  it('keeps the list in the strip for its own rounds only, and ignores a list without this round', async () => {
    const three = { ...files, 'data/games/s1-1.json': match({ players, rounds: [played(1), played(2), played(3)] }) };
    const list = writeList([FIRST, 's1-1:3']);
    open(toRound('s1-1', 1, { list }), three);
    const strip = within(await screen.findByRole('navigation', { name: 'All rounds' }, { timeout: 4000 }));
    const hrefs = strip.getAllByRole('link').map((a) => a.getAttribute('href'));
    expect(hrefs).toEqual([toRound('s1-1', 1, { list }), toRound('s1-1', 2), toRound('s1-1', 3, { list })]);
    await go(toRound('s1-1', 2, { list }));
    expect(screen.getByText('Round 2 of 3')).toBeTruthy();
    expect(link(/rounds together/)).toBeNull();
  });
});

describe('who is shown', () => {
  const choose = (text: string) => {
    const select = screen.getByLabelText('Show') as HTMLSelectElement;
    fireEvent.change(select, { target: { value: [...select.options].find((o) => o.text === text)!.value } });
  };

  it('narrows to a player or a team, and keeps that in the links', async () => {
    open(at);
    const view = await map();
    choose('ann');
    expect(marks(view)).toEqual([FIRST, SECOND]);
    const ann = { kind: 'player', id: 'ann' } as const;
    expect(view.querySelector('a[data-round]')?.getAttribute('href')).toBe(toRound('s1-1', 1, { t: 10, selected: ann, list: LIST }));
    await waitFor(() => expect(window.location.hash).toBe(toRounds([FIRST, SECOND], 10, ann)));
    const copied = window.location.hash;
    cleanup();
    open(copied);
    const again = await map();
    expect(marks(again)).toEqual([FIRST, SECOND]);
    choose('Everyone');
    expect(marks(again)).toHaveLength(4);
    choose('All of Blue');
    expect([...again.querySelectorAll('a[data-round]')].map((a) => a.getAttribute('aria-label')?.split(' ')[0])).toEqual(['bob', 'bob']);
  });

  it('shows everyone if nobody in the list has that ID', async () => {
    open(toRounds([FIRST, SECOND], 10, { kind: 'player', id: 'nobody' }));
    expect(marks(await map())).toHaveLength(4);
  });
});

it('starts the bar 30 seconds before the barriers drop, but still opens an earlier moment', async () => {
  const waited = { ...files, 'data/games/s1-1.json': match({ players, rounds: [played(1, { start: -240 }), played(2)] }) };
  const ids = [FIRST, 's1-1:2'];
  open(toRounds(ids, 10), waited);
  await map();
  expect((screen.getByRole('slider') as HTMLInputElement).min).toBe('-30');
  await go(toRounds(ids, -45));
  await waitFor(() => expect(screen.getByText('−0:45')).toBeTruthy());
});

it('leaves out rounds that cannot be opened, says so, and never steps into them', async () => {
  const closed = series('s3', { games: first.games.map((g) => ({ ...g, id: 's3-1', whyNot: 'No positions' })) });
  const ids = ['gone-1:1', FIRST, 's1-1:9', 's3-1:1', 'cut', SECOND];
  open(toRounds(ids, 10), { ...files, 'data/catalog.json': catalog(first, second, closed) });
  expect(marks(await map())).toEqual([FIRST, FIRST, SECOND, SECOND]);
  expect(screen.getByText(/2 of 6 rounds are shown/).textContent).toBe("2 of 6 rounds are shown. 4 can't be opened on this computer.");
  expect(screen.getAllByText(/Round 4/, { selector: 'a' })[0]?.getAttribute('href')).toBe(toRound('s2-1', 4, { t: 10, list: LIST }));
});

it("opens one team's attack rounds from the match page", async () => {
  const swapped = { '1': { side: 'defense', buy: 'gun', loadout: 1, money: 1 }, '2': { side: 'attack', buy: 'gun', loadout: 1, money: 1 } } as const;
  open('#/match/s1-1', { ...files, 'data/games/s1-1.json': match({ players, rounds: [played(1), played(2), played(3, { teams: swapped })] }) });
  expect((await screen.findByRole('link', { name: '2 with Red on attack' }, { timeout: 4000 })).getAttribute('href')).toBe(toRounds([FIRST, 's1-1:2']));
  expect(screen.getByRole('link', { name: '1 with Blue on attack' }).getAttribute('href')).toBe(toRounds(['s1-1:3']));
});
