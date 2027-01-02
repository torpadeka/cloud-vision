import { useEffect, useLayoutEffect, useMemo, useRef, useState } from 'react';
import { abilityOf } from '../data/abilities';
import { loadMap, LoadError } from '../data/load';
import type { Cast, Landing, Landings, MapFile, Match, Round } from '../data/types';
import { RemoveLanding } from '../lineups/ConfirmLanding';
import { useClock } from '../replay/clock';
import { aimOf } from '../replay/events';
import { confirmedAt, estimateOf, landingOf, tellLanding } from '../replay/landing';
import { timeOf } from '../replay/say';
import type { Shown } from '../replay/state';
import type { View } from './scene';
import './drawer.css';

interface Props {
  match: Match;
  round: Round;
  mapFile: string;
  cast: Cast;
  teams: string[];
  shown: Shown;
  landings: Landings | null | undefined;
  /** Called after a confirmed landing was removed. Without it, there is no server and no button. */
  onRemoved?: () => void;
}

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

export function ThrowDrawer(props: Props) {
  const { match, round, cast, landings, onRemoved } = props;
  const landing = useMemo(() => landingOf(landings, round, cast), [landings, round, cast]);
  const { label, why } = tellLanding(landing, match.players);
  const player = match.players.find((p) => p.id === cast.player);
  const ability = abilityOf(cast.ability);
  const pos = cast.precision === 'none' ? null : cast.pos;
  const aim = aimOf(cast);
  const close = useClock((state) => state.closeThrow);
  const drawer = useRef<HTMLElement>(null);
  useEffect(() => {
    drawer.current?.focus({ preventScroll: true });
    if (window.matchMedia?.('(max-width: 800px)').matches) drawer.current?.scrollIntoView({ block: 'nearest' });
  }, [cast]);
  return (
    <aside className="throw" aria-label="Selected throw" tabIndex={-1} ref={drawer}>
      <header>
        <div>
          <h2>{ability.name}</h2>
          <p>{player?.name ?? 'Unknown player'} · {timeOf(round, cast.t)}{cast.precision === 'rough' && ' · rough position'}</p>
        </div>
        <button type="button" onClick={close}>Close</button>
      </header>
      {pos ? (
        <Scene key={round.id} {...props} landing={landing} />
      ) : (
        <p role="status">No exact 3D position was recorded for this throw.</p>
      )}
      <div className="throw-facts">
        {pos && <p>Spot in cm · {pos.map((n) => Math.round(n)).join(', ')}</p>}
        <p>{aim && Math.hypot(...aim) ? `Aim · ${aim.map((n) => n.toFixed(3)).join(', ')}` :
          ability.landing === 'not_possible' ? 'Aim cannot locate this ability.' : 'No aim recorded.'}</p>
        <p className="landing-words"><b>{label}.</b> {why}</p>
        {landing.label === 'confirmed' && onRemoved && <RemoveLanding key={landing.id} id={landing.id} label="Remove this landing" onRemoved={onRemoved} />}
        {ability.type === 'flash' && <p>GRID does not record who was flashed.</p>}
      </div>
    </aside>
  );
}

function Scene({ match, mapFile, cast, teams, round, shown, landing }: Props & { landing: Landing }) {
  const firstTeam = teams[0];
  const estimate = useMemo(() => estimateOf(cast, landing), [cast, landing]);
  const exact = confirmedAt(landing);
  const [guessed, setGuessed] = useState(false);
  const isFirst = match.players.find((p) => p.id === cast.player)?.team === firstTeam;
  const time = useClock((state) => state.time);
  const canvas = useRef<HTMLCanvasElement>(null);
  const [view, setView] = useState<View | null>(null);
  const [problem, setProblem] = useState('');
  const [eyes, setEyes] = useState(false);
  const aim = aimOf(cast);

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
      const { start } = await import('./scene');
      if (closed) return;
      scene = start(element, map, round, firstTeam);
      element.addEventListener('webglcontextlost', lost);
      setView(scene);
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
  }, [mapFile, round, firstTeam]);

  useLayoutEffect(() => setEyes(false), [cast]);
  useLayoutEffect(() => view?.update(cast, shown, time), [view, cast, shown, time]);
  useLayoutEffect(() => setGuessed(!!view?.land(cast, estimate, isFirst, exact)), [view, cast, estimate, isFirst, exact]);
  function camera(firstPerson: boolean) {
    view?.setEyes(firstPerson);
    setEyes(firstPerson);
    canvas.current?.focus({ preventScroll: true });
  }

  if (problem) return <p role="status">3D is off. {problem}</p>;
  return (
    <>
      <div className="throw-map">
        <canvas ref={canvas} tabIndex={0} aria-label="3D map of the throw" aria-describedby="camera-help"
          onKeyDown={(event) => {
            if (!view || event.ctrlKey || event.metaKey || event.altKey) return;
            if (event.key === '0') camera(false);
            else if (!view.key(event.key, event.shiftKey)) return;
            event.preventDefault();
          }}
        />
        {!view && <p role="status">Opening 3D…</p>}
        {view && !eyes && aim && Math.hypot(...aim) > 0 && <p className="aim-key">aim, not the flight path</p>}
        {view && !eyes && (estimate || exact) && <p className={`landing-key ${isFirst ? 'one' : 'two'}${exact ? ' exact' : ''}`}>{tellLanding(landing).label}</p>}
        {eyes && <span className="crosshair" aria-hidden="true">+</span>}
      </div>
      {view && (
        <>
          <div className="camera-buttons">
            {aim && Math.hypot(...aim) > 0 &&
              <button type="button" aria-pressed={eyes} onClick={() => camera(!eyes)}>Thrower's view</button>}
            <button type="button" onClick={() => camera(false)}>Reset camera</button>
          </div>
          <p>Pale floor is estimated. Wall heights are illustrative.</p>
          {guessed && <p>The mark is from the flat map, so its height is a guess here.</p>}
          {eyes && <p>Eye height and field of view are approximate.</p>}
          <details id="camera-help">
            <summary>Camera controls</summary>
            <p>Drag or use arrows to orbit. Right-drag, use two fingers or hold Shift with arrows to move. Scroll, pinch or use + and − to zoom. Press 0 to reset.</p>
          </details>
        </>
      )}
    </>
  );
}
