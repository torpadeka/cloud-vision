import { useCallback, useEffect, useMemo, useState } from 'react';
import { abilityOf } from '../data/abilities';
import type { Cast, Kill, Landings, Match, Round, Spot } from '../data/types';
import { mapName } from '../data/words';
import { Badge, type Icons } from './AbilityIcon';
import { Aim, CastShape, placeSigns } from './CastMark';
import { ConfirmedMark } from './ConfirmedMark';
import { useClock } from './clock';
import { aimOf, describeCast, killId } from './events';
import { confirmedAt, estimateOf, landingOf } from './landing';
import { LandingMark } from './LandingMark';
import { MapBack } from './MapBack';
import { describe } from './say';
import { toggle } from './selection';
import { CAST_SHOWN, type Shown, stateAt } from './state';
import { useCamera } from './useCamera';
import { useStageBox } from './useStageBox';
import type { FlatMap } from './useFlatMap';
import { boundsOf, type View, visible as inPicture } from './view';
import { onMap } from './where';
import { ZoomButtons } from './ZoomButtons';

interface Props {
  match: Match;
  round: Round;
  shown: Shown;
  flat: FlatMap;
  /** IDs of the two teams, circles first. */
  teams: string[];
  letters: Record<string, string>;
  icons: Icons;
  landings: Landings | null | undefined;
  /** The player that is pointed at, here or in the list. */
  pointed: string | null;
  onPoint: (player: string | null) => void;
}

/** The map with everything that is on it at this moment. */
export function Stage({ match, round, shown, flat, teams, letters, icons, landings, pointed, onPoint }: Props) {
  const { box, size } = useStageBox();
  const bounds = useMemo(() => boundsOf(flat.drawing, flat.minimap?.place ?? null, match), [flat, match]);
  const { view, dragging, handlers, reveal, ...zoom } = useCamera(box, bounds, size);

  const { selected, select, event, time, show } = useClock();
  // Going to an event also goes to its place, if the coach looks at another part of the map.
  const places = useMemo(() => (event ? placesOf(event, time, round, landings) : NOWHERE), [event, time, round, landings]);
  useEffect(() => reveal(places), [places, reveal]);
  const [over, setOver] = useState<Cast | null>(null);
  const casts = shown.casts.filter((c) => c.pos && onMap([c.pos[0], c.pos[1]]));
  // A finger that starts a drag on a mark did not ask for its card.
  useEffect(() => {
    if (!dragging) return;
    setOver(null);
    onPoint(null);
  }, [dragging, onPoint]);
  // A sign that disappears under the pointer never says that the pointer left.
  if (over && !casts.includes(over)) setOver(null);
  const card = casts.find((c) => c === over) ?? (pointed ? undefined : casts.find((c) => c.id === event));
  const hasIcon = useCallback((cast: Cast): cast is Cast & { ability: string } => !!cast.ability && icons.has(cast.ability), [icons]);
  const stood = useMemo(
    () => new Map(round.casts.map((c) => [c.id, stateAt(match, round, c.t, null).players.flatMap((p) => (p.died === null && 'pos' in p.where ? [p.where.pos] : []))])),
    [match, round],
  );
  // For the whole round at once, so no sign jumps when another one goes.
  const signs = useMemo(() => {
    const drawn = round.casts.filter((c) => c.pos && onMap([c.pos[0], c.pos[1]]));
    return placeSigns(drawn, (c) => view.at([c.pos![0], c.pos![1]]), (c) => (hasIcon(c) ? 11 : 17), CAST_SHOWN, (c) => (stood.get(c.id) ?? []).map(view.at));
  }, [round, view, hasIcon, stood]);
  const onTop = casts.filter((c) => c !== card).concat(card ?? []);
  const shape = (team: string) => (team === teams[0] ? 'one' : 'two');
  const about = card && describeCast(card, match, landingOf(landings, round, card));
  const estimate = card && estimateOf(card, landingOf(landings, round, card));
  const exact = card && confirmedAt(landingOf(landings, round, card));
  const team = card && shape(match.players.find((p) => p.id === card.player)?.team ?? '');
  const kill = shown.kills.find((k) => killId(round, k) === event);
  const named = pointed ?? (selected?.kind === 'player' ? selected.id : null);
  const visible = shown.players.filter((p) => !p.hidden);
  const label = visible.find((p) => p.player.id === named);
  const isNamed = (id: string) => id === named || id === kill?.killer || id === kill?.victim;
  // Named players and utility lie on top of the others.
  const order = visible.sort((a, b) => Number(isNamed(a.player.id)) - Number(isNamed(b.player.id)));

  return (
    <div
      ref={box}
      className={`stage${view.zoom > 1 ? ' close' : ''}${dragging ? ' dragging' : ''}`}
      role="group"
      aria-label={`Map of ${mapName(match.map)}`}
      aria-description={view.zoom > 1 ? 'The arrow keys move the map' : undefined}
      tabIndex={view.zoom > 1 ? 0 : -1}
      {...handlers}
    >
      <MapBack flat={flat} view={view} />
      <svg className="marks" width={size.width} height={size.height}>
        {about && estimate && <LandingMark estimate={estimate} label={about.landing.label} team={team!} view={view} />}
        {exact && <ConfirmedMark at={exact} team={team!} view={view} />}
        {onTop.map(used)}
        {order.filter((p) => p.died !== null).map(mark)}
        {shown.spike?.pos && <Spike state={shown.spike.state} at={view.at(shown.spike.pos)} />}
        {shown.kills.map((k) => (
          <Shot key={`${k.t} ${k.victim}`} kill={k} view={view} team={shape(match.players.find((p) => p.id === k.killer)?.team ?? '')} />
        ))}
        {order.filter((p) => p.died === null).map(mark)}
      </svg>
      {card?.pos && about && <Tip at={view.at([card.pos[0], card.pos[1]])} view={view} beside={38} clear={estimate ? { at: view.at(estimate.to), radius: estimate.radius * view.scale } : exact ? { at: view.at(exact), radius: MARKED } : undefined} tall={!!exact} {...about} />}
      {!card && label && 'pos' in label.where && <Tip at={view.at(label.where.pos)} view={view} {...describe(label, match, round, flat.drawing?.sites)} />}
      <ZoomButtons {...zoom} />
    </div>
  );

  function used(cast: Cast) {
    if (!cast.pos) return null;
    const [x, y] = view.at([cast.pos[0], cast.pos[1]]);
    const team = shape(match.players.find((p) => p.id === cast.player)?.team ?? '');
    const about = describeCast(cast, match, landingOf(landings, round, cast));
    const [dx, dy] = signs.get(cast.id) ?? [0, 0];
    return (
      // The event list does the same with the keyboard.
      <g
        key={cast.id}
        className={`cast ${team}${cast === card ? ' named' : ''}`}
        transform={`translate(${x.toFixed(1)} ${y.toFixed(1)})`}
        data-cast={cast.id}
        role="img"
        aria-label={`${about.title}. ${about.state}. ${about.landing.label}. ${about.landing.why}`}
        onPointerEnter={() => setOver(cast)}
        onPointerLeave={() => setOver(null)}
        onClick={() => show(cast.t, cast.id)}
      >
        <path className="stem" d={`M0 0L${dx.toFixed(1)} ${dy.toFixed(1)}`} />
        <circle className="foot" r="2.5" />
        <Aim view={aimOf(cast)} />
        <g className="sign" transform={`translate(${dx.toFixed(1)} ${dy.toFixed(1)})`}>
          {hasIcon(cast) ? <Badge ability={cast.ability} team={team} /> : <CastShape type={abilityOf(cast.ability).type} team={team} letter={letters[cast.player] ?? ''} />}
        </g>
      </g>
    );
  }

  function mark(p: Shown['players'][number]) {
    if (p.where.kind === 'none') return null;
    const { id, team } = p.player;
    const [x, y] = view.at(p.where.pos);
    const about = describe(p, match, round, flat.drawing?.sites);
    const classes = ['mark', shape(team), p.died !== null && 'dead', p.faded && 'faded', isNamed(id) && 'named'].filter(Boolean).join(' ');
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

const NOWHERE: Spot[] = [];

/** Where the clicked event happened, and where it hurt someone, while the clock still stands at it. */
function placesOf(event: string, time: number, round: Round, landings: Landings | null | undefined): Spot[] {
  const kill = round.kills.find((k) => killId(round, k) === event && k.t === time);
  const cast = round.casts.find((c) => c.id === event && c.t === time);
  const landing = cast && landingOf(landings, round, cast);
  const spike = event === 'plant' || event === 'defuse' ? round[event] : null;
  const found = [kill?.pos, kill?.killerPos, cast?.pos && ([cast.pos[0], cast.pos[1]] as Spot), spike?.t === time && spike.pos, landing?.label === 'estimated_area' && landing.at, landing && confirmedAt(landing)];
  const known = found.filter((pos): pos is Spot => !!pos && onMap(pos));
  return known.length ? known : NOWHERE;
}

type Shape = 'one' | 'two';

/** The first team is round and the second is square, so nobody needs to see the colors. */
export function Dot({ team, letter }: { team: Shape; letter: string }) {
  return (
    <>
      {team === 'one' ? <circle className="body" r="10" /> : <rect className="body" x="-9.5" y="-9.5" width="19" height="19" rx="3.5" />}
      <text className={letter.length > 1 ? 'two-letters' : undefined}>{letter}</text>
    </>
  );
}

function Cross({ team, letter }: { team: Shape; letter: string }) {
  return (
    <>
      {team === 'one' ? <circle className="grave" r="8.5" /> : <rect className="grave" x="-8" y="-8" width="16" height="16" rx="3" />}
      <path className="cross-back" d="M-4.5-4.5 4.5 4.5M4.5-4.5-4.5 4.5" />
      <path className="cross" d="M-4.5-4.5 4.5 4.5M4.5-4.5-4.5 4.5" />
      <text x="14" y="-7.5">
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

/** Room for the highest card, in pixels. */
const HIGH = 150;
/** Around a confirmed mark, with its label, in pixels. */
const MARKED = 14;

function Tip({ at: [x, y], view, title, state, landing, beside = 18, clear, tall }: { at: [number, number]; view: View; title: string; state: string; landing?: { label: string; why: string }; beside?: number; /** The card must not hide what is here. */ clear?: { at: [number, number]; radius: number }; /** It has a note, so it needs more room to the edge. */ tall?: boolean }) {
  if (!inPicture(view, [x, y])) return null;
  const room = beside + 230;
  const [x2, y2] = clear?.at ?? [x, y];
  const away = x2 > x ? x > room : x2 < x && view.width - x > room;
  // On the side of the mark where there is room.
  const left = away ? x2 > x : x > view.width / 2;
  const side = left ? { right: view.width - x + beside } : { left: x + beside };
  const edge = tall ? HIGH / 2 : 34;
  // Without room on the free side, the card goes above or below.
  const covers = clear && !away && x2 !== x && left === x2 < x;
  const above = covers && y2 - clear.radius > HIGH;
  const style = covers
    ? { ...side, top: above ? y2 - clear.radius - 8 : y2 + clear.radius + 24, transform: above ? 'translateY(-100%)' : 'none' }
    : { ...side, top: Math.min(Math.max(y, edge), view.height - edge) };
  return (
    <div className="tip" style={style} aria-hidden="true">
      <b>{title}</b>
      <span>{state}</span>
      {landing && (
        <p>
          <b>{landing.label}.</b> {landing.why}
        </p>
      )}
    </div>
  );
}
