import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import type { Cast, MapFile, Round, Spot, Vec3 } from '../data/types';
import { aimOf } from '../replay/events';
import type { Estimate } from '../replay/landing';
import type { Shown } from '../replay/state';
import { drape, levelOf } from './estimate';
import { aimEnd, type Floor, floorOf, playerHeights } from './floor';
import { terrain, world } from './terrain';

const EYE = 155;
const FIRST = 0x4996ff;
const SECOND = 0xff792d;
const up = new THREE.Vector3(0, 1, 0);
export type View = ReturnType<typeof start>;

export function start(canvas: HTMLCanvasElement, map: MapFile, round: Round, firstTeam: string | undefined) {
  const context = canvas.getContext('webgl2', { antialias: true });
  if (!context) throw new Error('WebGL 2 unavailable');
  const renderer = new THREE.WebGLRenderer({ canvas, context });
  renderer.setPixelRatio(Math.min(2, devicePixelRatio));
  const scene = new THREE.Scene();
  scene.background = new THREE.Color(0x222731);
  const camera = new THREE.PerspectiveCamera(50, 1, 3, 40000);
  const orbit = new OrbitControls(camera, canvas);
  orbit.minDistance = 160;
  orbit.maxDistance = 17000;
  orbit.maxPolarAngle = Math.PI / 2 - 0.02;
  const draw = () => renderer.render(scene, camera);
  const observer = new ResizeObserver(resize);
  let selected: Cast;
  let eyes = false;

  const ring = new THREE.Mesh(new THREE.RingGeometry(54, 67, 40), new THREE.MeshBasicMaterial({ color: 0xffffff, side: THREE.DoubleSide }));
  ring.rotation.x = -Math.PI / 2;
  const line = new THREE.Line(new THREE.BufferGeometry(), new THREE.LineDashedMaterial({ color: 0xffffff, dashSize: 62, gapSize: 34, depthTest: false }));
  line.renderOrder = 2;
  line.material.transparent = true;
  // No depth test, because walls and boxes must not cut a hard edge into an estimate.
  const landing = new THREE.Mesh(new THREE.BufferGeometry(), new THREE.MeshBasicMaterial({ vertexColors: true, transparent: true, depthTest: false, depthWrite: false, side: THREE.DoubleSide }));
  landing.renderOrder = 1;
  landing.visible = false;
  /** The middle of an estimated area, so the first view shows it together with the thrower. */
  let area: THREE.Vector3 | null = null;
  let landed = false;
  // A confirmed landing is a point: a ring and a dot on the floor, and a post with a head, large enough to find from across the map.
  const pin = new THREE.Group();
  const paint = new THREE.MeshBasicMaterial({ transparent: true, depthTest: false, depthWrite: false, side: THREE.DoubleSide });
  const flat = [new THREE.RingGeometry(75, 95, 40), new THREE.CircleGeometry(24, 20)].map((shape) => new THREE.Mesh(shape.rotateX(-Math.PI / 2), paint));
  const post = new THREE.Mesh(new THREE.CylinderGeometry(9, 9, 300, 8).translate(0, 150, 0), paint);
  const head = new THREE.Mesh(new THREE.SphereGeometry(42).translate(0, 320, 0), paint);
  pin.add(...flat, post, head);
  for (const part of pin.children) part.renderOrder = 3;
  pin.visible = false;
  let pinned = false;
  const players = new THREE.Group();
  const utility = new THREE.Group();
  scene.add(ring, line, landing, pin, players, utility);
  let height: ReturnType<typeof playerHeights>;
  let floor: Floor;
  try {
    floor = floorOf(map);
    height = playerHeights(round, floor);
    terrain(scene, map, floor);
    observer.observe(canvas);
    orbit.addEventListener('change', draw);
  } catch (error) {
    dispose();
    throw error;
  }

  function resize() {
    const { clientWidth: width, clientHeight: height } = canvas;
    if (!width || !height) return;
    renderer.setSize(width, height, false);
    camera.aspect = width / height;
    // 103 degrees is the approximate horizontal field of view.
    camera.fov = eyes ? THREE.MathUtils.radToDeg(2 * Math.atan(Math.tan(THREE.MathUtils.degToRad(51.5)) / camera.aspect)) : 50;
    camera.updateProjectionMatrix();
    draw();
  }

  function setEyes(firstPerson: boolean) {
    eyes = firstPerson && !!selected.view && Math.hypot(...selected.view) > 0;
    const eye = world(selected.pos!).addScaledVector(up, EYE);
    orbit.enabled = !eyes;
    if (eyes && selected.view) {
      camera.position.copy(eye);
      camera.lookAt(eye.clone().add(world(selected.view)));
    } else {
      orbit.target.copy(eye);
      camera.position.copy(eye).add(new THREE.Vector3(810, 1050, 1240));
      if (area) {
        // From behind the thrower, a little to the side, and as far back as both need.
        const way = area.clone().sub(eye).setY(0);
        const far = way.length() + 1000;
        way.normalize();
        orbit.target.lerp(area, 0.5);
        camera.position.copy(orbit.target).addScaledVector(way, -far * 0.9).addScaledVector(new THREE.Vector3(-way.z, 0, way.x), far * 0.45).addScaledVector(up, far * 0.8);
      }
      orbit.update();
    }
    line.visible = !eyes && !!aimOf(selected) && line.geometry.hasAttribute('position');
    ring.visible = !eyes;
    landing.visible = landed && !eyes;
    pin.visible = pinned && !eyes;
    utility.visible = !eyes;
    for (const body of players.children) body.visible = !(eyes && body.name === selected.player) && body.userData.alive;
    resize();
  }

  function focus(cast: Cast) {
    selected = cast;
    const feet = world(cast.pos!);
    ring.position.copy(feet).addScaledVector(up, 5);
    const direction = aimOf(cast);
    line.geometry.dispose();
    line.geometry = new THREE.BufferGeometry();
    if (direction && Math.hypot(...direction)) {
      const [x, y, z] = cast.pos!;
      const eye: Vec3 = [x, y, z + EYE];
      line.geometry.setFromPoints([world(eye), world(aimEnd(map, eye, direction))]);
      line.computeLineDistances();
    }
    setEyes(false);
  }

  /** What may be drawn of the landing of this throw. Null draws nothing. True if the floor under `exact` is a guess. */
  function land(cast: Cast, estimate: Estimate | null, firstPlayers: boolean, exact: Spot | null = null) {
    landing.geometry.dispose();
    landing.geometry = new THREE.BufferGeometry();
    landed = !!estimate;
    area = null;
    if (estimate) {
      const level = levelOf(estimate, cast, round, height);
      const { points, opacity } = drape(estimate, floor, level);
      const isFar = Math.hypot(estimate.from[0] - cast.pos![0], estimate.from[1] - cast.pos![1]) > estimate.radius;
      if (isFar) area = world([...estimate.from, floor(estimate.from, level) ?? cast.pos![2]]);
      const { r, g, b } = new THREE.Color(firstPlayers ? FIRST : SECOND);
      landing.geometry.setFromPoints(points.map(world));
      landing.geometry.setAttribute('color', new THREE.Float32BufferAttribute(opacity.flatMap((seen) => [r, g, b, seen]), 4));
    }
    pinned = !!exact;
    if (exact) {
      pin.position.copy(world([...exact, floor(exact, cast.pos![2]) ?? cast.pos![2]])).addScaledVector(up, 8);
      paint.color.set(firstPlayers ? FIRST : SECOND);
      if (Math.hypot(exact[0] - cast.pos![0], exact[1] - cast.pos![1]) > 500) area = pin.position.clone();
    }
    setEyes(eyes);
    // It was marked on a flat map, which can't say on which of two floors. Where no floor is known, it is a guess too.
    return !!exact && (floor(exact) === undefined || floor(exact, -1e9) !== floor(exact, 1e9));
  }

  function update(cast: Cast, shown: Shown, time: number) {
    if (selected !== cast) focus(cast);
    shown.players.forEach(({ player, where, died, faded }, i) => {
      let body = players.children[i];
      if (!body) {
        const first = player.team === firstTeam;
        const material = new THREE.MeshBasicMaterial({ color: first ? FIRST : SECOND });
        body = new THREE.Group();
        body.name = player.id;
        const torso = new THREE.Mesh(first ? new THREE.CapsuleGeometry(37, 57) : new THREE.BoxGeometry(65, 130, 65), material);
        torso.position.y = 65;
        const head = new THREE.Mesh(new THREE.SphereGeometry(23), material);
        head.position.y = EYE;
        body.add(torso, head);
        players.add(body);
      }
      const atThrow = player.id === cast.player && time === cast.t;
      let position = atThrow ? cast.pos : null;
      if (!position && died === null && 'pos' in where) {
        const z = height(player.id, where.pos, time);
        if (z !== undefined) position = [...where.pos, z];
      }
      body.userData.alive = !!position;
      body.visible = !!position && !(eyes && player.id === cast.player);
      if (position) body.position.copy(world(position));
      body.scale.setScalar(faded && !atThrow ? 0.75 : 1);
    });
    // Reuse a marker for each simultaneous cast as the replay advances.
    for (const mark of utility.children) mark.visible = false;
    let count = 0;
    for (const other of shown.casts) {
      if (!other.pos || other.precision === 'none' || other === cast) continue;
      let mark = utility.children[count++];
      if (!mark) {
        mark = new THREE.Mesh(new THREE.OctahedronGeometry(22), new THREE.MeshBasicMaterial({ color: 0xffffff }));
        utility.add(mark);
      }
      mark.visible = true;
      mark.position.copy(world(other.pos)).addScaledVector(up, 215);
    }
    draw();
  }

  function key(key: string, shift: boolean) {
    if (eyes) return false;
    const dx = Number(key === 'ArrowRight') - Number(key === 'ArrowLeft');
    const dy = Number(key === 'ArrowUp') - Number(key === 'ArrowDown');
    if (dx || dy) {
      if (shift) orbit.pan(-dx * 40, dy * 40);
      else {
        orbit.rotateLeft(dx * 0.16);
        orbit.rotateUp(dy * 0.16);
      }
    } else if (key === '+' || key === '=') orbit.dollyIn(0.8);
    else if (key === '-') orbit.dollyOut(0.8);
    else return false;
    orbit.update();
    return true;
  }

  function dispose() {
    observer.disconnect();
    orbit.removeEventListener('change', draw);
    orbit.dispose();
    scene.traverse((item) => {
      if (item instanceof THREE.Mesh || item instanceof THREE.Line || item instanceof THREE.Sprite) {
        item.geometry.dispose();
        if (item.material.map) item.material.map.dispose();
        item.material.dispose();
      }
    });
    renderer.dispose();
    renderer.forceContextLoss();
  }
  return { update, land, setEyes, key, dispose };
}
