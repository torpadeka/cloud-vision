// @vitest-environment jsdom
import { act, cleanup, fireEvent, render, screen, within } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { App } from '../App';
import type { Landing, Round, Utility, UtilityRow } from '../data/types';
import { cast, catalog, drawing, match, players, round, series, serve } from '../testing';
import { readAsked, writeAsked } from './asked';
import type { Picture } from './throws';

// 3D needs a graphics card. This stands in for it, and shows what the page hands over.
vi.mock('./Map3D', () => ({
  Map3D: ({ picture, onPick }: { picture: Picture; onPick: (id: string) => void }) => (
    <div role="group" aria-label={`3D ${picture.kind}`}>
      {(picture.kind === 'squares' ? picture.squares.map((s) => s.id) : picture.kind === 'throws' ? picture.throws.map((t) => t.id) : picture.landed.map((l) => l.one.id)).map((id) => (
        <button key={id} type="button" onClick={() => onPick(id)}>
          block {id}
        </button>
      ))}
    </div>
  ),
}));

type Used = [id: string, t: number, player: string, ability: string, part: UtilityRow['part'], place: string | null, at?: [number, number] | null];

const B_MAIN: [number, number] = [1000, 1000];
const A_SITE: [number, number] = [3000, 3000];
/** Red (ann, dan) attacks in round 1 and defends in round 2. */
const ONE: Used[] = [
  ['a', 5, 'ann', 'recon-bolt', 'early', 'B Main', B_MAIN],
  ['b', 8, 'ann', 'shock-bolt', 'early', 'B Main', [1100, 1100]],
  ['c', 25, 'bob', 'cloudburst', 'later', 'A Site', A_SITE],
];
const TWO: Used[] = [
  ['d', 4, 'ann', 'recon-bolt', 'early', 'B Main', B_MAIN],
  ['e', 6, 'cat', 'paranoia', 'early', 'A Site', A_SITE],
  ['f', 7, 'dan', 'barrier-orb', 'early', 'B Main', [1150, 1150]],
];

const roundOf = (n: number, used: Used[]): Round =>
  round(n, {
    teams: {
      '1': { side: n === 1 ? 'attack' : 'defense', buy: 'gun', loadout: 0, money: 0 },
      '2': { side: n === 1 ? 'defense' : 'attack', buy: 'gun', loadout: 0, money: 0 },
    },
    casts: used.map(([id, t, player, ability, , , at]) => cast(id, t, player, ability, { pos: at === null ? null : [...(at ?? B_MAIN), 0] })),
  });

function utilityOf(all: Used[][], rounds: Round[]): Utility {
  const rows = all.flatMap((used, i) =>
    used.map(([, t, player, ability, part, place]): UtilityRow => {
      const team = players.find((p) => p.id === player)!.team;
      return { team, side: rounds[i]!.teams[team]!.side, player, ability, place, part, rounds: 1, of: 1, throws: [{ n: i + 1, t }] };
    }),
  );
  return { format: 1, id: 's1-1', hasPlaces: true, rows, damage: [] };
}

function filesOf(all: Used[][] = [ONE, TWO], landings?: Record<string, Record<string, Landing>>) {
  const rounds = all.map((used, i) => roundOf(i + 1, used));
  return {
    'data/catalog.json': catalog(series('s1')),
    'data/games/s1-1.json': match({ players, rounds }),
    'data/drawings/haven.json': drawing(),
    'data/utility/s1-1.json': utilityOf(all, rounds),
    ...(landings && { 'data/landings/s1-1.json': { format: 1, id: 's1-1', rounds: landings } }),
  } as Record<string, unknown>;
}

beforeEach(() => vi.stubGlobal('scrollTo', vi.fn()));
afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  window.location.hash = '';
});

async function open(files = filesOf(), query = '') {
  window.location.hash = `#/match/s1-1/utility${query && `?${query}`}`;
  vi.stubGlobal('fetch', vi.fn(serve(files).answer));
  await act(async () => void render(<App />));
}
const ready = () => screen.findByRole('heading', { level: 1, name: 'Utility on Haven' });
const maps = () => screen.findAllByRole('group', { name: 'Map of Haven' });
const select = (label: string, value: string) => act(async () => void fireEvent.change(screen.getByLabelText(label, { exact: true }), { target: { value } }));
const press = (name: string | RegExp) => act(async () => void fireEvent.click(screen.getByRole('button', { name })));
/** A whole line of the panel beside the map. */
const says = (text: string) => within(screen.getByRole('complementary', { name: 'Filters and throws' })).getByText((_, element) => element?.tagName === 'P' && element.textContent === text);
const options = (label: string) => [...screen.getByLabelText<HTMLSelectElement>(label, { exact: true }).options].map((o) => o.textContent);
const hrefs = (list: Element) => within(list as HTMLElement).getAllByRole('link').map((a) => [a.getAttribute('aria-label'), a.getAttribute('href')]);

it('is in the bar, and stays open on another map', async () => {
  const two = series('s1', {
    games: [
      { id: 's1-1', n: 1, map: 'haven', mapFile: 'haven', score: [13, 9], ready: true, whyNot: null },
      { id: 's1-2', n: 2, map: 'bind', mapFile: 'bind', score: [9, 13], ready: true, whyNot: null },
    ],
  });
  await open({ ...filesOf(), 'data/catalog.json': catalog(two) }, 'side=attack&ability=recon-bolt&spot=2%2C2');
  await ready();
  const bar = screen.getByRole('navigation', { name: 'Pages' });
  expect(within(bar).getByText('Utility').getAttribute('aria-current')).toBe('page');
  expect(within(bar).getByRole('link', { name: 'Lineups' })).toBeTruthy();
  expect(screen.getByRole('link', { name: 'Bind 9:13' }).getAttribute('href')).toBe('#/match/s1-2/utility?side=attack');
});

it('counts the throws and rounds that fit the filters', async () => {
  await open();
  await ready();
  expect(says('6 throws in 2 rounds.')).toBeTruthy();
  await select('Side', 'defense');
  // Red defends in round 2, Blue in round 1.
  expect(says('3 throws in 2 rounds.')).toBeTruthy();
  await select('Team', '1');
  expect(says('2 throws in 1 round.')).toBeTruthy();
  await select('Type', 'recon');
  await select('Part of the round', 'early');
  expect(says('1 throw in 1 round.')).toBeTruthy();
  expect(readAsked(window.location.hash.split('?')[1]!)).toMatchObject({ side: 'defense', team: '1', type: 'recon', part: 'early' });
});

it('only offers players of the team and abilities they used, and drops a choice that is gone', async () => {
  await open();
  await ready();
  await select('Player', 'ann');
  expect(options('Ability')).toEqual(['All abilities', 'Recon Bolt', 'Shock Bolt']);
  await select('Ability', 'shock-bolt');
  await select('Type', 'recon');
  expect(screen.getByLabelText<HTMLSelectElement>('Ability', { exact: true }).value).toBe('');
  await select('Team', '2');
  expect(options('Player')).toEqual(['Everyone', 'bob', 'cat']);
  expect(readAsked(window.location.hash.split('?')[1]!)).toMatchObject({ team: '2', type: 'recon', player: undefined, ability: undefined });
});

it('says when nothing fits, and clears the filters', async () => {
  await open(filesOf(), 'part=planted');
  await ready();
  expect(screen.getByText(/No throw fits these filters/)).toBeTruthy();
  await press('Clear the filters');
  expect(says('6 throws in 2 rounds.')).toBeTruthy();
});

it('says that the data does not record who was flashed', async () => {
  await open();
  await ready();
  const flashed = () => screen.queryByText('The data does not record who was flashed.');
  expect(flashed()).toBeNull();
  await select('Type', 'flash');
  expect(flashed()).toBeTruthy();
  await select('Type', '');
  await select('Ability', 'paranoia');
  expect(flashed()).toBeTruthy();
});

describe('a square', () => {
  it('lists its throws with the replay and 3D, and leads back', async () => {
    await open();
    const [map] = await maps();
    // a, b, d and f were thrown within 4 m. The number is there from 3 throws on.
    const square = within(map!).getByRole('button', { name: 'B Main, 4 throws' });
    expect(square.querySelector('text')?.textContent).toBe('4');
    expect(within(map!).getByRole('button', { name: 'A Site, 2 throws' }).querySelector('text')).toBeNull();
    await act(async () => void fireEvent.keyDown(square, { key: 'Enter' }));
    expect(screen.getByText('4 throws from this spot, about 4 m wide.')).toBeTruthy();
    const list = screen.getByRole('link', { name: 'Round 2, Barrier Orb, dan, 1:33' }).closest('ul')!;
    expect(hrefs(list).slice(0, 2)).toEqual([
      ['Round 1, Recon Bolt, ann, 1:35', '#/match/s1-1/round/1?t=5&sel=pann'],
      ['3D, Round 1, Recon Bolt, ann, 1:35', '#/match/s1-1/round/1?t=5&sel=pann&cast=a'],
    ]);
    expect(within(list).getAllByRole('link')).toHaveLength(8);
    expect(window.location.hash).toContain('spot=');
    await press('Back to the busiest spots');
    expect(screen.getByRole('heading', { name: 'Busiest spots' })).toBeTruthy();
    expect(window.location.hash).not.toContain('spot=');
  });

  it('is also in the busiest spots, with who throws from there most', async () => {
    await open();
    await maps();
    await press('B Main ann and dan 4');
    expect(screen.getByText('4 throws from this spot, about 4 m wide.')).toBeTruthy();
    expect(document.activeElement?.textContent).toBe('Back to the busiest spots');
    await select('Side', 'attack');
    expect(screen.getByRole('heading', { name: 'Busiest spots' })).toBeTruthy();
    expect(window.location.hash).not.toContain('spot=');
  });
});

it('reads the choices from the address', async () => {
  await open(filesOf(), writeAsked({ team: '1', side: 'attack', player: 'ann', who: 'cat', show: 'landings' }));
  await ready();
  expect(screen.getByLabelText<HTMLSelectElement>('Team').value).toBe('1');
  expect(screen.getByLabelText<HTMLSelectElement>('Side').value).toBe('attack');
  expect(screen.getByLabelText<HTMLSelectElement>('Player').value).toBe('ann');
  expect(screen.getByRole('button', { name: 'Landings' }).getAttribute('aria-pressed')).toBe('true');
  expect(screen.getByRole('button', { name: /cat$/ }).getAttribute('aria-pressed')).toBe('true');
  expect(readAsked(writeAsked({ view: '3d', seen: '3d', used: 'paranoia', spot: '2,2' }))).toMatchObject({ view: '3d', seen: '3d', used: 'paranoia', spot: '2,2' });
});

describe('landings', () => {
  const forty: Used[] = Array.from({ length: 40 }, (_, i) => [`s${i}`, i, 'ann', 'shock-bolt', 'early', 'B Main', B_MAIN]);
  const six = { '1': Object.fromEntries(Array.from({ length: 6 }, (_, i) => [`s${i}`, { label: 'estimated_area', at: A_SITE, radius: 500 } as Landing])) };

  it('show only the estimated ones and say how many are missing', async () => {
    await open(filesOf([forty], six), 'show=landings');
    const [map] = await maps();
    expect(says('6 of 40 throws have an estimated landing. None is confirmed.')).toBeTruthy();
    expect(says('34 landings not known.')).toBeTruthy();
    expect(map!.querySelectorAll('.landing')).toHaveLength(6);
    expect(map!.querySelector('.landing text')).toBeNull();
    expect(map!.querySelector('[role="button"]')).toBeNull();
    expect(screen.getAllByText('Estimated area, 10 m wide')).toHaveLength(6);
    expect(screen.getAllByRole('link', { name: /^3D, Round 1, Shock Bolt/ })).toHaveLength(6 + 40);
    expect(document.body.textContent).not.toMatch(/landed here/i);
  });

  it('say when the file is not there, and still filter', async () => {
    await open(filesOf(), 'show=landings');
    await maps();
    expect(screen.getByText(/The landings of this match could not be loaded/)).toBeTruthy();
    // Without the file, only Sage's orb has a label that may be drawn.
    expect(says('1 of 6 throws has an estimated landing. None is confirmed.')).toBeTruthy();
    await select('Player', 'ann');
    expect(says('0 of 3 throws have an estimated landing. None is confirmed.')).toBeTruthy();
  });
});

describe('one player', () => {
  const section = () => within(screen.getByRole('region', { name: 'One player, every throw' }));

  it('shows every throw, grouped by ability, whatever is chosen above', async () => {
    await open(filesOf(), 'team=2&side=attack');
    await maps();
    // The first player of the first team.
    expect(section().getByRole('button', { name: /ann$/ }).getAttribute('aria-pressed')).toBe('true');
    expect(section().getByText('3 throws in 2 rounds.')).toBeTruthy();
    expect(hrefs(section().getByRole('group', { name: 'Recon Bolt' }))).toEqual([
      ['Round 1, Recon Bolt, ann, 1:35', '#/match/s1-1/round/1?t=5&sel=pann'],
      ['3D, Round 1, Recon Bolt, ann, 1:35', '#/match/s1-1/round/1?t=5&sel=pann&cast=a'],
      ['Round 2, Recon Bolt, ann, 1:36', '#/match/s1-1/round/2?t=4&sel=pann'],
      ['3D, Round 2, Recon Bolt, ann, 1:36', '#/match/s1-1/round/2?t=4&sel=pann&cast=d'],
    ]);
    expect(within(section().getByRole('group', { name: 'Shock Bolt' })).getAllByRole('link')).toHaveLength(2);
    const map = section().getByRole('group', { name: 'Map of Haven' });
    expect(within(map).getAllByRole('link').map((a) => a.getAttribute('href'))).toContain('#/match/s1-1/round/1?t=8&sel=pann');
    expect(map.querySelectorAll('.aim')).toHaveLength(3);
    expect(section().getByText(/^Dashes show the aim\./)).toBeTruthy();
    await select('Ability of ann', 'shock-bolt');
    expect(section().getByText('1 throw in 1 round.')).toBeTruthy();
    expect(within(map).getAllByRole('link')).toHaveLength(1);
  });

  it('changes with the button, and draws no aim for an ability that is placed on a map screen', async () => {
    await open(filesOf([ONE, [...TWO, ['g', 9, 'cat', 'dark-cover', 'early', 'A Site', A_SITE]]]));
    await maps();
    await press(/cat$/);
    expect(section().getByText('2 throws in 1 round.')).toBeTruthy();
    expect(section().getByRole('group', { name: 'Map of Haven' }).querySelectorAll('.aim')).toHaveLength(1);
    expect(window.location.hash).toContain('who=cat');
  });
});

it('hands 3D what the flat map shows, and opens what is picked there', async () => {
  await open(filesOf(), 'view=3d&seen=3d');
  await ready();
  const squares = await screen.findByRole('group', { name: '3D squares' });
  await act(async () => void fireEvent.click(within(squares).getAllByRole('button')[0]!));
  expect(screen.getByText('4 throws from this spot, about 4 m wide.')).toBeTruthy();
  const own = screen.getByRole('group', { name: '3D throws' });
  await act(async () => void fireEvent.click(within(own).getByRole('button', { name: 'block 1:b' })));
  expect(window.location.hash).toBe('#/match/s1-1/round/1?t=8&sel=pann');
});

it('says how many throws have no position', async () => {
  await open(filesOf([[...ONE, ['x', 9, 'dan', 'slow-orb', 'early', null, null]], TWO]));
  await ready();
  expect(screen.getByText('1 throw of this match has no position and is left out.')).toBeTruthy();
  cleanup();
  await open();
  await ready();
  expect(screen.queryByText(/no position/)).toBeNull();
});

it('takes the whole page when nobody used utility, or the file is not there', async () => {
  await open(filesOf([[], []]));
  expect(await screen.findByText('Nobody used utility in this match')).toBeTruthy();
  cleanup();
  const { 'data/utility/s1-1.json': _, ...without } = filesOf();
  await open(without);
  expect(await screen.findByText('The utility of this match could not be loaded')).toBeTruthy();
});
