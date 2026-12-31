import { useLayoutEffect, useMemo, useRef, useState } from 'react';
import type { Kill, Match, Round } from '../data/types';
import { mapName } from '../data/words';
import { useClock } from './clock';
import { MapBack } from './MapBack';
import { describe } from './say';
import { toggle } from './selection';
import type { Shown } from './state';
import type { FlatMap } from './useFlatMap';
import { boundsOf, fit, type View } from './view';
import { onMap } from './where';

interface Props {
  match: Match;
  round: Round;
  shown: Shown;
  flat: FlatMap;
  /** IDs of the two teams, circles first. */
  teams: string[];
  letters: Record<string, string>;
  /** The player that is pointed at, here or in the list. */
  pointed: string | null;
  onPoint: (player: string | null) => void;
}

/** The map with everything that is on it at this moment. */
export function Stage({ match, round, shown, flat, teams, letters, pointed, onPoint }: Props) {
  const box = useRef<HTMLDivElement>(null);
  const [size, setSize] = useState({ width: 800, height: 600 });
  useLayoutEffect(() => {
    const measure = () => {
      const { clientWidth: width, clientHeight: height } = box.current ?? {};
      if (width && height) setSize({ width, height });
    };
    measure();
    if (!box.current || typeof ResizeObserver === 'undefined') return;
    const watcher = new ResizeObserver(measure);
    watcher.observe(box.current);
    return () => watcher.disconnect();
  }, []);
  const view = useMemo(() => fit(boundsOf(flat.drawing, flat.minimap?.place ?? null, match), size.width, size.height), [flat, match, size]);

  const { selected, select } = useClock();
  const named = pointed ?? (selected?.kind === 'player' ? selected.id : null);
  const visible = shown.players.filter((p) => !p.hidden);
  const label = visible.find((p) => p.player.id === named);
  // The named player lies on top of the others.
  const order = visible.filter((p) => p !== label).concat(label ?? []);
  const shape = (team: string) => (team === teams[0] ? 'one' : 'two');

  return (
    <div ref={box} className="stage" role="group" aria-label={`Map of ${mapName(match.map)}`}>
      <MapBack flat={flat} view={view} />
      <svg className="marks" width={size.width} height={size.height}>
        {order.filter((p) => p.died !== null).map(mark)}
        {shown.spike?.pos && <Spike state={shown.spike.state} at={view.at(shown.spike.pos)} />}
        {shown.kills.map((k) => (
          <Shot key={`${k.t} ${k.victim}`} kill={k} view={view} team={shape(match.players.find((p) => p.id === k.killer)?.team ?? '')} />
        ))}
        {order.filter((p) => p.died === null).map(mark)}
      </svg>
      {label && 'pos' in label.where && <Tip at={view.at(label.where.pos)} view={view} {...describe(label, match, round, flat.drawing?.sites)} />}
    </div>
  );

  function mark(p: Shown['players'][number]) {
    if (p.where.kind === 'none') return null;
    const { id, team } = p.player;
    const [x, y] = view.at(p.where.pos);
    const about = describe(p, match, round, flat.drawing?.sites);
    const classes = ['mark', shape(team), p.died !== null && 'dead', p.faded && 'faded', id === named && 'named'].filter(Boolean).join(' ');
    return (
      // The list of players does the same with the keyboard.
      <g
        key={id}
        className={classes}
        transform={`translate(${x.toFixed(1)} ${y.toFixed(1)})`}
        data-player={id}
        role="img"
        aria-label={`${about.title}. ${about.state}`}
        onPointerEnter={() => onPoint(id)}
        onPointerLeave={() => onPoint(null)}
        onClick={() => select(toggle(selected, { kind: 'player', id }))}
      >
        {p.died !== null ? <Cross team={shape(team)} letter={letters[id] ?? ''} /> : <Dot team={shape(team)} letter={letters[id] ?? ''} />}
      </g>
    );
  }
}

type Shape = 'one' | 'two';

/** The first team is round and the second is square, so nobody needs to see the colors. */
export function Dot({ team, letter }: { team: Shape; letter: string }) {
  return (
    <>
      {team === 'one' ? <circle className="body" r="11" /> : <rect className="body" x="-10.5" y="-10.5" width="21" height="21" rx="4" />}
      <text className={letter.length > 1 ? 'two-letters' : undefined}>{letter}</text>
    </>
  );
}

function Cross({ team, letter }: { team: Shape; letter: string }) {
  return (
    <>
      {team === 'one' ? <circle className="grave" r="9.5" /> : <rect className="grave" x="-9" y="-9" width="18" height="18" rx="3.5" />}
      <path className="cross-back" d="M-5-5 5 5M5-5-5 5" />
      <path className="cross" d="M-5-5 5 5M5-5-5 5" />
      <text x="15" y="-8">
        {letter}
      </text>
    </>
  );
}

const SPIKE = { planted: 'Spike planted here', defused: 'Spike defused here', exploded: 'Spike exploded here' };

/** Our own sign: a diamond. It gets a check when defused, and rays when it exploded. */
function Spike({ state, at: [x, y] }: { state: keyof typeof SPIKE; at: [number, number] }) {
  return (
    <g className={`spike ${state}`} transform={`translate(${x.toFixed(1)} ${y.toFixed(1)})`} role="img" aria-label={SPIKE[state]}>
      {state === 'exploded' && <path className="rays" d="M0-20V-15M0 20V15M-20 0H-15M20 0H15M-14-14-10.5-10.5M14-14 10.5-10.5M-14 14-10.5 10.5M14 14 10.5 10.5" />}
      <path className="body" d="M0-12 12 0 0 12-12 0Z" />
      {state === 'defused' ? <path className="sign" d="M-4.5 0-1.5 3.5 4.5-3" /> : <circle className="sign" r="2.5" />}
      <title>{SPIKE[state]}</title>
    </g>
  );
}

/** Who killed whom. Not the way of the bullet: the line only joins the two recorded positions. */
function Shot({ kill, view, team }: { kill: Kill; view: View; team: Shape }) {
  if (!kill.pos || !kill.killerPos || !onMap(kill.pos) || !onMap(kill.killerPos)) return null;
  const [x1, y1] = view.at(kill.killerPos);
  const [x2, y2] = view.at(kill.pos);
  return <path className={`shot ${team}`} d={`M${x1.toFixed(1)} ${y1.toFixed(1)}L${x2.toFixed(1)} ${y2.toFixed(1)}`} />;
}

function Tip({ at: [x, y], view, title, state }: { at: [number, number]; view: View; title: string; state: string }) {
  // On the side of the mark where there is room.
  const left = x > view.width / 2;
  const style = { top: Math.min(Math.max(y, 34), view.height - 34), ...(left ? { right: view.width - x + 20 } : { left: x + 20 }) };
  return (
    <div className="tip" style={style} aria-hidden="true">
      <b>{title}</b>
      <span>{state}</span>
    </div>
  );
}
