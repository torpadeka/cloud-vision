import { abilityOf } from '../data/abilities';
import type { Cast, Drawing, Landings, Match, Round, Side, Spot, Utility, UtilityRow } from '../data/types';
import { type Estimate, estimateOf, landingOf } from '../replay/landing';
import { onMap } from '../replay/where';
import type { Asked } from './asked';

/** One use of utility, with what the server counted about it. */
export interface Throw {
  /** Unique in the match. */
  id: string;
  round: Round;
  cast: Cast;
  /** Where the player stood. */
  spot: Spot;
  team: string;
  side: Side;
  part: UtilityRow['part'];
  place: string | null;
}

/** Every throw that counts, in the order of the match, and how many have no position. They come from the rows of "Most used utility", so both always count the same. */
export function throwsOf(match: Match, utility: Utility): { throws: Throw[]; lost: number } {
  const rounds = new Map(match.rounds.map((round) => [round.n, round]));
  const taken = new Set<Cast>();
  const throws: Throw[] = [];
  let lost = 0;
  for (const { player, ability, team, side, part, place, throws: times } of utility.rows) {
    for (const { n, t } of times) {
      const round = rounds.get(n);
      // Two of the same ability can have the same time.
      const cast = round?.casts.find((c) => c.player === player && c.ability === ability && c.t === t && !taken.has(c));
      if (!round || !cast) continue;
      taken.add(cast);
      const spot: Spot | null = cast.pos && [cast.pos[0], cast.pos[1]];
      if (spot && onMap(spot)) throws.push({ id: `${n}:${cast.id}`, round, cast, spot, team, side, part, place });
      else lost++;
    }
  }
  return { throws: throws.sort((a, b) => a.round.n - b.round.n || a.cast.t - b.cast.t), lost };
}

export const fits = ({ team, side, part, cast }: Throw, asked: Asked) =>
  (!asked.team || team === asked.team) && (!asked.side || side === asked.side) && (!asked.part || part === asked.part) &&
  (!asked.player || cast.player === asked.player) && (!asked.ability || cast.ability === asked.ability) && (!asked.type || abilityOf(cast.ability).type === asked.type);

/** Centimeters. */
export const SQUARE = 400;

export interface Square {
  id: string;
  middle: Spot;
  throws: Throw[];
}

/** From this many throws on, a square is one step darker. */
export const STEPS = [1, 3, 6, 12] as const;
/** 1 to 4. */
export const stepOf = (throws: number) => STEPS.filter((from) => throws >= from).length;

/** Throws on squares of 4 m, the busiest first. A square that is mostly behind a wall joins the nearest one that isn't, so no number stands on a wall. */
export function squaresOf(throws: Throw[], isFloor: ((spot: Spot) => boolean) | null): Square[] {
  const found = new Map<string, Square>();
  const isOpen = new Map<string, boolean>();
  const open = (i: number, j: number) => {
    const id = `${i},${j}`;
    if (!isOpen.has(id)) isOpen.set(id, !isFloor || share(i, j, isFloor) >= 0.5);
    return isOpen.get(id)!;
  };
  for (const one of throws) {
    const own = [Math.floor(one.spot[0] / SQUARE), Math.floor(one.spot[1] / SQUARE)] as const;
    let [i, j] = own;
    if (!open(i, j)) {
      const away = (at: readonly [number, number]) => Math.hypot(middleOf(...at)[0] - one.spot[0], middleOf(...at)[1] - one.spot[1]);
      const near = AROUND.map(([di, dj]) => [own[0] + di, own[1] + dj] as const).filter((at) => open(...at));
      [i, j] = near.sort((a, b) => away(a) - away(b))[0] ?? own;
    }
    const id = `${i},${j}`;
    if (!found.has(id)) found.set(id, { id, middle: middleOf(i, j), throws: [] });
    found.get(id)!.throws.push(one);
  }
  return [...found.values()].sort((a, b) => b.throws.length - a.throws.length || a.id.localeCompare(b.id));
}

const AROUND = [-1, 0, 1].flatMap((i) => [-1, 0, 1].map((j) => [i, j] as const)).filter(([i, j]) => i || j);
const middleOf = (i: number, j: number): Spot => [(i + 0.5) * SQUARE, (j + 0.5) * SQUARE];

/** How much of a square is floor, from 25 points in it. */
function share(i: number, j: number, isFloor: (spot: Spot) => boolean): number {
  const at = [0.1, 0.3, 0.5, 0.7, 0.9];
  return at.flatMap((x) => at.map((y) => isFloor([(i + x) * SQUARE, (j + y) * SQUARE]))).filter(Boolean).length / 25;
}

/** Inside the outline of our own drawing and not in one of its holes. */
export const floorOf = ({ outline }: Drawing) => ([x, y]: Spot) =>
  outline.reduce((inside, ring) => ring.reduce((now, [x1, y1], n) => {
    const [x2, y2] = ring[(n + 1) % ring.length]!;
    return y1 > y !== y2 > y && x < x1 + ((y - y1) / (y2 - y1)) * (x2 - x1) ? !now : now;
  }, inside), false);

/** A throw whose landing may be drawn. */
export interface Landed {
  one: Throw;
  estimate: Estimate;
}

export function landedOf(throws: Throw[], landings: Landings | null): Landed[] {
  return throws.flatMap((one) => {
    const estimate = estimateOf(one.cast, landingOf(landings, one.round, one.cast));
    return estimate ? [{ one, estimate }] : [];
  });
}

/** What a map shows, flat or in 3D. Both get the same, so they can't disagree. */
export type Picture =
  | { kind: 'squares'; squares: Square[]; /** ID of a square. */ chosen: string | undefined }
  | { kind: 'landings'; landed: Landed[] }
  /** All of one player. */
  | { kind: 'throws'; throws: Throw[]; team: 'one' | 'two' };
