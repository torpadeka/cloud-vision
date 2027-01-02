import * as THREE from 'three';
import type { Cast, MapFile, Round, Vec3 } from '../data/types';
import { aimOf } from '../replay/events';
import type { Estimate } from '../replay/landing';
import type { Shown } from '../replay/state';
import { drape, levelOf } from './estimate';
import { aimEnd, playerHeights } from './floor';
import { openStage } from './stage';
import { world } from './terrain';

const EYE = 155;
const FIRST = 0x4996ff;
const SECOND = 0xff792d;
const up = new THREE.Vector3(0, 1, 0);
export type View = ReturnType<typeof start>;

export function start(canvas: HTMLCanvasElement, map: MapFile, round: Round, firstTeam: string | undefined) {
  let selected: Cast;
  let eyes = false;
  // 103 degrees is the approximate horizontal field of view.
  const { scene, camera, orbit, floor, draw, resize, move, dispose } = openStage(canvas, map, (camera) => {
    camera.fov = eyes ? THREE.MathUtils.radToDeg(2 * Math.atan(Math.tan(THREE.MathUtils.degToRad(51.5)) / camera.aspect)) : 50;
  });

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
  const players = new THREE.Group();
  const utility = new THREE.Group();
  scene.add(ring, line, landing, players, utility);
  let height: ReturnType<typeof playerHeights>;
  try {
    height = playerHeights(round, floor);
  } catch (error) {
    dispose();
    throw error;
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

  /** What may be drawn of the landing of this throw. Null draws nothing. */
  function land(cast: Cast, estimate: Estimate | null, firstPlayers: boolean) {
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
    setEyes(eyes);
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
    utility.visible = !eyes;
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

  const key = (key: string, shift: boolean) => !eyes && move(key, shift);
  return { update, land, setEyes, key, dispose };
}
