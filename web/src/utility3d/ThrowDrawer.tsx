import { useEffect, useLayoutEffect, useMemo, useRef, useState } from 'react';
import { abilityOf } from '../data/abilities';
import type { Cast, Landing, Landings, Match, Round } from '../data/types';
import { useClock } from '../replay/clock';
import { aimOf } from '../replay/events';
import { estimateOf, landingOf, tellLanding } from '../replay/landing';
import { timeOf } from '../replay/say';
import type { Shown } from '../replay/state';
import { CameraHelp, cameraKey, useScene } from './useScene';
import './drawer.css';

interface Props {
  match: Match;
  round: Round;
  mapFile: string;
  cast: Cast;
  teams: string[];
  shown: Shown;
  landings: Landings | null | undefined;
}

export function ThrowDrawer(props: Props) {
  const { match, round, cast, landings } = props;
  const landing = useMemo(() => landingOf(landings, round, cast), [landings, round, cast]);
  const { label, why } = tellLanding(landing);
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
        <p><b>{label}.</b> {why}</p>
        {ability.type === 'flash' && <p>GRID does not record who was flashed.</p>}
      </div>
    </aside>
  );
}

function Scene({ match, mapFile, cast, teams, round, shown, landing }: Props & { landing: Landing }) {
  const firstTeam = teams[0];
  const estimate = useMemo(() => estimateOf(cast, landing), [cast, landing]);
  const isFirst = match.players.find((p) => p.id === cast.player)?.team === firstTeam;
  const time = useClock((state) => state.time);
  const [eyes, setEyes] = useState(false);
  const aim = aimOf(cast);
  const { canvas, view, problem } = useScene(mapFile, async () => {
    const { start } = await import('./scene');
    return (element, map) => start(element, map, round, firstTeam);
  }, [round, firstTeam]);

  useLayoutEffect(() => setEyes(false), [cast]);
  useLayoutEffect(() => view?.update(cast, shown, time), [view, cast, shown, time]);
  useLayoutEffect(() => view?.land(cast, estimate, isFirst), [view, cast, estimate, isFirst]);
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
          onKeyDown={(event) => cameraKey(event, view, () => camera(false))}
        />
        {!view && <p role="status">Opening 3D…</p>}
        {view && !eyes && aim && Math.hypot(...aim) > 0 && <p className="aim-key">aim, not the flight path</p>}
        {view && !eyes && estimate && <p className={`landing-key ${isFirst ? 'one' : 'two'}`}>{tellLanding(landing).label}</p>}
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
          {eyes && <p>Eye height and field of view are approximate.</p>}
          <CameraHelp id="camera-help" />
        </>
      )}
    </>
  );
}
