import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import * as THREE from 'three';
import { afterEach, beforeEach, expect, it, vi } from 'vitest';
import { Map3D } from '../heatmap/Map3D';
import { type Picture, squaresOf, type Throw } from '../heatmap/throws';
import { cast, mapFile, played, serve } from '../testing';

/** Stands in for WebGL, which jsdom lacks, and keeps what would be drawn last. */
const gpu = vi.hoisted(() => ({ made: 0, scene: null as unknown, camera: null as unknown }));
vi.mock('three', async (original) => ({
  ...(await original()),
  WebGLRenderer: class {
    constructor() { gpu.made++; }
    render(scene: unknown, camera: unknown) { Object.assign(gpu, { scene, camera }); }
    setPixelRatio() {}
    setSize() {}
    dispose() {}
    forceContextLoss() {}
  },
}));

const scene = () => gpu.scene as THREE.Scene;
const camera = () => gpu.camera as THREE.PerspectiveCamera;
const size = { width: 800, height: 600 };

beforeEach(() => {
  gpu.made = 0;
  vi.stubGlobal('ResizeObserver', class { observe() {} disconnect() {} });
  vi.spyOn(HTMLCanvasElement.prototype, 'getContext').mockReturnValue({} as never);
  vi.spyOn(HTMLElement.prototype, 'clientWidth', 'get').mockReturnValue(size.width);
  vi.spyOn(HTMLElement.prototype, 'clientHeight', 'get').mockReturnValue(size.height);
  vi.spyOn(Element.prototype, 'getBoundingClientRect').mockReturnValue({ left: 0, top: 0, ...size } as DOMRect);
  HTMLElement.prototype.setPointerCapture ??= () => {};
  HTMLElement.prototype.releasePointerCapture ??= () => {};
});
afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});

const map = mapFile({ size: [80, 80], cell: 50, floor: Array<number>(6400).fill(0), guessed: Array<number>(6400).fill(0), sites: [], outline: [[[0, 0], [4000, 0], [4000, 4000], [0, 4000]]] });

const thrown = (x: number, y: number, n: number): Throw[] => Array.from({ length: n }, (_, i) => {
  const one = cast(`c${x}-${y}-${i}`, i, 'ann', 'recon-bolt', { pos: [x, y, 0] });
  return { id: `1:${one.id}`, round: played(1, { casts: [one] }), cast: one, spot: [x, y], team: '1', side: 'attack', part: 'early', place: null };
});
const squares = (...throws: Throw[][]): Picture => ({ kind: 'squares', squares: squaresOf(throws.flat(), null), chosen: undefined });

/** What can be picked, by its ID. */
function picks() {
  const found = new Map<string, THREE.Object3D>();
  scene().traverse((item) => { if (item.userData.id) found.set(item.userData.id as string, item); });
  return found;
}
const heightOf = (id: string) => new THREE.Box3().setFromObject(picks().get(id)!).getSize(new THREE.Vector3()).y;
function onScreen(id: string) {
  camera().updateMatrixWorld();
  const { x, y } = picks().get(id)!.position.clone().project(camera());
  return { clientX: ((x + 1) / 2) * size.width, clientY: ((1 - y) / 2) * size.height };
}

async function open(picture: Picture, onPick = vi.fn()) {
  vi.stubGlobal('fetch', serve({ 'data/maps/foundry.json': map }).answer);
  const page = (next: Picture) => <Map3D mapFile="foundry" picture={next} onPick={onPick} />;
  const view = render(page(picture));
  await screen.findByRole('button', { name: 'Reset camera' });
  return { onPick, show: (next: Picture) => view.rerender(page(next)), canvas: screen.getByLabelText('3D map of the utility') };
}
const pointer = (at: { clientX: number; clientY: number }) => ({ ...at, button: 0, pointerId: 1, isPrimary: true });

it('makes a block taller for more throws', async () => {
  await open(squares(thrown(600, 600, 1), thrown(1800, 1800, 5)));
  expect(heightOf('4,4')).toBeGreaterThan(heightOf('1,1'));
  expect(screen.getByText(/Taller blocks mean more throws\./)).toBeTruthy();
});

it('gives the ID of a clicked block, and nothing for a drag', async () => {
  const { canvas, onPick } = await open(squares(thrown(600, 600, 1), thrown(3000, 3000, 2)));
  const at = onScreen('1,1');
  fireEvent.pointerDown(canvas, pointer(at));
  fireEvent.pointerUp(canvas, pointer({ clientX: at.clientX + 30, clientY: at.clientY }));
  expect(onPick).not.toHaveBeenCalled();
  fireEvent.pointerDown(canvas, pointer(at));
  fireEvent.pointerUp(canvas, pointer({ clientX: at.clientX + 2, clientY: at.clientY }));
  expect(onPick.mock.calls).toEqual([['1,1']]);
});

it('shows a pointer cursor only over what can be picked', async () => {
  const { canvas } = await open(squares(thrown(600, 600, 1)));
  fireEvent.pointerMove(canvas, onScreen('1,1'));
  expect(canvas.style.cursor).toBe('pointer');
  fireEvent.pointerMove(canvas, { clientX: 1, clientY: 1 });
  expect(canvas.style.cursor).toBe('');
});

it('picks a throw by its marker, and says that dashes show the aim', async () => {
  const throws = thrown(2000, 2000, 1);
  const { canvas, onPick } = await open({ kind: 'throws', throws, team: 'two' });
  fireEvent.pointerDown(canvas, pointer(onScreen(throws[0]!.id)));
  fireEvent.pointerUp(canvas, pointer(onScreen(throws[0]!.id)));
  expect(onPick.mock.calls).toEqual([[throws[0]!.id]]);
  expect(screen.getByText(/Dashes show the aim/)).toBeTruthy();
});

it('replaces the picture without moving the camera, and resets the camera on demand', async () => {
  const { canvas, show } = await open(squares(thrown(600, 600, 1)));
  const first = camera().position.clone();
  fireEvent.keyDown(canvas, { key: 'ArrowLeft' });
  fireEvent.keyDown(canvas, { key: '+' });
  const turned = camera().position.clone();
  expect(turned.distanceTo(first)).toBeGreaterThan(100);
  show(squares(thrown(3000, 3000, 1)));
  expect([...picks().keys()]).toEqual(['7,7']);
  expect(camera().position.distanceTo(turned)).toBeLessThan(1);
  fireEvent.keyDown(canvas, { key: '0' });
  expect(camera().position.distanceTo(first)).toBeLessThan(1);
  fireEvent.keyDown(canvas, { key: 'ArrowUp' });
  fireEvent.click(screen.getByRole('button', { name: 'Reset camera' }));
  expect(camera().position.distanceTo(first)).toBeLessThan(1);
  expect(gpu.made).toBe(1);
});

it('draws landings over the floor, and nothing when there are none', async () => {
  const [one] = thrown(2000, 2000, 1);
  const { show } = await open({ kind: 'landings', landed: [] });
  const things = () => {
    let count = 0;
    scene().traverse(() => { count++; });
    return count;
  };
  const empty = things();
  show({ kind: 'landings', landed: [{ one: one!, estimate: { from: [2000, 2000], to: [2000, 2000], radius: 500 } }] });
  expect(things()).toBe(empty + 1);
  show({ kind: 'landings', landed: [] });
  expect(things()).toBe(empty);
});

it('says why 3D is off for a map', async () => {
  vi.stubGlobal('fetch', serve({ 'data/maps/flat.json': { ...map, map: 'flat', check: { ...map.check, use3d: false, why2d: 'Too little floor was measured.' } } }).answer);
  render(<Map3D mapFile="flat" picture={squares()} onPick={() => {}} />);
  await waitFor(() => expect(screen.getByRole('status').textContent).toBe('3D is off. Too little floor was measured.'));
  expect(gpu.made).toBe(0);
});
