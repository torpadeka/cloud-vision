import { type DependencyList, type KeyboardEvent, useEffect, useRef, useState } from 'react';
import { loadMap, LoadError } from '../data/load';
import type { MapFile } from '../data/types';

let lastMap: Promise<MapFile> | undefined;
let lastName: string;

/** Share one pending request and retain just the last map's data after closing. */
function mapFor(name: string) {
  if (lastMap && lastName === name) return lastMap;
  lastName = name;
  const request = loadMap(name);
  function forget() {
    if (lastMap === request) lastMap = undefined;
  }
  // A missing or incomplete map can be rebuilt while the replay is open.
  void request.then((map) => { if (!map.check.use3d) forget(); }, forget);
  lastMap = request;
  return request;
}

/** A 3D view of a map on a canvas. `load` gets the code of the view, so that three.js stays out of the main bundle. A new view is made when the map or one of `deps` changes. */
export function useScene<View extends { dispose: () => void }>(
  mapFile: string,
  load: () => Promise<(canvas: HTMLCanvasElement, map: MapFile) => View>,
  deps: DependencyList,
) {
  const canvas = useRef<HTMLCanvasElement>(null);
  const [view, setView] = useState<View | null>(null);
  const [problem, setProblem] = useState('');

  useEffect(() => {
    let closed = false;
    let scene: View | undefined;
    const element = canvas.current!;
    function fail(message: string) {
      if (closed) return;
      element.removeEventListener('webglcontextlost', lost);
      scene?.dispose();
      scene = undefined;
      setView(null);
      setProblem(message);
    }
    function lost() {
      fail('The browser lost its 3D connection.');
    }
    async function open() {
      const map = await mapFor(mapFile);
      if (closed) return;
      if (!map.check.use3d) return fail(map.check.why2d || 'This map has too little measured floor.');
      const start = await load();
      if (closed) return;
      scene = start(element, map);
      element.addEventListener('webglcontextlost', lost);
      setView(() => scene!);
    }
    void open().catch((error) => {
      if (error instanceof LoadError) fail(error.failure === 'missing' ? 'This map has no 3D shape.' : 'The map file could not be read.');
      else fail('The browser could not start the 3D view. Check WebGL 2 support.');
    });
    return () => {
      closed = true;
      element.removeEventListener('webglcontextlost', lost);
      scene?.dispose();
    };
  }, [mapFile, ...deps]);

  return { canvas, view, problem };
}

/** The keys of a 3D view. 0 resets the camera. */
export function cameraKey(event: KeyboardEvent, view: { key: (key: string, shift: boolean) => boolean } | null, reset: () => void) {
  if (!view || event.ctrlKey || event.metaKey || event.altKey) return;
  if (event.key === '0') reset();
  else if (!view.key(event.key, event.shiftKey)) return;
  event.preventDefault();
}

export function CameraHelp({ id }: { id: string }) {
  return (
    <details id={id}>
      <summary>Camera controls</summary>
      <p>Drag or use arrows to orbit. Right-drag, use two fingers or hold Shift with arrows to move. Scroll, pinch or use + and − to zoom. Press 0 to reset.</p>
    </details>
  );
}
