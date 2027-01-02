// @vitest-environment jsdom
import { act, cleanup, fireEvent, render, screen, within } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { App } from '../App';
import type { Catalog, LineupSpot, Lineups, PlanWithSigns, RepeatedAbility, Series } from '../data/types';
import { catalog, drawing, serve, series, status } from '../testing';
import { gamesOf, readAsked, usualGames, writeAsked } from './asked';
import { whenOf } from './words';

const played = (n: number, change: Partial<Series> = {}, game = {}): Series =>
  series(`s${n}`, { date: `2026-01-0${n}`, games: [{ id: `s${n}-1`, n: 1, map: 'haven', mapFile: 'haven', score: [13, 9], ready: true, whyNot: null, ...game }], ...change });

const spot = (place: string | null, rounds: string[], change: Partial<LineupSpot> = {}): LineupSpot => ({
  pos: [1000, 1000, 0], view: [1, 0, 0], place, t: -16.2, rounds: rounds.length, games: 2, rough: false, throws: rounds.map((round, i) => ({ round, t: -16 - i, cast: `c${i + 5}` })), stance: { pos: [900, 950, 10], view: [0, 1, 0] }, confirmed: null, ...change,
});
const ability = (change: Partial<RepeatedAbility> = {}): RepeatedAbility => ({
  side: 'defense', player: 'ann', agent: 'viper', ability: 'toxic-screen', used: ['s1-1:1', 's1-1:2', 's2-1:1', 's2-1:2'], repeated: ['s1-1:1', 's1-1:2', 's2-1:1'], label: 'prepare',
  spots: [spot('B Site', ['s1-1:1', 's1-1:2', 's2-1:1']), spot('near A', ['s1-1:2'], { rough: true, t: 12 })], ...change,
});
const ALL = [
  ability(),
  ability({ player: 'dan', agent: 'omen', ability: 'paranoia', label: 'mixed', repeated: [], spots: [] }),
  ability({ side: 'attack', ability: 'snake-bite', label: null, used: ['s1-1:9'], repeated: [], spots: [] }),
];
const GROUP: PlanWithSigns = {
  mapFile: 'haven', team: '1', side: 'defense', buy: 'gun', rounds: 4,
  plans: [
    { name: 'Heavy C', rounds: ['s1-1:1', 's2-1:1', 's2-1:2'], won: ['s2-1:1'], signs: [{ player: 'ann', agent: 'viper', ability: 'toxic-screen', spot: 2, rounds: ['s1-1:1', 's1-1:2', 's2-1:1'], followed: ['s1-1:1', 's2-1:1'], late: ['s1-1:2'] }] },
    { name: 'Balanced', rounds: ['s1-1:2'], won: [], signs: [] },
  ],
};
const lineups = (games: string[], change: Partial<Lineups> = {}): Lineups => ({
  format: 2, team: '1', games, hasPlaces: true, players: { ann: 'ann', dan: 'dan' }, rounds: { attack: ['s1-1:9'], defense: ['s1-1:1', 's1-1:2', 's1-1:3', 's2-1:1', 's2-1:2'] }, abilities: ALL, plans: { why: null, sites: ['A', 'B', 'C'], groups: [GROUP] }, ...change,
});
const TWO = catalog(played(2), played(1));
const FILES = { 'data/catalog.json': TWO, 'data/drawings/haven.json': drawing(), 'data/lineups/1_s1-1_s2-1.json': lineups(['s1-1', 's2-1']) };

beforeEach(() => vi.stubGlobal('scrollTo', vi.fn()));
afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  window.location.hash = '';
});

async function open(files: Record<string, unknown> = FILES, hash = '#/match/s2-1/lineups?team=1') {
  window.location.hash = hash;
  const { answer, asked } = serve(files);
  vi.stubGlobal('fetch', vi.fn(answer));
  await act(async () => void render(<App />));
  return asked;
}
const board = () => screen.findByRole('group', { name: 'Map of Haven' });
const pressed = (name: RegExp) => screen.getByRole('button', { name }).getAttribute('aria-pressed');

describe('which games count', () => {
  const many: Catalog = catalog(...[9, 8, 7, 6, 5, 4, 3, 2, 1].map((n) => played(n)));

  it('takes the open game and the five latest others', () => {
    const all = gamesOf(many, '1', 'haven', false);
    expect(usualGames(all, 's1-1')).toEqual(['s9-1', 's8-1', 's7-1', 's6-1', 's5-1', 's1-1']);
    expect(usualGames(all, 's9-1')).toEqual(['s9-1', 's8-1', 's7-1', 's6-1', 's5-1', 's4-1']);
  });

  it('leaves out other teams, other versions of the map, and games that cannot be opened', () => {
    const some = catalog(played(1), played(2, { teams: [{ id: '7', name: 'Red' }, { id: '2', name: 'Blue' }] }), played(3, {}, { mapFile: 'haven-old' }), played(4, {}, { whyNot: 'No.' }), played(5, {}, { ready: false }));
    const ids = (canImport: boolean) => gamesOf(some, '1', 'haven', canImport).map((p) => p.game.id);
    expect(ids(false)).toEqual(['s1-1']);
    expect(ids(true)).toEqual(['s5-1', 's1-1']);
  });
});

it('keeps every choice in the address', () => {
  const asked = { team: '1', side: 'attack' as const, player: 'p1', ability: "fight/night's", open: 'p1 kay/o frag/ment', spot: 3, games: ['a-1', 'b-2'] };
  expect(readAsked(writeAsked(asked))).toEqual(asked);
  expect(readAsked('side=left&spot=-1')).toMatchObject({ side: undefined, spot: undefined, games: undefined });
});

it.each([[-16.4, '16 s before the barriers drop'], [-0.4, 'As the barriers drop'], [0.3, 'As the barriers drop'], [12.5, '13 s into the round']])('says %s s as "%s"', (t, text) => {
  expect(whenOf(t)).toBe(text);
});

it('sorts abilities by what to do about them, and shows the spots of the first', async () => {
  await open();
  await board();
  expect(screen.getByRole('heading', { level: 1 }).textContent).toBe('Red on Haven');
  expect(screen.getByText('2 of 2 games')).toBeTruthy();
  expect(within(screen.getByRole('region', { name: 'Prepare for these spots' })).getByRole('button').textContent).toBe('VToxic Screen ann 3 of 4');
  expect(within(screen.getByRole('region', { name: 'They mix it up' })).getByRole('button').textContent).toBe('OParanoia dan 0 of 4');
  expect(screen.getByText('2 spots cover 3 of the 4 rounds where ann used it.')).toBeTruthy();
  expect(screen.getByRole('button', { name: '1 B Site 3 of 5 16 s before the barriers drop' }).getAttribute('aria-pressed')).toBe('true');
  expect(screen.getByRole('button', { name: /Near A.*rough position/ })).toBeTruthy();
  expect(screen.getByRole('link', { name: 'Watch 3 rounds' }).getAttribute('href')).toBe('#/rounds?r=s1-1%3A1&r=s1-1%3A2&r=s2-1%3A1&t=-16.2&sel=pann');
});

it('opens each round at the moment of the throw, with the throw in 3D', async () => {
  await open();
  await board();
  const href = (name: string) => screen.getAllByRole('link', { name }).map((a) => a.getAttribute('href'));
  expect(href('Round 2, 17 s before the barriers drop')).toEqual(['#/match/s1-1/round/2?t=-17&sel=pann&cast=c6']);
  expect(href('Round 1, 16 s before the barriers drop')).toEqual(['#/match/s1-1/round/1?t=-16&sel=pann&cast=c5']);
  const row = screen.getByRole('row', { name: /Near A, rough position/ });
  expect(within(row).getByRole('link').textContent).toBe('1 of 5 rounds');
});

it('chooses a spot in the list or on the map, and the address remembers it', async () => {
  await open();
  const map = await board();
  fireEvent.keyDown(within(map).getByRole('button', { name: 'Spot 2: Near A, 1 round' }), { key: 'Enter' });
  expect(pressed(/^Spot 2/)).toBe('true');
  expect(screen.getByRole('link', { name: 'Watch 1 round' })).toBeTruthy();
  expect(window.location.hash).toContain('spot=2');
  fireEvent.click(screen.getByRole('button', { name: /^1 B Site/ }));
  expect(pressed(/^Spot 1/)).toBe('true');
});

it('draws the aim, but not for an ability that is placed on a map screen', async () => {
  await open();
  const map = await board();
  expect(map.querySelectorAll('.lineup-aim')).toHaveLength(2);
  expect(map.querySelectorAll('.lineup-aim.chosen')).toHaveLength(1);
  cleanup();
  await open({ ...FILES, 'data/lineups/1_s1-1_s2-1.json': lineups(['s1-1', 's2-1'], { abilities: [ability({ agent: 'astra', ability: 'nova-pulse' })] }) });
  expect((await board()).querySelector('.lineup-aim')).toBeNull();
});

it.each([[1, 0], [0, 1], [-1, 0], [0, -1], [0.6, 0.8]])('points the aim line the way the player looked: %s, %s', async (x, y) => {
  const looked = [spot('B Site', ['s1-1:1', 's2-1:1'], { view: [x, y, 0] }), spot('A Site', ['s1-1:2', 's2-1:2'], { pos: [1000 + x * 500, 1000 + y * 500, 0] })];
  await open({ ...FILES, 'data/lineups/1_s1-1_s2-1.json': lineups(['s1-1', 's2-1'], { abilities: [ability({ spots: looked })] }) });
  const map = await board();
  const [x1, y1, x2, y2] = map.querySelector('.lineup-aim.chosen')!.getAttribute('d')!.match(/-?[\d.]+/g)!.map(Number) as [number, number, number, number];
  // The second spot lies exactly where the player at the first one looked, so the map itself says which way that is.
  const [x3, y3] = within(map).getByRole('button', { name: /^Spot 2/ }).getAttribute('transform')!.match(/-?[\d.]+/g)!.map(Number) as [number, number];
  const turned = Math.atan2(y2 - y1, x2 - x1) - Math.atan2(y3 - y1, x3 - x1);
  expect(Math.cos(turned)).toBeGreaterThan(0.99);
});

it('filters by player, ability and side', async () => {
  await open();
  await board();
  fireEvent.change(screen.getByLabelText('Player'), { target: { value: 'dan' } });
  expect(screen.queryByRole('button', { name: /Toxic Screen ann/ })).toBeNull();
  expect(screen.getByText(/dan used it in 4 rounds, but never often enough/)).toBeTruthy();
  expect(screen.queryByText(/lineups? on defense/)).toBeNull();
  expect(screen.getByRole('table', { name: 'Plans and their early signs' }), 'the plans belong to the whole team').toBeTruthy();
  fireEvent.change(screen.getByLabelText('Player'), { target: { value: '' } });
  fireEvent.change(screen.getByLabelText('Ability'), { target: { value: 'toxic-screen' } });
  expect(screen.queryByRole('button', { name: /Paranoia/ })).toBeNull();
  fireEvent.click(screen.getByRole('button', { name: 'On attack' }));
  expect(screen.getByText(/Nobody used this on this side/)).toBeTruthy();
  fireEvent.click(screen.getByRole('button', { name: 'Clear the filters' }));
  expect(screen.getByRole('region', { name: 'Used in fewer than 15 rounds' })).toBeTruthy();
  fireEvent.click(screen.getByRole('button', { name: 'Look at the other side' }));
  expect(screen.getByRole('region', { name: 'Prepare for these spots' })).toBeTruthy();
});

it('counts again when a game is taken out, and remembers the choice', async () => {
  const files = { ...FILES, 'data/catalog.json': catalog(played(3), played(2), played(1)), 'data/lineups/1_s1-1_s2-1_s3-1.json': lineups(['s1-1', 's2-1', 's3-1']) };
  const asked = await open(files);
  await board();
  await act(async () => void fireEvent.click(screen.getByRole('checkbox', { name: '3 Jan 2026, Blue 13:9' })));
  expect(screen.getByText('2 of 3 games')).toBeTruthy();
  expect(asked.at(-1)).toBe('data/lineups/1_s1-1_s2-1.json');
  expect(window.location.hash).toContain('g=s2-1&g=s1-1');
  await act(async () => void fireEvent.click(screen.getByRole('checkbox', { name: '3 Jan 2026, Blue 13:9' })));
  expect(window.location.hash, 'the usual games need no list').not.toContain('g=');
});

it('needs at least two games', async () => {
  const asked = await open({ ...FILES, 'data/catalog.json': catalog(played(2)) });
  expect(await screen.findByText('Lineups need at least 2 games')).toBeTruthy();
  expect(screen.getByText('Red has only one game on Haven here.')).toBeTruthy();
  expect(asked.filter((path) => path.includes('lineups'))).toEqual([]);
  cleanup();
  await open(FILES, '#/match/s2-1/lineups?team=1&g=s2-1');
  await act(async () => void fireEvent.click(screen.getByRole('button', { name: 'Use 2 games' })));
  expect(await board()).toBeTruthy();
});

it('shows the other team, with its own score first', async () => {
  await open({ ...FILES, 'data/lineups/2_s1-1_s2-1.json': lineups(['s1-1', 's2-1'], { team: '2' }) });
  await board();
  await act(async () => void fireEvent.click(screen.getByRole('button', { name: 'Blue' })));
  await board();
  expect(screen.getByRole('heading', { level: 1 }).textContent).toBe('Blue on Haven');
  expect(screen.getByRole('checkbox', { name: '2 Jan 2026, Red 9:13' })).toBeTruthy();
});

describe('games that were never opened', () => {
  const closed = catalog(played(3, {}, { ready: false }), played(2, {}, { ready: false }), played(1));
  const done = { state: 'done', progress: 1, problem: null };

  it('are read first, and one that fails is left out', async () => {
    const asked = await open({
      'data/catalog.json': closed, 'api/status': status(), 'data/drawings/haven.json': drawing(),
      'POST api/games/s2-1/import': done, 'POST api/games/s3-1/import': { state: 'failed', progress: 0, problem: 'The file is cut short.' },
      'data/lineups/1_s1-1_s2-1.json': lineups(['s1-1', 's2-1']),
    });
    await board();
    expect(screen.getByText(/1 game could not be read, so the counts use the other 2\. The file is cut short\./)).toBeTruthy();
    expect(asked.filter((path) => path.startsWith('POST'))).toEqual(['POST api/games/s3-1/import', 'POST api/games/s2-1/import']);
  });

  it('are explained when too few are left', async () => {
    const failed = { state: 'failed', progress: 0, problem: 'The disk is full.' };
    await open({ 'data/catalog.json': closed, 'api/status': status(), 'POST api/games/s2-1/import': failed, 'POST api/games/s3-1/import': failed });
    expect(await screen.findByText(/only 1 could be read\. The disk is full\./)).toBeTruthy();
    expect(screen.getByRole('button', { name: 'Try again' })).toBeTruthy();
  });

  it('cannot be read on a page without a server', async () => {
    await open({ 'data/catalog.json': TWO });
    expect(await screen.findByText('The lineups of these games were not saved with this page.')).toBeTruthy();
  });
});

it('is one click away from the match, and marked as open', async () => {
  await open();
  await board();
  const bar = screen.getByRole('navigation', { name: 'Pages' });
  expect(within(bar).getByText('Lineups').getAttribute('aria-current')).toBe('page');
  expect(within(bar).getByRole('link', { name: 'Summary' }).getAttribute('href')).toBe('#/match/s2-1');
});

it('says so when the match is unknown or has no data', async () => {
  await open(FILES, '#/match/nope/lineups');
  expect(await screen.findByText('This match is not in the list')).toBeTruthy();
  cleanup();
  await open({ ...FILES, 'data/catalog.json': catalog(played(1, {}, { whyNot: 'This match has no ability data.' })) }, '#/match/s1-1/lineups');
  expect(await screen.findByText('This match has no ability data.')).toBeTruthy();
});

it('scrolls the bar to the open page when it does not fit', async () => {
  const box = (left: number, right: number) => ({ left, right }) as DOMRect;
  const spy = vi.spyOn(Element.prototype, 'getBoundingClientRect').mockImplementation(function (this: Element) {
    return this.matches('nav.top') ? box(16, 374) : this.matches('nav.top [aria-current]') ? box(340, 430) : ({ ...box(0, 0), top: 0, bottom: 0, width: 0, height: 0 } as DOMRect);
  });
  await open();
  expect(screen.getByRole('navigation', { name: 'Pages' }).scrollLeft).toBe(430 - 374 + 12);
  spy.mockRestore();
});

describe('early signs', () => {
  const planRow = (name: string) => within(screen.getByRole('table', { name: 'Plans and their early signs' })).getByRole('row', { name: new RegExp(`^${name}`) });

  it('stand next to their plan, with how often each was true', async () => {
    await open();
    await board();
    const row = planRow('Heavy C');
    expect(row.textContent).toContain('Toxic Screen from Near A ann 2 of 3 times');
    expect(row.textContent).toContain('Usually 12 s into the round. In 1 of the 3 it came after 10 seconds, too late to be a warning.');
    expect(within(row).getAllByRole('link').map((a) => [a.textContent, a.getAttribute('href')])).toEqual([
      ['3 of 4', '#/rounds?r=s1-1%3A1&r=s2-1%3A1&r=s2-1%3A2&t=10&sel=t1'],
      ['1', '#/rounds?r=s2-1%3A1&t=10&sel=t1'],
      ['2 of 3 times', '#/rounds?r=s1-1%3A1&r=s2-1%3A1&t=10&sel=t1'],
    ]);
    expect(planRow('Balanced').textContent).toBe('BalancedHow was this beaten?1 of 40No early sign found');
  });

  it('show their lineup on the map, also when a filter hides it', async () => {
    const scroll = vi.fn();
    Element.prototype.scrollIntoView = scroll;
    await open(FILES, '#/match/s2-1/lineups?team=1&player=dan');
    await board();
    fireEvent.click(screen.getByRole('button', { name: 'Toxic Screen from Near A' }));
    expect(pressed(/^Spot 2/)).toBe('true');
    expect(window.location.hash).not.toContain('player=');
    expect(scroll.mock.contexts[0]).toBe(screen.getByRole('group', { name: 'Map of Haven' }));
    expect(document.activeElement?.getAttribute('aria-label')).toBe('Map of Haven');
  });

  it('follow the side', async () => {
    await open();
    await board();
    fireEvent.click(screen.getByRole('button', { name: 'On attack' }));
    expect(screen.getByText('No gun rounds on attack where all five players were seen.')).toBeTruthy();
  });

  it('say why there are no plans on a map', async () => {
    await open({ ...FILES, 'data/lineups/1_s1-1_s2-1.json': lineups(['s1-1', 's2-1'], { plans: { why: 'Plans are off on Haven.', sites: [], groups: [] } }) });
    await board();
    expect(screen.getByText('Plans are off on Haven.')).toBeTruthy();
  });
});

describe('where it lands', () => {
  const SAVED = { label: 'confirmed' as const, id: 'l1', at: [2000, 3000] as [number, number], note: 'Lands behind the box.', date: '2026-12-30', stance: { pos: [900, 950, 10] as [number, number, number], view: [0, 1, 0] as [number, number, number] }, covers: 3 };
  const FAR = { pos: [2000, 3000, 0] as [number, number, number] };

  /** A server that keeps what is saved for the first spot, like the real one. */
  function server({ confirmed = null as LineupSpot['confirmed'], refuse = '', change = {} as Partial<RepeatedAbility> } = {}) {
    let saved = confirmed;
    const sent: unknown[] = [];
    const refused = () => new Response(JSON.stringify({ problem: refuse }), { status: 400 });
    const files = {
      ...FILES,
      'api/status': status(),
      'data/lineups/1_s1-1_s2-1.json': () => lineups(['s1-1', 's2-1'], {
        abilities: [ability({ spots: [spot('B Site', ['s1-1:1', 's1-1:2', 's2-1:1'], { confirmed: saved }), spot('near A', ['s1-1:2'], FAR)], ...change })],
      }),
      'PUT api/confirmed-landings': (options: RequestInit) => {
        const body = JSON.parse(options.body as string);
        sent.push(body);
        if (refuse) return refused();
        saved = { label: 'confirmed', id: 'l1', at: body.at, note: body.note, date: body.date, stance: { pos: body.pos, view: body.view }, covers: 3 };
        return { id: 'l1' };
      },
      'DELETE api/confirmed-landings/l1': () => {
        if (refuse) return refused();
        saved = null;
        return { id: 'l1' };
      },
    };
    return { files, sent };
  }

  const part = () => within(screen.getByRole('group', { name: 'Where it lands' }));
  const press = (name: string) => act(async () => void fireEvent.click(part().getByRole('button', { name })));
  const place = (element: Element) => element.getAttribute('transform')!.match(/-?[\d.]+/g)!.map(Number) as [number, number];
  const spotOnMap = (map: HTMLElement, n: number) => within(map).getByRole('button', { name: new RegExp(`^Spot ${n}`) });
  const markOn = (map: HTMLElement) => map.querySelector('.confirmed');
  const clickOn = (element: Element, [x, y]: [number, number]) => fireEvent.click(element, { clientX: x, clientY: y });
  const save = () => part().getByRole('button', { name: 'Save' }) as HTMLButtonElement;
  const note = () => part().getByLabelText('Note') as HTMLInputElement;
  const date = () => part().getByLabelText('Date') as HTMLInputElement;

  async function marking(options: Parameters<typeof server>[0] = {}) {
    const { files, sent } = server(options);
    const asked = await open(files);
    const map = await board();
    await press(options.confirmed ? 'Change' : 'Mark where it landed');
    return { map, sent, asked };
  }

  it('is marked by a click on the map, saved for the stance of the spot, and then shown', async () => {
    vi.useFakeTimers({ toFake: ['Date'] });
    vi.setSystemTime(new Date(2027, 0, 2, 0, 30));
    const { map, sent } = await marking();
    vi.useRealTimers();
    expect(screen.getByText('Copy the lineup in a custom game, then click the map where it landed.')).toBeTruthy();
    expect(date().value, 'today on this computer').toBe('2027-01-02');
    expect(save().disabled, 'nothing is marked yet').toBe(true);
    // The second spot stands at a known place, so its mark says which pixel that is.
    const there = place(spotOnMap(map, 2));
    clickOn(spotOnMap(map, 2), there);
    expect(pressed(/^Spot 1/), 'the other spot did not take the click').toBe('true');
    expect(markOn(map)?.textContent).toBe('Your mark');
    expect(place(markOn(map)!)[0]).toBeCloseTo(there[0], 0);
    expect(place(markOn(map)!)[1]).toBeCloseTo(there[1], 0);
    fireEvent.change(note(), { target: { value: 'Lands behind the box.' } });
    await act(async () => void fireEvent.click(save()));

    expect(sent).toEqual([{ map: 'haven', ability: 'toxic-screen', pos: [900, 950, 10], view: [0, 1, 0], at: [expect.any(Number), expect.any(Number)], note: 'Lands behind the box.', date: '2027-01-02' }]);
    const [x, y] = (sent[0] as { at: [number, number] }).at;
    expect(Math.abs(x - 2000)).toBeLessThan(5);
    expect(Math.abs(y - 3000)).toBeLessThan(5);
    expect(part().getByText('Confirmed.').parentElement?.textContent).toBe('Confirmed. Marked by hand on 2 Jan 2027. Lands behind the box.');
    expect(part().queryByLabelText('Note')).toBeNull();
    expect(markOn(map)?.textContent).toBe('Confirmed');
    expect(screen.getByRole('button', { name: /^1 B Site.*landing confirmed/ })).toBeTruthy();
  });

  it('starts a change from what was saved', async () => {
    const { map, sent } = await marking({ confirmed: SAVED });
    expect([note().value, date().value]).toEqual(['Lands behind the box.', '2026-12-30']);
    expect(markOn(map)).toBeTruthy();
    fireEvent.change(note(), { target: { value: '' } });
    await act(async () => void fireEvent.click(save()));
    expect(sent).toMatchObject([{ at: [2000, 3000], note: '', date: '2026-12-30' }]);
    expect(part().getByText('Confirmed.').parentElement?.textContent).toBe('Confirmed. Marked by hand on 30 Dec 2026.');
  });

  it('can have its own landing where one of a lineup close by covers only some throws', async () => {
    const near = { ...SAVED, stance: { pos: [800, 950, 10] as [number, number, number], view: [0, 1, 0] as [number, number, number] }, covers: 2 };
    const { files, sent } = server({ confirmed: near });
    await open(files);
    await board();
    expect(part().getByText('It was saved for a lineup close to this one and covers 2 of the 3 throws here.')).toBeTruthy();
    expect(screen.getByRole('button', { name: /^1 B Site.*landing partly confirmed/ })).toBeTruthy();
    await press('Change');
    await act(async () => void fireEvent.click(save()));
    expect(sent.at(-1), 'a change stays with the other lineup').toMatchObject({ pos: [800, 950, 10], at: [2000, 3000] });
    cleanup();
    await open(server({ confirmed: near }).files);
    await board();
    await press('Mark for this lineup');
    expect([note().value, save().disabled]).toEqual(['', true]);
    expect(markOn(await board())).toBeNull();
  });

  it('saves a landing of its own for the stance of this lineup', async () => {
    const { files, sent } = server({ confirmed: { ...SAVED, stance: { pos: [800, 950, 10], view: [0, 1, 0] }, covers: 2 } });
    await open(files);
    const map = await board();
    await press('Mark for this lineup');
    clickOn(map, [300, 200]);
    await act(async () => void fireEvent.click(save()));
    expect(sent).toMatchObject([{ pos: [900, 950, 10] }]);
    expect(part().queryByText(/covers/)).toBeNull();
  });

  it('takes no changes while it is being saved', async () => {
    const { files } = server();
    let answer = (_: unknown) => {};
    await open({ ...files, 'PUT api/confirmed-landings': () => new Promise((done) => (answer = done)) });
    const map = await board();
    await press('Mark where it landed');
    clickOn(map, [300, 200]);
    const before = place(markOn(map)!);
    await act(async () => void fireEvent.click(save()));
    clickOn(map, [400, 300]);
    expect(place(markOn(map)!)).toEqual(before);
    expect([note().disabled, date().disabled]).toEqual([true, true]);
    await act(async () => answer(new Response('{"problem":"No."}', { status: 500 })));
    expect(note().disabled).toBe(false);
  });

  it('keeps the map on screen after saving when a game could not be read', async () => {
    const { files } = server();
    const asked = await open({
      ...files,
      'data/catalog.json': catalog(played(3, {}, { ready: false }), played(2), played(1)),
      'POST api/games/s3-1/import': { state: 'failed', progress: 0, problem: 'It is damaged.' },
    });
    await board();
    await press('Mark where it landed');
    clickOn(await board(), [300, 200]);
    await act(async () => void fireEvent.click(save()));
    expect(part().getByText('Confirmed.')).toBeTruthy();
    expect(asked.filter((path) => path.includes('import')), 'the import is not tried again').toHaveLength(1);
  });

  it('says when the saved landings cannot be read', async () => {
    await open({ ...FILES, 'data/lineups/1_s1-1_s2-1.json': lineups(['s1-1', 's2-1'], { confirmedProblem: 'The file is damaged.' }) });
    await board();
    expect(screen.getByRole('alert').textContent).toBe('The file is damaged.');
  });

  it('is removed only after asking once more, and the old label comes back', async () => {
    const { files } = server({ confirmed: SAVED });
    const asked = await open(files);
    const map = await board();
    await press('Remove');
    expect(part().getByText('Remove it?')).toBeTruthy();
    await press('Keep it');
    expect(asked.filter((path) => path.startsWith('DELETE'))).toEqual([]);
    await press('Remove');
    await press('Remove');
    expect(part().getByText('Estimated line.').parentElement?.textContent).toBe('Estimated line. It follows the aim.');
    expect(markOn(map)).toBeNull();
    expect(part().getByRole('button', { name: 'Mark where it landed' })).toBeTruthy();
  });

  it('keeps what was entered when the server refuses', async () => {
    const { map } = await marking({ refuse: 'The folder is read-only.' });
    clickOn(map, [300, 200]);
    fireEvent.change(note(), { target: { value: 'Keep me.' } });
    await act(async () => void fireEvent.click(save()));
    expect(part().getByRole('alert').textContent).toBe('The folder is read-only.');
    expect(note().value).toBe('Keep me.');
    expect(markOn(map)).toBeTruthy();
    expect(save().disabled).toBe(false);
  });

  it('says why a removal was refused', async () => {
    const { files } = server({ confirmed: SAVED, refuse: 'The file is damaged.' });
    await open(files);
    await board();
    await press('Remove');
    await press('Remove');
    expect(part().getByRole('alert').textContent).toBe('The file is damaged.');
    expect(part().getByText('Confirmed.')).toBeTruthy();
  });

  it.each([
    ['without a server', FILES],
    ['for an ability that is placed on a map screen', server({ change: { agent: 'astra', ability: 'nova-pulse' } }).files],
  ])('only shows the label %s', async (_, files) => {
    await open(files);
    await board();
    expect(screen.getByRole('group', { name: 'Where it lands' }).textContent).toMatch(/^Where it lands(Estimated line|Not possible to know)\./);
    expect(part().queryByRole('button')).toBeNull();
  });

  it('is marked with the arrow keys, starting where the player stood', async () => {
    const { map, sent } = await marking();
    act(() => map.focus());
    const arrow = (key: string, shiftKey = false) => fireEvent.keyDown(map, { key, shiftKey });
    arrow('ArrowUp');
    arrow('ArrowRight', true);
    arrow('ArrowLeft');
    await act(async () => void fireEvent.click(save()));
    expect(sent).toMatchObject([{ at: [1050, 1450] }]);
  });

  it('moves the mark and not a closer map with the arrow keys', async () => {
    const { map } = await marking();
    fireEvent.click(within(map).getByRole('button', { name: 'Zoom in' }));
    const drawn = () => map.querySelector('.own')?.innerHTML;
    const before = drawn();
    fireEvent.keyDown(map, { key: 'ArrowUp' });
    expect(markOn(map)).toBeTruthy();
    expect(drawn()).toBe(before);
  });

  it('is not marked by a drag or a zoom button', async () => {
    const { map } = await marking();
    fireEvent.pointerDown(map, { button: 0, clientX: 100, clientY: 100, pointerId: 1 });
    fireEvent.pointerUp(map, { clientX: 180, clientY: 100, pointerId: 1 });
    fireEvent.click(map, { clientX: 180, clientY: 100, detail: 1 });
    fireEvent.click(within(map).getByRole('button', { name: 'Zoom in' }), { detail: 1 });
    // On the closer look, the camera itself takes the drag.
    fireEvent.pointerDown(map, { button: 0, clientX: 300, clientY: 300, pointerId: 1 });
    fireEvent.pointerMove(map, { clientX: 340, clientY: 300, pointerId: 1 });
    fireEvent.pointerUp(map, { clientX: 340, clientY: 300, pointerId: 1 });
    fireEvent.click(map, { clientX: 340, clientY: 300, detail: 1 });
    expect(markOn(map)).toBeNull();
    expect(save().disabled).toBe(true);
    fireEvent.pointerDown(map, { button: 0, clientX: 300, clientY: 300, pointerId: 1 });
    fireEvent.pointerUp(map, { clientX: 300, clientY: 300, pointerId: 1 });
    fireEvent.click(map, { clientX: 300, clientY: 300, detail: 1 });
    expect(markOn(map)).toBeTruthy();
  });

  it('drops what was not saved when another spot is chosen', async () => {
    const { map } = await marking();
    clickOn(map, [300, 200]);
    fireEvent.change(note(), { target: { value: 'For the first spot.' } });
    fireEvent.click(screen.getByRole('button', { name: /^2 Near A/ }));
    expect(part().queryByLabelText('Note')).toBeNull();
    expect(markOn(map)).toBeNull();
    fireEvent.click(screen.getByRole('button', { name: /^1 B Site/ }));
    expect(part().queryByLabelText('Note'), 'it does not come back').toBeNull();
    await press('Mark where it landed');
    expect([note().value, save().disabled]).toEqual(['', true]);
  });
});
