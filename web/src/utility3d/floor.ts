import type { MapFile, Round, Spot, Vec3 } from '../data/types';

/** Distance to the nearer end along one edge of a possibly rotated rectangle. */
function marginAlong(x: number, y: number, a: Spot, b: Spot) {
  const dx = b[0] - a[0], dy = b[1] - a[1];
  const length = Math.hypot(dx, dy);
  const along = ((x - a[0]) * dx + (y - a[1]) * dy) / length;
  return Math.min(along, length - along);
}

/** The same 1 m search and 40 cm box margin as maps/shape.py. All distances are in cm. */
export function floorOf(map: MapFile) {
  const { size: [rows, cols], cell, origin, floor } = map;
  const upper = new Map<number, number[]>();
  for (const [i, j, z] of map.upper) {
    const key = i * cols + j;
    upper.set(key, [...(upper.get(key) ?? []), z]);
  }

  function nearest(x: number, y: number) {
    const row = Math.floor(x / cell);
    const col = Math.floor(y / cell);
    const here = row * cols + col;
    if (row >= 0 && row < rows && col >= 0 && col < cols && floor[here] != null) return here;
    const reach = Math.ceil(100 / cell) + 1;
    let best = 100;
    let found = -1;
    for (let i = Math.max(row - reach, 0); i <= Math.min(row + reach, rows - 1); i++) {
      for (let j = Math.max(col - reach, 0); j <= Math.min(col + reach, cols - 1); j++) {
        if (floor[i * cols + j] == null) continue;
        const gap = Math.hypot(Math.max(0, i * cell - x, x - (i + 1) * cell), Math.max(0, j * cell - y, y - (j + 1) * cell));
        if (gap <= best) {
          best = gap;
          found = i * cols + j;
        }
      }
    }
    return found;
  }

  return ([x, y]: Spot, last?: number): number | undefined => {
    const index = nearest(x - origin[0], y - origin[1]);
    const base = floor[index];
    if (base == null) return;
    const levels = [base, ...(upper.get(index) ?? [])];
    for (const { corners, top } of map.boxes) {
      const [a, b, , d] = corners;
      if (!a || !b || !d) continue;
      const margin = Math.min(marginAlong(x, y, a, b), marginAlong(x, y, a, d));
      if (margin > 40 && last === undefined) return top;
      if (margin > 0) levels.push(top);
    }
    if (last === undefined) return base;
    return levels.reduce((a, b) => Math.abs(a - last) <= Math.abs(b - last) ? a : b);
  };
}

export type Floor = ReturnType<typeof floorOf>;

/** Resolve levels in sample order, so seeking backwards gives the same answer as playing forwards. */
export function playerHeights(round: Round, floor: Floor) {
  const histories = new Map<string, [number, number][]>();
  for (const [id, samples] of Object.entries(round.positions)) {
    const points: { t: number; x: number; y: number; z?: number }[] = samples.map(([t, x, y]) => ({ t, x, y }));
    for (const cast of round.casts) {
      if (cast.player !== id || !cast.pos || cast.precision === 'none') continue;
      const [x, y, z] = cast.pos;
      points.push({ t: cast.t, x, y, z });
    }
    const heights: [number, number][] = [];
    let last: number | undefined;
    for (const { t, x, y, z } of points.sort((a, b) => a.t - b.t)) {
      last = z ?? floor([x, y], last) ?? last;
      if (last !== undefined) heights.push([t, last]);
    }
    histories.set(id, heights);
  }
  return (id: string, pos: Spot, time: number) => floor(pos, histories.get(id)?.findLast(([t]) => t <= time)?.[1]);
}

/** Clip a direction to the map bounds or 40 m. This makes no collision prediction. */
export function aimEnd(map: MapFile, start: Vec3, direction: Vec3): Vec3 {
  const length = Math.hypot(...direction);
  if (!length) return start;
  let scale = 4000 / length;
  for (const axis of [0, 1] as const) {
    const d = direction[axis];
    if (!d) continue;
    const edge = map.origin[axis] + (d > 0 ? map.size[axis] * map.cell : 0);
    scale = Math.min(scale, Math.max(0, (edge - start[axis]) / d));
  }
  return [start[0] + scale * direction[0], start[1] + scale * direction[1], start[2] + scale * direction[2]];
}
