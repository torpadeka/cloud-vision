import { expect, it } from 'vitest';
import { cast, mapFile, played } from '../testing';
import { aimEnd, floorOf, playerHeights } from './floor';

it('uses the nearest floor within one metre and keeps the previous level on a bridge', () => {
  const floor = floorOf(mapFile({ upper: [[0, 1, 280], [0, 1, 510]] }));
  expect(floor([25, 75])).toBe(20);
  expect(floor([25, 75], 265)).toBe(280);
  expect(floor([25, 125], 480)).toBe(510);
  expect(floor([25, 201])).toBeUndefined();
});

it('measures the 40 cm margin perpendicular to a rotated box edge', () => {
  const floor = floorOf(mapFile({
    cell: 250, boxes: [{ corners: [[100, 0], [200, 100], [100, 200], [0, 100]], base: 0, top: 120 }],
  }));
  expect(floor([100, 100])).toBe(120);
  expect(floor([121, 121])).toBe(120);
  expect(floor([122, 122])).toBe(0);
  expect(floor([122, 122], 110)).toBe(120);
  expect(floor([151, 151], 110)).toBe(0);
});

it('uses the box top inside the box and resolves its edge from the last height', () => {
  const floor = floorOf(mapFile({
    cell: 200, boxes: [{ corners: [[0, 0], [150, 0], [150, 150], [0, 150]], base: 0, top: 120 }],
  }));
  expect(floor([75, 75])).toBe(120);
  expect(floor([10, 75], 15)).toBe(0);
  expect(floor([10, 75], 110)).toBe(120);
});

it('reconstructs each player’s level from earlier samples and casts in either seek direction', () => {
  const floor = floorOf(mapFile({ floor: [280, 0, 0], upper: [[0, 1, 280]] }));
  const round = played(1, {
    positions: { ann: [[0, 25, 25], [1, 25, 75]], bob: [[0, 25, 125], [1, 25, 75]] },
    casts: [cast('c1', 2, 'bob', 'recon-bolt', { pos: [25, 75, 280] })],
  });
  const height = playerHeights(round, floor);
  expect(height('bob', [25, 75], 2)).toBe(280);
  expect(height('bob', [25, 75], 1)).toBe(0);
  expect(height('ann', [25, 75], 1)).toBe(280);
});

it('limits the aim to 40 metres in space and clips it at either edge', () => {
  const map = mapFile({ cell: 5000 });
  expect(aimEnd(map, [50, 50, 155], [0, 3, 4])).toEqual([50, 2450, 3355]);
  expect(aimEnd(map, [50, 50, 155], [-1, 0, 1])).toEqual([0, 50, 205]);
  expect(aimEnd(map, [4950, 50, 155], [1, 1, 0])).toEqual([5000, 100, 155]);
});
