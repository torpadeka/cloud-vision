import type { Cast, Round, Spot } from '../data/types';
import type { Estimate } from '../replay/landing';
import type { Floor, playerHeights } from './floor';

/** Squares from the middle of an estimate to its edge. */
const STEPS = 6;
/** Above the floor, in centimeters. */
const LIFT = 8;

/** An estimated landing laid over the floor, in triangles. It fades to nothing at its edge. `level` is the height to start from, where a map has several floors. */
export function drape({ from, to, radius }: Estimate, floor: Floor, level: number | undefined): { points: [x: number, y: number, z: number][]; opacity: number[] } {
  const length = Math.hypot(to[0] - from[0], to[1] - from[1]);
  const [ux, uy] = length ? [(to[0] - from[0]) / length, (to[1] - from[1]) / length] : [1, 0];
  const step = radius / STEPS;
  const rows = Math.ceil((length + 2 * radius) / step);
  const points: [number, number, number][] = [];
  const opacity: number[] = [];
  // Along the middle first, so each row starts on the level the one before it was on.
  let last = level;
  const grid = Array.from({ length: rows + 1 }, (_, row) => {
    const along = Math.min(row * step, length + 2 * radius) - radius;
    last = floor([from[0] + ux * along, from[1] + uy * along], last) ?? last;
    return Array.from({ length: 2 * STEPS + 1 }, (_, column) => {
      const across = (column - STEPS) * step;
      const spot: Spot = [from[0] + ux * along - uy * across, from[1] + uy * along + ux * across];
      const away = Math.hypot(along - Math.min(length, Math.max(0, along)), across) / radius;
      // The same fade as on the flat map.
      const seen = away < 0.5 ? 0.55 - 0.2 * away : Math.max(0, 0.9 * (1 - away));
      return { point: [...spot, (floor(spot, last) ?? last ?? 0) + LIFT] as [number, number, number], seen };
    });
  });
  for (let row = 0; row < rows; row++) {
    for (let column = 0; column < 2 * STEPS; column++) {
      const [a, b, c, d] = [grid[row]![column]!, grid[row]![column + 1]!, grid[row + 1]![column + 1]!, grid[row + 1]![column]!];
      for (const { point, seen } of [a, b, c, a, c, d]) {
        points.push(point);
        opacity.push(seen);
      }
    }
  }
  return { points, opacity };
}

/** The level an estimate lies on: that of the victim it was made from, or else of the thrower. */
export function levelOf(estimate: Estimate, cast: Cast, round: Round, height: ReturnType<typeof playerHeights>): number | undefined {
  const near = (spot: Spot) => Math.hypot(spot[0] - estimate.from[0], spot[1] - estimate.from[1]) <= estimate.radius;
  const hit = round.damage.find((d) => d.from === cast.player && d.with === cast.ability && d.t >= cast.t && d.pos && near(d.pos));
  const isThrower = cast.pos && estimate.from[0] === cast.pos[0] && estimate.from[1] === cast.pos[1];
  return !isThrower && hit?.pos ? height(hit.to, hit.pos, hit.t) : cast.pos?.[2];
}
