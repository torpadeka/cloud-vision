import type { Object3D, Scene } from 'three';
import { expect, it, vi } from 'vitest';
import { stateAt } from '../replay/state';
import { cast, mapFile, match, played, players } from '../testing';
import { start } from './scene';

const drawn = vi.hoisted(() => ({ utility: 0, pins: [] as Object3D[] }));

// jsdom has no WebGL. This counts the markers of other utility in the picture that was drawn last.
vi.mock('three', async (original) => ({
  ...(await original<typeof import('three')>()),
  WebGLRenderer: class {
    render(scene: Scene) {
      drawn.utility = 0;
      drawn.pins = [];
      scene.traverseVisible((item) => {
        if ('geometry' in item && (item.geometry as { type: string }).type === 'CylinderGeometry') drawn.pins.push(item.parent!);
        if ('geometry' in item && (item.geometry as { type: string }).type === 'OctahedronGeometry') drawn.utility++;
      });
    }
    setPixelRatio() {}
    setSize() {}
    dispose() {}
    forceContextLoss() {}
  },
}));
vi.stubGlobal('ResizeObserver', class { observe() {} disconnect() {} });

it("hides other utility in the thrower's view and shows it again after a reset", () => {
  const picked = cast('c1', 10, 'ann', 'recon-bolt', { pos: [25, 25, 0] });
  const round = played(1, { casts: [picked, cast('c2', 9, 'bob', 'updraft', { pos: [25, 75, 20] })] });
  const game = match({ players, rounds: [round] });
  const canvas = document.createElement('canvas');
  Object.defineProperties(canvas, { getContext: { value: () => ({}) }, clientWidth: { value: 400 }, clientHeight: { value: 300 } });
  const view = start(canvas, mapFile({ sites: [] }), round, '1');

  view.update(picked, stateAt(game, round, 10), 10);
  expect(drawn.utility).toBe(1);
  view.setEyes(true);
  expect(drawn.utility).toBe(0);
  view.update(picked, stateAt(game, round, 11), 11);
  expect(drawn.utility).toBe(0);
  view.setEyes(false);
  expect(drawn.utility).toBe(1);
  view.dispose();
});

it("puts a pin on the floor nearest the thrower's height, and hides it in the thrower's view", () => {
  const picked = cast('c1', 10, 'ann', 'recon-bolt', { pos: [25, 25, 300] });
  const round = played(1, { casts: [picked] });
  const game = match({ players, rounds: [round] });
  const canvas = document.createElement('canvas');
  Object.defineProperties(canvas, { getContext: { value: () => ({}) }, clientWidth: { value: 400 }, clientHeight: { value: 300 } });
  const view = start(canvas, mapFile({ sites: [], upper: [[0, 1, 280]] }), round, '1');
  view.update(picked, stateAt(game, round, 10), 10);

  expect(view.land(picked, null, true, [25, 25]), 'one floor there').toBe(false);
  expect(drawn.pins).toHaveLength(1);
  expect(view.land(picked, null, true, [25, 75]), 'two floors there').toBe(true);
  // Up is y in the picture.
  expect(drawn.pins[0]?.position.y).toBeCloseTo(288);
  expect(view.land(picked, null, true, [900, 900]), 'no floor is known there').toBe(true);
  view.setEyes(true);
  expect(drawn.pins).toHaveLength(0);
  view.setEyes(false);
  expect(drawn.pins).toHaveLength(1);
  view.land(picked, null, true);
  expect(drawn.pins).toHaveLength(0);
  view.dispose();
});
