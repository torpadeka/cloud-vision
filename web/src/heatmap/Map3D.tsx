import { useId, useLayoutEffect, useRef } from 'react';
import { CameraHelp, cameraKey, useScene } from '../utility3d/useScene';
import type { Picture } from './throws';
import './map3d.css';

interface Props {
  mapFile: string;
  picture: Picture;
  /** A click on a block gives the ID of its square, and a click on a throw the ID of the throw. */
  onPick: (id: string) => void;
}

export function Map3D(props: Props) {
  // A canvas that has closed its WebGL context can't open another, so each map gets its own.
  return <Scene key={props.mapFile} {...props} />;
}

const MEANS: Record<Picture['kind'], string> = { squares: ' Taller blocks mean more throws.', landings: '', throws: ' Dashes show the aim, not the flight path.' };

function Scene({ mapFile, picture, onPick }: Props) {
  const picked = useRef(onPick);
  useLayoutEffect(() => { picked.current = onPick; }, [onPick]);
  const { canvas, view, problem } = useScene(mapFile, async () => {
    const { start } = await import('../utility3d/matchScene');
    return (element, map) => start(element, map, (id) => picked.current(id));
  }, []);
  useLayoutEffect(() => view?.show(picture), [view, picture]);
  const help = useId();

  if (problem) return <p role="status">3D is off. {problem}</p>;
  function reset() {
    view?.reset();
    canvas.current?.focus({ preventScroll: true });
  }
  return (
    <div className="map3d">
      <div className="map3d-view">
        <canvas ref={canvas} tabIndex={0} aria-label="3D map of the utility" aria-describedby={view ? help : undefined}
          onKeyDown={(event) => cameraKey(event, view, reset)}
        />
        {!view && <p role="status">Opening 3D…</p>}
      </div>
      {view && (
        <div className="map3d-notes">
          <button type="button" onClick={reset}>Reset camera</button>
          <p>Pale floor is estimated. Wall heights are illustrative.{MEANS[picture.kind]}</p>
          <CameraHelp id={help} />
        </div>
      )}
    </div>
  );
}
