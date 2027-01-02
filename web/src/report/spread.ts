import type { Spot } from '../data/types';

/** Marks are this high in pixels, and as wide as their text needs. */
export const HEIGHT = 24;
const GAP = 2;
/** A mark may be this far from where it belongs, in centimeters. The page says so. */
export const FURTHEST = 400;
const STEP = 25;

export interface Mark {
  pos: Spot;
}

export interface Placed<M extends Mark> {
  /** More than one if they found no room of their own. The first one has the most rounds, and the group belongs to its place. */
  marks: M[];
  pos: Spot;
}

/** From the closest to the furthest. The place itself comes first. */
const OFFSETS: Spot[] = [[0, 0]];
for (let far = STEP; far <= FURTHEST; far += STEP) for (let i = 0; i < 24; i++) OFFSETS.push([far * Math.cos((i * Math.PI) / 12), far * Math.sin((i * Math.PI) / 12)]);

/** Inside the outline of the map and in none of its holes. */
export function onFloor(outline: Spot[][], [x, y]: Spot): boolean {
  let inside = false;
  for (const ring of outline) {
    for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
      const [x1, y1] = ring[i]!;
      const [x2, y2] = ring[j]!;
      if (y1 > y !== y2 > y && x < ((x2 - x1) * (y - y1)) / (y2 - y1) + x1) inside = !inside;
    }
  }
  return inside;
}

/** Remembers the floor around each place, so zooming doesn't measure it again. */
export function floorAround(outline: Spot[][]) {
  const known = new Map<string, (boolean | undefined)[]>();
  return (pos: Spot, offset: number): boolean => {
    const key = pos.join(' ');
    let around = known.get(key);
    if (!around) known.set(key, (around = []));
    const [dx, dy] = OFFSETS[offset]!;
    return (around[offset] ??= !outline.length || onFloor(outline, [pos[0] + dx, pos[1] + dy]));
  };
}

/**
 * Put every mark where it can be read. `marks` starts with the most important one, which moves the least.
 * A mark without room within 4 m joins the closest other one, and they become a group.
 */
export function spread<M extends Mark>(marks: M[], scale: number, widthOf: (marks: M[]) => number, floor: ReturnType<typeof floorAround>): Placed<M>[] {
  let groups = marks.map((m) => [m]);
  for (;;) {
    const placed: (Placed<M> & { width: number })[] = [];
    let full: M[] | null = null;
    for (const group of groups) {
      const home = group[0]!.pos;
      const width = widthOf(group);
      const free = ([x, y]: Spot) => placed.every((p) => Math.abs(p.pos[1] - y) * scale >= (p.width + width) / 2 + GAP || Math.abs(p.pos[0] - x) * scale >= HEIGHT + GAP);
      const room = (walls: boolean) => OFFSETS.findIndex(([dx, dy], i) => free([home[0] + dx, home[1] + dy]) && (!walls || floor(home, i)));
      let at = room(true);
      // The drawing can miss a spot where somebody really stood. Then the mark stays there.
      if (at < 0 && !OFFSETS.some((_, i) => floor(home, i))) at = room(false);
      if (at < 0) {
        full = group;
        break;
      }
      placed.push({ marks: group, width, pos: [home[0] + OFFSETS[at]![0], home[1] + OFFSETS[at]![1]] });
    }
    if (!full) return placed;
    const lost = full;
    const far = (p: Placed<M>) => Math.hypot(p.marks[0]!.pos[0] - lost[0]!.pos[0], p.marks[0]!.pos[1] - lost[0]!.pos[1]);
    // There is always one, because the first mark has the whole map to itself.
    const host = placed.reduce((best, p) => (far(best) <= far(p) ? best : p));
    groups = groups.flatMap((g) => (g === lost ? [] : g === host.marks ? [[...g, ...lost]] : [g]));
  }
}
