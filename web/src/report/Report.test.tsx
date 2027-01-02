// @vitest-environment jsdom
import { act, cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { afterEach, beforeEach, expect, it, vi } from 'vitest';
import { App } from '../App';
import type { Habit, Lineups, PlanRounds, Playbook, PlaybookSide, Series } from '../data/types';
import { catalog, drawing, mapFile, serve, series, status } from '../testing';
import { mapsOf, readAsked, writeAsked } from './asked';

const played = (n: number, game = {}, change: Partial<Series> = {}): Series =>
  series(`s${n}`, { date: `2026-01-0${n}`, games: [{ id: `s${n}-1`, n: 1, map: 'haven', mapFile: 'haven', score: [13, 9], ready: true, whyNot: null, ...game }], ...change });

const side = (change: Partial<PlaybookSide> = {}): PlaybookSide => ({
  rounds: ['s1-1:1', 's1-1:2', 's2-1:1'], won: ['s1-1:1'],
  buys: { gun: { rounds: ['s1-1:1', 's1-1:2', 's2-1:1'], won: ['s1-1:1'] }, low: { rounds: [], won: [] }, pistol: { rounds: [], won: [] } },
  lost: [
    { plant: 'A', rounds: ['s1-1:2'], bothFull: [], all: ['s1-1:2'] }, { plant: 'C', rounds: [], bothFull: [], all: ['s1-1:1'] },
    { plant: 'none', rounds: ['s2-1:1'], bothFull: ['s2-1:1'], all: ['s2-1:1'] },
  ],
  utility: [{ player: 'ann', ability: 'poison-cloud', place: 'C Lobby', part: 'early', rounds: ['s1-1:1', 's2-1:1'], of: 3, t: 4 }],
  operator: { holders: [], spots: [], won: [], lost: [] }, ...change,
});
const nothing: PlanRounds = { rounds: [], won: [], plants: [], noPlant: [], siteUnknown: [], elsewhere: [] };
const GROUP_C = {
  name: 'Group up toward C', rounds: ['s1-1:1', 's1-1:2', 's2-1:1'], won: ['s1-1:1'],
  plants: [{ site: 'A', rounds: ['s1-1:2'], t: 55.5 }, { site: 'C', rounds: ['s1-1:1'], t: 19.2 }], noPlant: ['s2-1:1'], siteUnknown: [] as string[], elsewhere: ['s1-1:2'],
  lost: [{ reason: 'opponentEliminated' as const, rounds: ['s1-1:2', 's2-1:1'] }],
  spots: [{ player: 'ann', pos: [1000, 1000] as [number, number], rounds: ['s1-1:1', 's1-1:2'] }, { player: 'dan', pos: [3000, 3000] as [number, number], rounds: ['s1-1:1', 's1-1:2'] }, { player: 'dan', pos: [500, 3000] as [number, number], rounds: ['s2-1:1'] }],
  faced: { rounds: ['s1-1:13', 's2-1:13'], won: ['s2-1:13'], plants: [{ site: 'C', rounds: ['s1-1:13', 's2-1:13'], t: 26 }], noPlant: [], siteUnknown: [], elsewhere: [] },
};
const LEAN = { ...GROUP_C, name: 'Lean A', rounds: ['s2-1:2'], won: [], lost: [], plants: [], noPlant: ['s2-1:2'], elsewhere: null, spots: [{ player: 'ann', pos: [2000, 1000] as [number, number], rounds: ['s2-1:2'] }], faced: { ...nothing, elsewhere: null } };
const roster = (...names: string[]) => names.map((name) => ({ id: name, name, agent: 'viper' }));
const playbook = (games: string[], change: Partial<Playbook> = {}): Playbook => ({
  format: 2, team: '1', hasPlaces: true, games: games.map((id, i) => ({ id, players: i ? roster('ann', 'dan') : roster('ann', 'bob') })),
  sides: { attack: side(), defense: side({ rounds: ['s1-1:13', 's2-1:13'], won: [] }) },
  changes: { attack: [], defense: [] },
  plans: { why: null, groups: [{ side: 'attack', rounds: 4, facedRounds: 9, plans: [GROUP_C, LEAN] }, { side: 'defense', rounds: 0, facedRounds: 0, plans: [] }] }, ...change,
});
const SPOT = { pos: [1, 1, 0] as [number, number, number], view: [1, 0, 0] as [number, number, number], place: 'C Lobby', t: 0.2, rounds: 3, games: 2, rough: false, throws: [{ round: 's1-1:1', t: 0, cast: 'c1' }, { round: 's1-1:2', t: 1, cast: 'c1' }, { round: 's2-1:1', t: 0, cast: 'c1' }], stance: { pos: [1, 1, 0] as [number, number, number], view: [1, 0, 0] as [number, number, number] }, confirmed: null };
const lineups = (games: string[], change: Partial<Lineups> = {}): Lineups => ({
  format: 2, team: '1', games, hasPlaces: true, players: { ann: 'ann' }, rounds: { attack: [], defense: [] },
  abilities: [{ side: 'attack', player: 'ann', agent: 'viper', ability: 'poison-cloud', used: [], repeated: [], label: 'prepare', spots: [SPOT] }],
  plans: {
    why: null, sites: ['A', 'B', 'C'],
    groups: [{
      mapFile: 'haven', team: '1', side: 'attack', buy: 'gun', rounds: 4,
      plans: [{ name: 'Group up toward C', rounds: [], won: [], signs: [{ player: 'ann', agent: 'viper', ability: 'poison-cloud', spot: 1, rounds: ['s1-1:1', 's1-1:2', 's2-1:1', 's2-1:2'], followed: ['s1-1:1', 's1-1:2', 's2-1:1'], late: ['s1-1:2'] }] }],
    }],
  }, ...change,
});
const THREE = catalog(played(3), played(2), played(1));
const ALL = ['s1-1', 's2-1', 's3-1'];
const FLOOR = mapFile({ map: 'haven', outline: drawing().outline });
const files = (change: Record<string, unknown> = {}) => ({
  'data/catalog.json': THREE, 'data/drawings/haven.json': drawing(), 'data/maps/haven.json': FLOOR,
  'data/lineups/1_s1-1_s2-1_s3-1.json': lineups(ALL), 'data/playbooks/1_s1-1_s2-1_s3-1.json': playbook(ALL), ...change,
});

beforeEach(() => vi.stubGlobal('scrollTo', vi.fn()));
afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  window.location.hash = '';
});

async function open(hash = '#/scouting?team=1&map=haven', some: Record<string, unknown> = files()) {
  window.location.hash = hash;
  const { answer, asked } = serve(some);
  vi.stubGlobal('fetch', vi.fn(answer));
  await act(async () => void render(<App />));
  return asked;
}
const map = () => screen.findByRole('group', { name: 'Map of Haven' });
const cells = (table: string, row: string | RegExp) => within(within(screen.getByRole('table', { name: table })).getByRole('row', { name: row })).getAllByRole('cell').map((c) => c.textContent);
const href = (name: string, within_: HTMLElement = document.body) => within(within_).getAllByRole('link', { name }).map((a) => a.getAttribute('href'));

it('keeps the whole report in the address', () => {
  const asked = { team: '1', map: 'abyss-old', side: 'defense' as const, plan: '2-1, 2 between', games: ['a-1', 'b-2'] };
  expect(readAsked(writeAsked(asked))).toEqual(asked);
  expect(readAsked('side=left')).toMatchObject({ team: undefined, side: undefined, games: undefined });
});

it('offers the maps a team played, and never mixes two versions of one', () => {
  const some = catalog(played(1), played(2), played(3, { map: 'abyss', mapFile: 'abyss' }), played(4, { map: 'abyss', mapFile: 'abyss-old' }), played(5, { map: 'bind', mapFile: 'bind', whyNot: 'No.' }));
  expect(mapsOf(some, '1', false).map((m) => [m.mapFile, m.games])).toEqual([['haven', 2], ['abyss', 1], ['abyss-old', 1]]);
});

it('starts with a team, and opens the map they played most', async () => {
  await open('#/scouting');
  expect(screen.getByRole('heading', { level: 1 }).textContent).toBe('Scout an opponent');
  expect(within(screen.getByRole('navigation', { name: 'Pages' })).getByText('Scouting').getAttribute('aria-current')).toBe('page');
  fireEvent.change(screen.getByLabelText('Team'), { target: { value: '1' } });
  await map();
  expect(screen.getByRole('heading', { level: 1 }).textContent).toBe('Red on Haven');
});

it('shows what it stands on: rounds, games, dates and players', async () => {
  await open();
  await map();
  expect(screen.getByText(/^5 rounds from 3 games$/).parentElement!.textContent).toBe('5 rounds from 3 games: 2 on defense and 3 on attack, played from 1 Jan 2026 to 3 Jan 2026.');
  expect(screen.getByText("They didn't play with the same five every time: ann 3 of 3, dan 2 of 3, bob 1 of 3.")).toBeTruthy();
  expect(screen.getByRole('checkbox', { name: '1 Jan 2026, Blue 13:9 ann, bob' })).toBeTruthy();
});

it('shows one plan next to the same plan of the teams they faced', async () => {
  await open();
  await map();
  const name = 'Group up toward C';
  expect(cells(name, /^Did this/)).toEqual(['3 of 4 rounds', '2 of 9 rounds']);
  expect(cells(name, /^Won/)).toEqual(['1 of 3', '1 of 2']);
  expect(cells(name, /^Planted on A/)).toEqual(['1 of 356 s into the round', '0 of 2']);
  expect(cells(name, /^Planted on C/)).toEqual(['1 of 319 s into the round', '2 of 2half of them within 26 s']);
  expect(cells(name, /^No plant/)).toEqual(['1 of 3', '0 of 2']);
  expect(cells(name, /^Planted on another site than C/)).toEqual(['1 of 2 plants', '0 of 2 plants']);
  expect(screen.getByText(/^How they lost/).textContent).toBe('How they lost: everyone eliminated in 2 rounds.');
  expect(href('3 of 4 rounds')[0]).toBe('#/rounds?r=s1-1%3A1&r=s1-1%3A2&r=s2-1%3A1&t=10&sel=t1');
  expect(screen.getByText(/ann used Poison Cloud/).textContent).toBe('ann used Poison Cloud (C Lobby) in 4 gun rounds, and they played this plan in 3 of them. Usually as the barriers drop. In 1 of the 4 it came after 10 seconds, too late to be a warning.');
  expect(document.body.textContent).not.toMatch(/\bwill (?!do)|likely|expect|fake/i);
});

it('keeps plants without a known site apart from rounds without a plant', async () => {
  const unknown = { ...GROUP_C, plants: [{ site: 'A', rounds: ['s1-1:2'], t: 55.5 }], siteUnknown: ['s1-1:1'] };
  await open(undefined, files({ 'data/playbooks/1_s1-1_s2-1_s3-1.json': playbook(ALL, { plans: { why: null, groups: [{ side: 'attack', rounds: 4, facedRounds: 9, plans: [unknown] }] } }) }));
  await map();
  const name = 'Group up toward C';
  expect(cells(name, /^Planted, site not recorded/)).toEqual(['1 of 3', '0 of 2']);
  expect(cells(name, /^No plant/)).toEqual(['1 of 3', '0 of 2']);
  expect(cells(name, /^Planted on another site than C/)).toEqual(['1 of 1 plant', '0 of 2 plants']);
});

it('marks a plan they did only once, and has nothing to compare where the others never did it', async () => {
  await open();
  await map();
  fireEvent.click(screen.getByRole('button', { name: /^Lean A/ }));
  expect(window.location.hash).toContain('plan=Lean+A');
  expect(screen.getByText('They did this only once or twice.')).toBeTruthy();
  expect(cells('Lean A', /^Won/)).toEqual(['0 of 1', 'None to count']);
  expect(screen.queryByRole('rowheader', { name: /another site/ })).toBeNull();
  expect(cells('All plans on attack', /^Lean A/)).toEqual(['1 of 4 roundsonly once or twice', '0', '0 of 9 rounds', '0']);
});

it('shows where they stood, and says on each mark who and how often', async () => {
  await open();
  const stage = await map();
  expect(within(stage).getAllByRole('link').map((a) => a.getAttribute('aria-label'))).toEqual(['dan, 2 of 3 rounds', 'ann, 2 of 3 rounds']);
  const ann = within(stage).getByRole('link', { name: /^ann/ });
  expect(ann.textContent).toBe('A2');
  expect(ann.getAttribute('href')).toBe('#/rounds?r=s1-1%3A1&r=s1-1%3A2&t=10&sel=pann');
  fireEvent.focus(ann);
  expect(stage.querySelector('.mark-tip')!.textContent).toBe('ann, 2 of 3 rounds');
  fireEvent.click(screen.getByRole('checkbox', { name: 'Show 1 place where they stood only once' }));
  expect(within(stage).getAllByRole('link')).toHaveLength(3);
});

it('turns players without room into a group that names each of them', async () => {
  // Floor for one mark only.
  const tiny = mapFile({ map: 'haven', outline: [[[1000, 1000], [1040, 1000], [1040, 1040], [1000, 1040]], [[0, 0], [0, 4000], [1, 4000]]] });
  const crowd = { ...GROUP_C, spots: ['ann', 'dan'].map((player) => ({ player, pos: [1020, 1020] as [number, number], rounds: ['s1-1:1', 's1-1:2'] })) };
  const book = playbook(ALL, { plans: { why: null, groups: [{ side: 'attack', rounds: 4, facedRounds: 9, plans: [crowd] }] } });
  await open(undefined, files({ 'data/maps/haven.json': tiny, 'data/playbooks/1_s1-1_s2-1_s3-1.json': book }));
  const [group, ...others] = within(await map()).getAllByRole('link');
  expect(others).toEqual([]);
  expect(group!.textContent).toBe('2');
  expect(group!.getAttribute('aria-label')).toBe('2 players close together: ann, 2 of 3 rounds; dan, 2 of 3 rounds');
});

it('counts everything again without a game, and still knows who played in it', async () => {
  const two = ['s2-1', 's3-1'];
  const book = playbook(two, { sides: { attack: side({ rounds: ['s2-1:1'] }), defense: side({ rounds: [] }) } });
  const asked = await open(undefined, files({ 'data/lineups/1_s2-1_s3-1.json': lineups(two), 'data/playbooks/1_s2-1_s3-1.json': book }));
  await map();
  fireEvent.click(screen.getByRole('checkbox', { name: /^1 Jan 2026/ }));
  expect(await screen.findByText('1 round from 2 games')).toBeTruthy();
  expect(asked).toContain('data/playbooks/1_s2-1_s3-1.json');
  expect(window.location.hash).toContain('g=s3-1&g=s2-1');
  expect(screen.getByRole('checkbox', { name: '1 Jan 2026, Blue 13:9 ann, bob' })).toBeTruthy();
  fireEvent.click(screen.getByRole('checkbox', { name: /^2 Jan 2026/ }));
  expect(screen.getByText('A report needs at least 2 games')).toBeTruthy();
  fireEvent.click(screen.getByRole('button', { name: 'Use 3 games' }));
  expect(await screen.findByText('5 rounds from 3 games')).toBeTruthy();
});

it('has rounds, lineups, utility and the Operator of one side', async () => {
  const operator = { holders: [{ player: 'ann', rounds: ['s1-1:1', 's2-1:1'], won: ['s1-1:1'] }], spots: [{ player: 'ann', place: 'A Main', rounds: ['s1-1:1', 's2-1:1'] }], won: [{ round: 's1-1:1', t: 5, player: 'ann' }], lost: [] };
  await open(undefined, files({ 'data/playbooks/1_s1-1_s2-1_s3-1.json': playbook(ALL, { sides: { attack: side({ operator }), defense: side() } }) }));
  await map();
  expect(cells('Rounds on attack', /^All/)).toEqual(['3', '1']);
  expect(screen.queryByRole('rowheader', { name: 'Pistol' })).toBeNull();
  expect(cells('Lineups on attack', /^Poison Cloud/)).toEqual(['ann', '3 of 3 rounds']);
  expect(href('Poison Cloud')).toEqual(['#/match/s3-1/lineups?team=1&side=attack&open=ann+viper+poison-cloud&spot=1']);
  expect(cells('Most used utility on attack', /^Poison Cloud from C Lobby, in the first 20 seconds/)).toEqual(['ann', '2 of 3 rounds']);
  expect(cells('Operator on attack', /^ann/)).toEqual(['2 of 3 rounds', '1', 'A Main 2']);
  expect(screen.getByText(/^Opening duels/).textContent).toContain('won 1, lost 0.');
  fireEvent.click(screen.getByRole('button', { name: 'On defense' }));
  expect(screen.getByText('Nobody started a round on defense with an Operator.')).toBeTruthy();
  expect(screen.getByText('No gun rounds on defense where all five players were seen.')).toBeTruthy();
});

it('sorts lost rounds by where the spike was planted, and opens them', async () => {
  await open();
  await map();
  const name = 'Lost rounds on attack';
  expect(cells(name, /^Planted on A/)).toEqual(['1 round', '0 of 1', '1']);
  expect(cells(name, /^Planted on C/)).toEqual(['0 rounds', 'None to count', '1']);
  expect(cells(name, /^No plant/)).toEqual(['1 round', '1 of 1', '1']);
  expect(cells(name, /^All/)).toEqual(['2 rounds', '1 of 2', '3']);
  expect(href('2 rounds', screen.getByRole('table', { name }))).toEqual(['#/rounds?r=s1-1%3A2&r=s2-1%3A1&sel=t1']);
  const unknown = side({ lost: [{ plant: 'unknown', rounds: ['s1-1:2', 's2-1:1'], bothFull: [], all: ['s1-1:1', 's1-1:2', 's2-1:1'] }] });
  cleanup();
  await open(undefined, files({ 'data/playbooks/1_s1-1_s2-1_s3-1.json': playbook(ALL, { sides: { attack: side({ won: ['s1-1:1', 's1-1:2', 's2-1:1'] }), defense: unknown } }) }));
  await map();
  expect(screen.getByText('They lost none.')).toBeTruthy();
  fireEvent.click(screen.getByRole('button', { name: 'On defense' }));
  expect(cells('Lost rounds on defense', /^Planted, site not recorded/)).toEqual(['2 rounds', '0 of 2', '3']);
});

const habit = (change: Partial<Habit> = {}): Habit => ({
  player: 'ann', agent: 'viper', ability: 'poison-cloud', spot: 1, place: 'C Link', t: 3, games: [['s1-1:1', 's1-1:2'], ['s2-1:1'], []], played: [true, true, true], mark: 'gone', close: [], ...change,
});
const withHabits = (...attack: Habit[]) => files({ 'data/playbooks/1_s1-1_s2-1_s3-1.json': playbook(ALL, { changes: { attack, defense: [] } }) });

it('shows habits game by game, and which are gone or new', async () => {
  await open(undefined, withHabits(
    habit(),
    habit({ ability: 'snake-bite', player: 'bob', games: [['s1-1:1'], ['s2-1:1'], []], played: [true, true, false] }),
    habit({ ability: null, agent: null, spot: null, place: null, player: 'dan', t: 0, games: [[], [], ['s3-1:1', 's3-1:2', 's3-1:3']], played: [false, false, true], mark: 'new' }),
    habit({ ability: 'toxic-screen', mark: 'close', close: ['s3-1:4'] }),
    habit({ ability: 'toxic-screen', spot: 2, mark: null, games: [['s1-1:1'], [], ['s3-1:1']] }),
  ));
  await map();
  const name = 'What changed on attack';
  expect(cells(name, /^Poison Cloud/)).toEqual(['Gone', '2', '1', '0']);
  expect(cells(name, /^Snake Bite/)).toEqual(["Gonedidn't play", '1', '1', '–']);
  expect(cells(name, /^Starts with the Operator/)).toEqual(['Newtheir first of these games', '–', '–', '3']);
  expect(screen.getByText(/^Habits are lineups/).textContent).toMatch(/Almost the same: .* A dash means/);
  expect(cells(name, /^Toxic Screen/)).toEqual(['Almost the samein 1 round', '2', '1', '0']);
  const table = screen.getByRole('table', { name });
  expect(href('1 round', table)).toEqual(['#/match/s3-1/round/4?sel=t1']);
  expect(within(table).getAllByRole('columnheader').map((c) => c.textContent)).toEqual(['Habit', 'Latest game', '1 Jan 2026Blue2 rounds', '2 Jan 2026Blue1 round', '3 Jan 2026Blue0 rounds']);
  expect(href('Poison Cloud', table)).toEqual(['#/match/s3-1/lineups?team=1&side=attack&open=ann+viper+poison-cloud&spot=1']);
  expect(href('2', table)[0]).toBe('#/rounds?r=s1-1%3A1&r=s1-1%3A2&t=3&sel=pann');
  expect(screen.getByText(/^This compares/).textContent).toBe("This compares the latest of these games, on 3 Jan 2026 against Blue, with the 2 before it. One game can't show if something is a new plan or a one-off.");
  fireEvent.click(screen.getByText('1 other habit game by game'));
  expect(cells('Other habits on attack', /^Toxic Screen/)).toEqual(['1', '0', '1']);
});

it('says on which agent the player was instead', async () => {
  const files_ = withHabits(habit({ played: [true, true, false] }), habit({ player: 'dan', agent: 'sova', ability: 'recon-bolt', spot: null, mark: 'new', games: [[], [], ['s3-1:1', 's3-1:2', 's3-1:3']], played: [false, false, true] }));
  const book = files_['data/playbooks/1_s1-1_s2-1_s3-1.json'] as Playbook;
  book.games[2]!.players = [{ id: 'ann', name: 'ann', agent: 'omen' }, { id: 'dan', name: 'dan', agent: 'sova' }];
  await open(undefined, files_);
  await map();
  expect(cells('What changed on attack', /^Poison Cloud/)[0]).toBe('Goneplayed Omen');
  expect(cells('What changed on attack', /^Recon Bolt/)[0]).toBe('Newtheir first of these games as Sova');
});

it('says when nothing changed, and that two games are too few', async () => {
  await open(undefined, withHabits(habit({ mark: null, games: [['s1-1:1'], ['s2-1:1'], ['s3-1:1']] })));
  await map();
  expect(screen.getByText('No habit is gone or new.')).toBeTruthy();
  expect(screen.getByText('1 habit game by game')).toBeTruthy();
  cleanup();
  await open(undefined, files({ 'data/playbooks/1_s1-1_s2-1_s3-1.json': playbook(ALL, { changes: null }) }));
  await map();
  expect(screen.getByText('This needs at least 3 games.')).toBeTruthy();
});

it('says why plans are missing and keeps the rest', async () => {
  await open(undefined, files({ 'data/playbooks/1_s1-1_s2-1_s3-1.json': playbook(ALL, { plans: { why: 'Plans are off on Haven.', groups: [] } }) }));
  expect(await screen.findByText(/^Plans are off on Haven\. The report has everything else/)).toBeTruthy();
  expect(screen.queryByRole('group', { name: 'Map of Haven' })).toBeNull();
  for (const name of ['Rounds on attack', 'Lost rounds on attack', 'What changed on attack', 'Lineups on attack', 'Most used utility on attack', 'Operator on attack']) expect(screen.getByRole('heading', { name })).toBeTruthy();
  fireEvent.click(screen.getByRole('button', { name: 'On defense' }));
  expect(screen.getByRole('heading', { name: 'Rounds on defense' })).toBeTruthy();
});

it('offers a way on without games, with one game, or for an unknown team', async () => {
  await open('#/scouting?team=1&map=bind');
  expect(screen.getByText('No games of Red on Bind')).toBeTruthy();
  fireEvent.click(screen.getByRole('button', { name: 'Open Haven' }));
  await map();
  cleanup();
  await open(undefined, files({ 'data/catalog.json': catalog(played(1)) }));
  expect(screen.getByText('Red has only one game on Haven here.')).toBeTruthy();
  expect(href('Open that match')).toEqual(['#/match/s1-1']);
  cleanup();
  await open('#/scouting?team=77');
  expect(screen.getByText(/The team in this link is not in the match list/)).toBeTruthy();
});

it('imports new games first, and explains a report that cannot be loaded', async () => {
  const fresh = catalog(played(3), played(2), played(1, { ready: false }));
  let imported = false;
  const gone = () => new Response('', { status: 404 });
  await open(undefined, {
    'data/catalog.json': fresh, 'api/status': status(), 'data/drawings/haven.json': drawing(),
    'POST api/games/s1-1/import': () => ((imported = true), { state: 'done', progress: 1, problem: null }),
    'data/lineups/1_s1-1_s2-1_s3-1.json': () => (imported ? lineups(ALL) : gone()),
    'data/playbooks/1_s1-1_s2-1_s3-1.json': () => gone(),
  });
  await waitFor(() => expect(screen.getByText('The report could not be opened')).toBeTruthy());
  expect(imported).toBe(true);
  expect(screen.getByRole('button', { name: 'Try again' })).toBeTruthy();
});

it('keeps the menus when the map changes, so the keyboard stays there', async () => {
  const two = catalog(played(3), played(2), played(1), played(4, { map: 'bind', mapFile: 'bind' }));
  await open(undefined, files({ 'data/catalog.json': two }));
  await map();
  const menu = screen.getByLabelText('Map');
  fireEvent.change(menu, { target: { value: 'bind' } });
  expect(screen.getByText('Red has only one game on Bind here.')).toBeTruthy();
  expect(screen.getByLabelText('Map')).toBe(menu);
});

it('opens from the lineups with the same games', async () => {
  await open('#/match/s3-1/lineups?team=1&side=attack');
  await map();
  expect(href('Scouting report of these games')).toEqual(['#/scouting?team=1&map=haven&side=attack&g=s3-1&g=s2-1&g=s1-1']);
});

it('asks for similar rounds of the chosen plan, over the games of the report', async () => {
  const asked = await open();
  await map();
  expect(asked.filter((path) => path.includes('similar'))).toEqual([]);
  await act(async () => void fireEvent.click(screen.getByRole('button', { name: 'Find similar rounds of other teams: Group up toward C' })));
  expect(asked.at(-1)).toBe('data/similar-plans/1_s1-1_s2-1_s3-1.json');
});

it('opens how a plan was beaten from a link, and not again after another choice', async () => {
  HTMLDialogElement.prototype.showModal ??= function (this: HTMLDialogElement) { this.open = true; };
  HTMLDialogElement.prototype.close ??= function (this: HTMLDialogElement) { this.open = false; this.dispatchEvent(new Event('close')); };
  await open('#/scouting?team=1&map=haven&side=attack&plan=Lean+A&tip=true');
  expect(await screen.findByRole('dialog', { name: 'How "Lean A" was beaten' })).toBeTruthy();
  await act(async () => void fireEvent.click(screen.getByRole('button', { name: 'Close' })));
  expect(screen.queryByRole('dialog')).toBeNull();
  expect(window.location.hash).toBe('#/scouting?team=1&map=haven&side=attack&plan=Lean+A');
  await act(async () => void fireEvent.click(screen.getByRole('button', { name: /^Group up toward C/ })));
  expect(screen.queryByRole('dialog')).toBeNull();
  await act(async () => void fireEvent.click(screen.getByRole('button', { name: /^Lean A/ })));
  expect(screen.queryByRole('dialog')).toBeNull();
});
