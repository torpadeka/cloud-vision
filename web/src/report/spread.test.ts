import { describe, expect, it } from 'vitest';
import type { Spot } from '../data/types';
import { floorAround, FURTHEST, HEIGHT, onFloor, spread } from './spread';

/** 100 m by 100 m, with a hole of 20 m in the middle. */
const ROOM: Spot[][] = [[[0, 0], [10_000, 0], [10_000, 10_000], [0, 10_000]], [[4000, 4000], [6000, 4000], [6000, 6000], [4000, 6000]]];
/** A hallway that is 3 m wide. */
const HALL: Spot[][] = [[[0, 0], [300, 0], [300, 1000], [0, 1000]]];
const at = (...spots: Spot[]) => spots.map((pos, n) => ({ pos, n }));
const place = (marks: { pos: Spot; n: number }[], outline: Spot[][], scale = 0.08, width = HEIGHT) => spread(marks, scale, () => width, floorAround(outline));

function readable(placed: ReturnType<typeof place>, outline: Spot[][], scale = 0.08, width = HEIGHT) {
  for (const [i, { pos, marks }] of placed.entries()) {
    expect(onFloor(outline, pos)).toBe(true);
    expect(Math.hypot(pos[0] - marks[0]!.pos[0], pos[1] - marks[0]!.pos[1])).toBeLessThanOrEqual(FURTHEST + 1e-6);
    for (const other of placed.slice(i + 1)) {
      const apart = Math.abs(other.pos[1] - pos[1]) * scale >= width || Math.abs(other.pos[0] - pos[0]) * scale >= HEIGHT;
      expect(apart, `${pos} and ${other.pos}`).toBe(true);
    }
  }
}

describe('the floor', () => {
  it('is inside the outline and not in a hole', () => {
    expect([[100, 100], [5000, 5000], [-1, 50], [9999, 9999]].map((p) => onFloor(ROOM, p as Spot))).toEqual([true, false, false, true]);
  });
});

describe('marks on the map', () => {
  it('stay where they belong when there is room', () => {
    const marks = at([1000, 1000], [2000, 1000]);
    expect(place(marks, ROOM).map((p) => p.pos)).toEqual(marks.map((m) => m.pos));
  });

  it('move apart on the floor, and the first one stays', () => {
    const marks = at([1000, 1000], [1050, 1000], [1000, 1050], [3980, 5000], [3990, 5000]);
    const placed = place(marks, ROOM, 0.15);
    expect(placed).toHaveLength(5);
    expect(placed[0]!.pos).toEqual([1000, 1000]);
    readable(placed, ROOM, 0.15);
  });

  it('become one group without room, and nobody is lost', () => {
    const marks = at([150, 500], [150, 520], [150, 480], [150, 540], [150, 460]);
    const placed = place(marks, HALL, 0.05);
    expect(placed.length).toBeLessThan(5);
    expect(placed.some((p) => p.marks.length > 1)).toBe(true);
    expect(placed.flatMap((p) => p.marks.map((m) => m.n)).sort()).toEqual([0, 1, 2, 3, 4]);
    readable(placed, HALL, 0.05);
    // Closer up there is more room.
    expect(place(marks, HALL, 0.5)).toHaveLength(5);
  });

  it('can be read in any crowd', () => {
    // The same made-up crowd each time.
    let seed = 7;
    const random = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
    const marks = at(...Array.from({ length: 60 }, (): Spot => [200 + random() * 3000, 200 + random() * 3000]));
    for (const scale of [0.03, 0.08, 0.3]) {
      const placed = place(marks, ROOM, scale, 34);
      readable(placed, ROOM, scale, 34);
      expect(placed.flatMap((p) => p.marks)).toHaveLength(60);
    }
  });

  it('stays where the player was if the drawing has no floor there, or there is no drawing', () => {
    expect(place(at([5000, 5000], [1000, 1000]), ROOM).map((p) => p.pos)).toEqual([[5000, 5000], [1000, 1000]]);
    expect(place(at([5000, 5000]), []).map((p) => p.pos)).toEqual([[5000, 5000]]);
  });
});
