import * as THREE from 'three';
import type { MapFile, Spot, Vec3 } from '../data/types';
import type { Floor } from './floor';

// GRID x points up the flat map and y points right. Three uses y for height.
export const world = ([x, y, z]: Vec3) => new THREE.Vector3(y, z, -x);

function quad(buffer: number[], a: Vec3, b: Vec3, c: Vec3, d: Vec3) {
  for (const [x, y, z] of [a, b, c, a, c, d]) buffer.push(y, z, -x);
}

function mesh(scene: THREE.Scene, points: number[], color: number, opacity = 1) {
  if (!points.length) return;
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(points, 3));
  const material = new THREE.MeshBasicMaterial({ color, side: THREE.DoubleSide, opacity, transparent: opacity < 1, depthWrite: opacity === 1 });
  scene.add(new THREE.Mesh(geometry, material));
}

export function terrain(scene: THREE.Scene, map: MapFile, floor: Floor) {
  const measured: number[] = [];
  const guessed: number[] = [];
  const raised: number[] = [];
  const edges: number[] = [];
  const walls: number[] = [];
  const rim: number[] = [];
  const { cell, origin, size: [, cols] } = map;
  function tile(points: number[], i: number, j: number, z: number) {
    const x = origin[0] + i * cell;
    const y = origin[1] + j * cell;
    quad(points, [x, y, z], [x + cell, y, z], [x + cell, y + cell, z], [x, y + cell, z]);
  }
  map.floor.forEach((z, k) => {
    if (z === null) return;
    const i = Math.floor(k / cols);
    const j = k % cols;
    const x = origin[0] + i * cell;
    const y = origin[1] + j * cell;
    const surface = map.guessed[k] ? guessed : measured;
    tile(surface, i, j, z);
    // Join the short steps of slopes. The map file supplies ledges above 45 cm.
    const across = map.floor[k + cols];
    const along = j + 1 < cols ? map.floor[k + 1] : null;
    if (across != null && across !== z && Math.abs(across - z) <= 45) {
      quad(surface, [x + cell, y, z], [x + cell, y + cell, z], [x + cell, y + cell, across], [x + cell, y, across]);
    }
    if (along != null && along !== z && Math.abs(along - z) <= 45) {
      quad(surface, [x, y + cell, z], [x + cell, y + cell, z], [x + cell, y + cell, along], [x, y + cell, along]);
    }
  });
  for (const [i, j, z] of map.upper) tile(raised, i, j, z);
  for (const [x, y, u, v, high, low] of map.ledges) {
    quad(edges, [x, y, low], [u, v, low], [u, v, high], [x, y, high]);
  }
  for (const { corners, base, top } of map.boxes) {
    const [a, b, c, d] = corners;
    if (!a || !b || !c || !d) continue;
    quad(raised, [...a, top], [...b, top], [...c, top], [...d, top]);
    sides(corners, () => [base, top], edges);
  }
  // A translucent fence follows the measured outline. Its height is illustrative.
  for (const ring of map.outline) {
    sides(ring, (p) => {
      const z = floor(p) ?? 0;
      return [z, z + 260];
    }, walls);
  }
  function sides(ring: Spot[], heights: (p: Spot) => [number, number], buffer: number[]) {
    ring.forEach((a, i) => {
      const b = ring[(i + 1) % ring.length]!;
      const [low, high] = heights(a);
      const [nextLow, nextHigh] = heights(b);
      quad(buffer, [...a, low], [...b, nextLow], [...b, nextHigh], [...a, high]);
      rim.push(a[1], high, -a[0], b[1], nextHigh, -b[0]);
    });
  }
  mesh(scene, measured, 0x505967);
  mesh(scene, guessed, 0x848e9b);
  mesh(scene, raised, 0x697588);
  mesh(scene, edges, 0x353b47);
  mesh(scene, walls, 0xc2d2e4, 0.17);
  const lines = new THREE.BufferGeometry();
  lines.setAttribute('position', new THREE.Float32BufferAttribute(rim, 3));
  scene.add(new THREE.LineSegments(lines, new THREE.LineBasicMaterial({ color: 0x9ba6b5 })));

  for (const { name, pos } of map.sites) {
    const tag = document.createElement('canvas');
    tag.width = tag.height = 96;
    const ctx = tag.getContext('2d')!;
    ctx.font = 'bold 64px sans-serif';
    ctx.textAlign = 'center';
    ctx.fillStyle = 'white';
    ctx.fillText(name, 48, 70);
    const texture = new THREE.CanvasTexture(tag);
    const sprite = new THREE.Sprite(new THREE.SpriteMaterial({ map: texture, depthWrite: false }));
    sprite.position.copy(world([...pos, (floor(pos) ?? 0) + 350]));
    sprite.scale.setScalar(260);
    scene.add(sprite);
  }
}
