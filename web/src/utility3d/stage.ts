import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import type { MapFile } from '../data/types';
import { type Floor, floorOf } from './floor';
import { terrain } from './terrain';

/** Frees the geometry and materials of everything in here. */
export function discard(root: THREE.Object3D) {
  root.traverse((item) => {
    if (item instanceof THREE.Mesh || item instanceof THREE.Line || item instanceof THREE.Sprite) {
      item.geometry.dispose();
      if (item.material.map) item.material.map.dispose();
      item.material.dispose();
    }
  });
}

/** What every 3D view of a map needs: the map, a camera to turn around it, and a picture that is drawn only on a change. `fit` sets up the camera after a change of size. */
export function openStage(canvas: HTMLCanvasElement, map: MapFile, fit?: (camera: THREE.PerspectiveCamera) => void) {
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
  let floor: Floor;
  try {
    floor = floorOf(map);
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
    fit?.(camera);
    camera.updateProjectionMatrix();
    draw();
  }

  /** Orbits, pans or zooms for a key. False for a key that does none of these. */
  function move(key: string, shift: boolean) {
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
    discard(scene);
    renderer.dispose();
    renderer.forceContextLoss();
  }
  return { scene, camera, orbit, floor, draw, resize, move, dispose };
}
