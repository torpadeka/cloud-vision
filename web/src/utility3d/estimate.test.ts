import { expect, it } from 'vitest';
import { cast, mapFile, played } from '../testing';
import { drape, levelOf } from './estimate';
import { floorOf, playerHeights } from './floor';

const flat = () => 20;

it('lays an area over the floor that fades to nothing at its edge', () => {
  const { points, opacity } = drape({ from: [1000, 2000], to: [1000, 2000], radius: 500 }, flat, undefined);
  const seen = points.filter((_, i) => opacity[i]! > 0).map(([x, y]) => Math.hypot(x - 1000, y - 2000));
  expect(Math.max(...seen)).toBeLessThan(500);
  expect(Math.max(...seen)).toBeGreaterThan(400);
  points.forEach(([x, y], i) => {
    if (Math.hypot(x - 1000, y - 2000) >= 500) expect(opacity[i]).toBe(0);
  });
  expect(Math.max(...opacity)).toBeCloseTo(0.55);
  expect(new Set(points.map(([, , z]) => z))).toEqual(new Set([28]));
});

it('lays a line along the aim with soft sides and ends', () => {
  const { points, opacity } = drape({ from: [0, 0], to: [0, 4000], radius: 150 }, flat, undefined);
  const seen = points.filter((_, i) => opacity[i]! > 0);
  expect(Math.max(...seen.map(([x]) => Math.abs(x)))).toBeLessThan(150);
  expect(Math.max(...seen.map(([, y]) => y))).toBeGreaterThan(4000);
  expect(Math.max(...seen.map(([, y]) => y))).toBeLessThan(4150);
});

it('lies on the level where the victim stood', () => {
  const map = mapFile({ cell: 2000, upper: [[0, 0, 300]] });
  const floor = floorOf(map);
  const thrown = cast('c1', 5, 'ann', 'snake-bite', { pos: [1900, 1900, 0] });
  const up = cast('c2', 6, 'bob', 'updraft', { pos: [500, 500, 300] });
  const hit = { t: 7, from: 'ann', to: 'bob', with: 'snake-bite', amount: 9, pos: [500, 500] as [number, number] };
  const round = played(1, { casts: [thrown, up], damage: [hit], positions: {  bob: [], ann: [] } });
  const estimate = { from: [500, 500] as [number, number], to: [500, 500] as [number, number], radius: 500 };
  const level = levelOf(estimate, thrown, round, playerHeights(round, floor));
  expect(level).toBe(300);
  expect(drape(estimate, floor, level).points[0]?.[2]).toBe(308);
  expect(levelOf({ ...estimate, from: [1900, 1900], to: [1900, 1900] }, thrown, round, playerHeights(round, floor)), 'near the player').toBe(0);
});
