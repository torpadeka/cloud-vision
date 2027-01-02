import * as THREE from 'three';
import type { MapFile, Round, Vec3 } from '../data/types';
import { type Picture, type Square, SQUARE, stepOf, type Throw } from '../heatmap/throws';
import { aimOf } from '../replay/events';
import { drape, levelOf } from './estimate';
import { playerHeights } from './floor';
import { discard, openStage } from './stage';
import { world } from './terrain';

const EYE = 155;
const FIRST = 0x4996ff;
const SECOND = 0xff792d;
/** From few throws to many. */
const GREYS = [0x8d949f, 0xafb5be, 0xd3d7dd, 0xffffff];
const WIDTH = SQUARE * 0.86;
const AIM = 400;
/** Throws are drawn larger than players, or nobody sees them from above the whole map. */
const MARKER = 2.2;
/** In pixels. A pointer that moves this far is turning the map, not picking. */
const DRAG = 5;

const tall = (throws: number) => Math.min(1500, 80 + 40 * throws);

/** A box whose sides are darker than its top, because nothing here casts light. */
function box(width: number, height: number) {
  const geometry = new THREE.BoxGeometry(width, height, width);
  const normals = geometry.getAttribute('normal');
  const shades = Array.from({ length: normals.count }, (_, i) => {
    const shade = normals.getY(i) > 0.5 ? 1 : Math.abs(normals.getX(i)) > 0.5 ? 0.55 : 0.38;
    return [shade, shade, shade];
  });
  geometry.setAttribute('color', new THREE.Float32BufferAttribute(shades.flat(), 3));
  return geometry;
}

export type MatchView = ReturnType<typeof start>;

export function start(canvas: HTMLCanvasElement, map: MapFile, onPick: (id: string) => void) {
  const { scene, camera, orbit, floor, draw, resize, move, dispose: close } = openStage(canvas, map);
  /** What the picture shows. Replaced as a whole. */
  const content = new THREE.Group();
  scene.add(content);
  /** The blocks or throws that a click can pick. */
  let pickable: THREE.Object3D[] = [];
  const heights = new Map<Round, ReturnType<typeof playerHeights>>();
  const ray = new THREE.Raycaster();

  function addSquare(square: Square, chosen: boolean) {
    const levels = square.throws.map((one) => one.cast.pos![2]).sort((a, b) => a - b);
    const base = (levels[Math.floor((levels.length - 1) / 2)]! + levels[Math.ceil((levels.length - 1) / 2)]!) / 2;
    const height = tall(square.throws.length);
    const block = new THREE.Mesh(box(WIDTH, height), new THREE.MeshBasicMaterial({ color: GREYS[stepOf(square.throws.length) - 1]!, vertexColors: true }));
    block.position.copy(world([...square.middle, base + height / 2]));
    block.userData.id = square.id;
    content.add(block);
    pickable.push(block);
    if (!chosen) return;
    // An outline seen through everything, and a square frame on the floor around the block.
    const edges = new THREE.BoxGeometry(WIDTH + 30, height + 30, WIDTH + 30);
    const outline = new THREE.LineSegments(new THREE.EdgesGeometry(edges), new THREE.LineBasicMaterial({ color: 0xffffff, depthTest: false }));
    edges.dispose();
    outline.renderOrder = 2;
    outline.position.copy(block.position);
    const frame = new THREE.Mesh(new THREE.RingGeometry(SQUARE * 0.75, SQUARE * 0.9, 4, 1, Math.PI / 4), new THREE.MeshBasicMaterial({ color: 0xffffff, side: THREE.DoubleSide }));
    frame.rotation.x = -Math.PI / 2;
    frame.position.copy(world([...square.middle, base + 10]));
    content.add(outline, frame);
  }

  function addLandings({ landed }: Extract<Picture, { kind: 'landings' }>) {
    const points: number[] = [];
    const colors: number[] = [];
    for (const { one, estimate } of landed) {
      let height = heights.get(one.round);
      if (!height) heights.set(one.round, (height = playerHeights(one.round, floor)));
      const area = drape(estimate, floor, levelOf(estimate, one.cast, one.round, height));
      area.points.forEach((point, i) => {
        const { x, y, z } = world(point);
        points.push(x, y, z);
        // Thin enough that areas on top of each other still get brighter.
        colors.push(1, 1, 1, area.opacity[i]! * 0.3);
      });
    }
    if (!points.length) return;
    const geometry = new THREE.BufferGeometry();
    geometry.setAttribute('position', new THREE.Float32BufferAttribute(points, 3));
    geometry.setAttribute('color', new THREE.Float32BufferAttribute(colors, 4));
    // No depth test, because walls and boxes must not cut a hard edge into an estimate.
    const areas = new THREE.Mesh(geometry, new THREE.MeshBasicMaterial({ vertexColors: true, transparent: true, depthTest: false, depthWrite: false, side: THREE.DoubleSide }));
    areas.renderOrder = 1;
    content.add(areas);
  }

  function addThrows(throws: Throw[], team: 'one' | 'two') {
    const material = new THREE.MeshBasicMaterial({ color: team === 'one' ? FIRST : SECOND });
    const shape = team === 'one' ? new THREE.CapsuleGeometry(37, 57) : new THREE.BoxGeometry(65, 130, 65);
    const aims: THREE.Vector3[] = [];
    for (const one of throws) {
      const pos = one.cast.pos!;
      const marker = new THREE.Mesh(shape, material);
      marker.position.copy(world(pos));
      marker.scale.setScalar(MARKER);
      marker.position.y += 65 * MARKER;
      marker.userData.id = one.id;
      content.add(marker);
      pickable.push(marker);
      const aim = aimOf(one.cast);
      const length = aim && Math.hypot(...aim);
      if (!aim || !length) continue;
      const eye: Vec3 = [pos[0], pos[1], pos[2] + EYE];
      aims.push(world(eye), world([eye[0] + (aim[0] / length) * AIM, eye[1] + (aim[1] / length) * AIM, eye[2] + (aim[2] / length) * AIM]));
    }
    if (!aims.length) return;
    const lines = new THREE.LineSegments(new THREE.BufferGeometry().setFromPoints(aims), new THREE.LineDashedMaterial({ color: 0xffffff, dashSize: 62, gapSize: 34 }));
    lines.computeLineDistances();
    content.add(lines);
  }

  function clear() {
    discard(content);
    content.clear();
    pickable = [];
    canvas.style.cursor = '';
  }

  function show(picture: Picture) {
    clear();
    if (picture.kind === 'squares') for (const square of picture.squares) addSquare(square, square.id === picture.chosen);
    else if (picture.kind === 'landings') addLandings(picture);
    else addThrows(picture.throws, picture.team);
    content.updateMatrixWorld();
    draw();
  }

  /** The whole map from above at an angle, with the bottom of the flat map in front. */
  function reset() {
    const bounds = new THREE.Box3().setFromPoints(map.outline.flat().map((spot) => world([...spot, floor(spot) ?? 0])));
    const middle = bounds.getCenter(new THREE.Vector3());
    const radius = bounds.getSize(new THREE.Vector3()).length() / 2;
    resize();
    const far = (radius * 1.7) / Math.min(1, camera.aspect);
    orbit.target.copy(middle);
    camera.position.copy(middle).addScaledVector(new THREE.Vector3(0, 1.1, 0.85).normalize(), far);
    orbit.update();
    draw();
  }

  function pick({ clientX, clientY }: PointerEvent): string | undefined {
    const { left, top, width, height } = canvas.getBoundingClientRect();
    camera.updateMatrixWorld();
    ray.setFromCamera(new THREE.Vector2(((clientX - left) / width) * 2 - 1, 1 - ((clientY - top) / height) * 2), camera);
    return ray.intersectObjects(pickable, false)[0]?.object.userData.id as string | undefined;
  }

  /** Where the main button went down, while it can still be a click. */
  let pressed: { id: number; x: number; y: number } | null = null;
  const moved = (event: PointerEvent) => !!pressed && Math.hypot(event.clientX - pressed.x, event.clientY - pressed.y) >= DRAG;

  function down(event: PointerEvent) {
    // A second finger is a pinch.
    pressed = event.button === 0 && event.isPrimary !== false ? { id: event.pointerId, x: event.clientX, y: event.clientY } : null;
  }
  function hover(event: PointerEvent) {
    if (moved(event)) pressed = null;
    // While a button is down, the style sheet shows the grabbing hand.
    canvas.style.cursor = !event.buttons && pick(event) !== undefined ? 'pointer' : '';
  }
  function up(event: PointerEvent) {
    const clicked = pressed?.id === event.pointerId && !moved(event);
    pressed = null;
    const id = clicked ? pick(event) : undefined;
    if (id !== undefined) onPick(id);
  }
  const cancel = () => { pressed = null; };

  const listeners = { pointerdown: down, pointermove: hover, pointerup: up, pointercancel: cancel } as const;
  function dispose() {
    for (const [type, listener] of Object.entries(listeners)) canvas.removeEventListener(type, listener as EventListener);
    // The stage frees all that is in the scene, the content too.
    close();
  }

  try {
    reset();
    for (const [type, listener] of Object.entries(listeners)) canvas.addEventListener(type, listener as EventListener);
  } catch (error) {
    dispose();
    throw error;
  }

  return { show, reset, key: move, dispose };
}
