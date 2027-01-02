import { expect, it } from 'vitest';
import type { Cast, Spot, Utility, UtilityRow } from '../data/types';
import { cast, drawing, match, played, players } from '../testing';
import { fits, floorOf, landedOf, squaresOf, stepOf, throwsOf } from './throws';

const row = (player: string, ability: string, throws: [n: number, t: number][], change: Partial<UtilityRow> = {}): UtilityRow => ({
  team: '1', side: 'attack', player, ability, place: 'A Lobby', part: 'early', rounds: 1, of: 2, throws: throws.map(([n, t]) => ({ n, t })), ...change,
});
const utility = (...rows: UtilityRow[]): Utility => ({ format: 1, id: 's1-1', hasPlaces: true, rows, damage: [] });
const at = (x: number, y: number): Partial<Cast> => ({ pos: [x, y, 0] });
/** One throw of ann at each of these spots, all counted. */
const thrown = (spots: Spot[]) => {
  const round = played(1, { casts: spots.map(([x, y], i) => cast(`c${i + 1}`, i, 'ann', 'recon-bolt', at(x, y))) });
  return throwsOf(match({ players, rounds: [round] }), utility(row('ann', 'recon-bolt', spots.map((_, i) => [1, i])))).throws;
};

it('joins what the server counted with the casts, and says how many have no spot on the map', () => {
  const rounds = [
    played(1, { casts: [cast('c1', 5, 'ann', 'recon-bolt'), cast('c2', 5, 'ann', 'recon-bolt'), cast('c3', 90, 'ann', 'recon-bolt')] }),
    played(2, { casts: [cast('c1', 3, 'bob', 'updraft', { pos: null, precision: 'none' }), cast('c2', 4, 'bob', 'updraft', at(-50_000, 0)), cast('c3', 1, 'bob', 'updraft')] }),
  ];
  const { throws, lost } = throwsOf(match({ players, rounds }), utility(row('bob', 'updraft', [[2, 3], [2, 4], [2, 1]], { team: '2', side: 'defense' }), row('ann', 'recon-bolt', [[1, 5], [1, 5]])));
  // Not c3 of round 1: it came after the round was decided, so the server left it out.
  expect(throws.map((t) => t.id)).toEqual(['1:c1', '1:c2', '2:c3']);
  expect(throws[2]).toMatchObject({ team: '2', side: 'defense', part: 'early', place: 'A Lobby', spot: [1000, 1000] });
  expect(lost).toBe(2);
});

it('filters by all six', () => {
  const [one] = thrown([[0, 0]]);
  expect(fits(one!, {})).toBe(true);
  expect(fits(one!, { team: '1', side: 'attack', player: 'ann', type: 'recon', ability: 'recon-bolt', part: 'early' })).toBe(true);
  for (const wrong of [{ team: '2' }, { side: 'defense' }, { player: 'bob' }, { type: 'smoke' }, { ability: 'updraft' }, { part: 'later' }] as const) expect(fits(one!, wrong)).toBe(false);
});

it('counts throws on 4 m squares, the busiest first', () => {
  const squares = squaresOf(thrown([[10, 10], [500, 10], [399, 399], [-1, 10]]), null);
  expect(squares.map((s) => [s.middle, s.throws.length])).toEqual([[[200, 200], 2], [[-200, 200], 1], [[600, 200], 1]]);
  expect([1, 2, 3, 5, 6, 11, 12, 50].map(stepOf)).toEqual([1, 1, 2, 2, 3, 3, 4, 4]);
});

it('moves throws off a square that is mostly behind a wall, and loses none', () => {
  // Floor from x = 300, so the first square is three quarters wall.
  const isFloor = ([x]: Spot) => x >= 300;
  const squares = squaresOf(thrown([[350, 100], [500, 100], [350, 700]]), isFloor);
  expect(squares.map((s) => [s.middle, s.throws.length])).toEqual([[[600, 200], 2], [[600, 600], 1]]);
  // Nothing near is open, so it stays where it was thrown.
  expect(squaresOf(thrown([[350, 100]]), () => false)[0]!.middle).toEqual([200, 200]);
});

it('knows the floor of a drawing, without its holes', () => {
  const isFloor = floorOf(drawing({ outline: [[[0, 0], [1000, 0], [1000, 1000], [0, 1000]], [[400, 400], [600, 400], [600, 600], [400, 600]]] }));
  expect([[100, 100], [500, 500], [1500, 500], [900, 500]].map((s) => isFloor(s as Spot))).toEqual([true, false, false, true]);
});

it('draws only landings that are estimated', () => {
  const throws = thrown([[0, 0], [1000, 0]]);
  expect(landedOf(throws, null)).toEqual([]);
  const landed = landedOf(throws, { format: 1, id: 's1-1', rounds: { 1: { c2: { label: 'estimated_area', at: [50, 60], radius: 500 } } } });
  expect(landed).toEqual([{ one: throws[1], estimate: { from: [50, 60], to: [50, 60], radius: 500 } }]);
});
