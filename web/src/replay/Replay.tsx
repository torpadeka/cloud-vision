import { type MouseEvent, type ReactNode, useEffect, useMemo, useState } from 'react';
import { loadLandings } from '../data/load';
import type { Match, Round } from '../data/types';
import { countdown, HOW, mapName } from '../data/words';
import { RoundStrip } from '../match/RoundStrip';
import { useCounts } from '../match/useCounts';
import { NOTICE } from '../ui/notice';
import { Choice, Message } from '../ui/parts';
import { type At, readList, toMatch, toRound, toRounds } from '../ui/route';
import { ThrowDrawer } from '../utility3d/ThrowDrawer';
import { useIcons } from './AbilityIcon';
import { useClock } from './clock';
import { Controls, jump } from './Controls';
import { EventList } from './EventList';
import { letters } from './letters';
import { type Moment, moments, type Site, tell } from './moments';
import './replay.css';
import { involves } from './selection';
import { RoundPlans } from './RoundPlans';
import { SiteMeter } from './SiteMeter';
import { Stage } from './Stage';
import { stateAt, type Timer } from './state';
import { Teams } from './Teams';
import { useAddress } from './useAddress';
import { useFlatMap } from './useFlatMap';
import { usePlaying } from './usePlaying';
import { useSiteChances } from './useSiteChances';

interface Props {
  match: Match;
  /** The name of the map file. A map that was rebuilt has one per version. */
  mapFile: string;
  n: number;
  /** Team IDs in the order of the match list. The first one is blue and round. */
  order: string[];
  /** Without the server, nobody can build a map. */
  canBuild: boolean;
  /** Links to the other maps of the match. */
  tabs?: ReactNode;
  /** The rounds it was opened with, see `readList`, or empty. */
  list: string;
}

export function Replay(props: Props) {
  const round = props.match.rounds.find((r) => r.n === props.n);
  if (round) return <Opened {...props} round={round} />;
  return (
    <Message title={`This match has no round ${props.n}`} action={<a className="go" href={toMatch(props.match.id)}>Show all rounds</a>}>
      It was over after {props.match.rounds.length} rounds.
    </Message>
  );
}

const NO_SITES: Site[] = [];
const PANELS = [{ value: 'players' as const, label: 'Players' }, { value: 'events' as const, label: 'Events' }];

function Opened({ match, mapFile, round, order, canBuild, tabs, list }: Props & { round: Round }) {
  const { pause } = useClock.getState();
  useAddress(match, round, list);
  useEffect(() => pause, [pause]);
  usePlaying();

  // Until the clock has moved to this round, its time and selection belong to another one.
  const time = useClock((c) => (c.match === match.id && c.round === round.n ? c.time : 0));
  const selected = useClock((c) => (c.match === match.id && c.round === round.n ? c.selected : null));
  const inspecting = useClock((c) => c.match === match.id && c.round === round.n ? c.inspecting : null);
  const cast = inspecting && round.casts.find((c) => c.id === inspecting);
  const events = useMemo(() => moments(round).filter((m) => involves(selected, m, match, round)), [match, round, selected]);
  useKeys(round, events);
  const [pointed, setPointed] = useState<string | null>(null);
  const [panel, setPanel] = useState<'players' | 'events'>('players');
  const flat = useFlatMap(mapFile, match.madeUp);
  const icons = useIcons();
  const chances = useSiteChances(match.id);
  const [changes, setChanges] = useState(0);
  const landings = useCounts(match.id, loadLandings, changes);
  const teams = useMemo(() => match.teams.map((t) => t.id).sort((a, b) => order.indexOf(a) - order.indexOf(b)), [match, order]);
  const marks = useMemo(() => letters(match.players), [match]);
  const shown = stateAt(match, round, time, selected);
  const sites = flat?.drawing?.sites ?? NO_SITES;
  const latest = shown.latest && tell(shown.latest, match, round, sites);
  const team = (id: string) => match.teams.find((t) => t.id === id);
  const ids = useMemo(() => readList(list), [list]);
  const way = neighbors(match, round, ids, { t: time, selected, list });
  const pictures = flat?.minimap ? (icons.size ? 'minimap and the ability icons belong' : 'minimap belongs') : icons.size ? 'ability icons belong' : null;
  const noPositions = !Object.values(round.positions).some((samples) => samples.length);

  return (
    <div className="replay" onClick={leaveControl}>
      <header>
        <h1>{mapName(match.map)}</h1>
        <p>
          {match.madeUp && 'Made-up match. '}
          <a href={toMatch(match.id)}>All rounds</a>
        </p>
        {way.inList && (
          <p>
            <a href={toRounds(ids, time, selected)}>Back to the {ids.length} rounds together</a>
          </p>
        )}
        {tabs && (
          <details className="maps-menu">
            <summary>Other maps</summary>
            {tabs}
          </details>
        )}
      </header>
      <RoundStrip match={match} order={order} open={round.n} selected={selected} from={way.inList ? list : undefined} />
      <div className="now">
        <p className="timer" role="timer">
          {countdown(shown.timer.seconds)}
        </p>
        <p>{about(shown.timer.phase, round, team(round.winner)?.name)}</p>
        <nav aria-label="Rounds">
          <Step to={way.before} label="Previous round" d="M15 5l-7 7 7 7" />
          <span aria-current="true">
            {way.inList ? `Round ${round.n}, ${way.at} of ${ids.length} in the list` : `Round ${round.n} of ${match.rounds.length}`}
          </span>
          <Step to={way.after} label="Next round" d="M9 5l7 7-7 7" />
        </nav>
        <p className="alive" aria-label={teams.map((id) => `${shown.alive[id]} alive in ${team(id)?.name}`).join(', ')}>
          {teams.map((id) => shown.alive[id]).join(' v ')}
        </p>
        <p className="latest">
          {latest && (
            <>
              <b>{latest.text}</b>
              {latest.more && <span>{latest.more}</span>}
            </>
          )}
        </p>
        <SiteMeter chances={chances} round={round} time={time} />
      </div>
      {flat ? (
        <Stage match={match} round={round} shown={shown} flat={flat} teams={teams} letters={marks} icons={icons} landings={landings} pointed={pointed} onPoint={setPointed} />
      ) : (
        <div className="stage" />
      )}
      {noPositions && (
        <div className="empty">
          <p>This round has no positions.</p>
          {way.after && <a href={way.after}>Go to the next round</a>}
        </div>
      )}
      <div className="notes">
        {shown.kills.length > 0 && <p>The line joins killer and victim, it is not the shot.</p>}
        <p>Faded: last seen more than 5 s ago.</p>
        {flat && !flat.drawing && !flat.minimap && (
          <p>
            There is no picture of this map yet.{canBuild && <> To make one, run <code>uv run cloudvision build-map {match.map}</code></>}
          </p>
        )}
        {chances === null && !canBuild && <p>The site meter of this match is not on this page.</p>}
        <p>
          Match data by GRID.{pictures && ` The ${pictures} to Riot Games.`} This project is not endorsed by Riot Games.
        </p>
        <details>
          <summary>Riot's notice</summary>
          <p>{NOTICE}</p>
        </details>
      </div>
      {cast && <ThrowDrawer landings={landings} match={match} round={round} mapFile={mapFile} cast={cast} teams={teams} shown={shown} onRemoved={canBuild ? () => setChanges((n) => n + 1) : undefined} />}
      <div className="side">
        <Choice label="Next to the map" options={PANELS} value={panel} onChange={setPanel} />
        {panel === 'players' ? (
          <Teams match={match} round={round} shown={shown} teams={teams} letters={marks} onPoint={setPointed} />
        ) : (
          <EventList match={match} round={round} time={time} teams={teams} sites={sites} icons={icons} landings={landings} selected={selected} />
        )}
        <RoundPlans match={match} round={round} teams={teams} />
      </div>
      <Controls match={match} round={round} time={time} teams={teams} sites={sites} events={events} />
    </div>
  );
}

/** The rounds before and after this one: of the list it was opened with, or of the match. */
function neighbors(match: Match, round: Round, ids: string[], at: At) {
  const here = ids.indexOf(`${match.id}:${round.n}`);
  if (here < 0) {
    const n = match.rounds.indexOf(round);
    const to = (next?: Round) => next && toRound(match.id, next.n, { selected: at.selected });
    return { inList: false, at: n + 1, before: to(match.rounds[n - 1]), after: to(match.rounds[n + 1]) };
  }
  // A list is there to compare the same moment, so the time stays too.
  const to = (id?: string) => id && toRound(id.slice(0, id.lastIndexOf(':')), Number(id.slice(id.lastIndexOf(':') + 1)), at);
  return { inList: true, at: here + 1, before: to(ids[here - 1]), after: to(ids[here + 1]) };
}

function about(phase: Timer['phase'], round: Round, winner = 'Nobody'): string {
  if (phase === 'before') return 'until the barriers drop';
  if (phase === 'over') return `${winner} won: ${HOW[round.endReason].toLowerCase()}`;
  return phase === 'planted' ? 'until the spike explodes' : 'left in the round';
}

function Step({ to, label, d }: { to: string | undefined; label: string; d: string }) {
  const icon = (
    <svg width="24" height="24" viewBox="0 0 24 24" aria-hidden="true">
      <path d={d} />
    </svg>
  );
  return to ? (
    <a href={to} aria-label={label} title={label}>
      {icon}
    </a>
  ) : (
    <span className="off">{icon}</span>
  );
}

/** Space plays and pauses. The arrows move by a second, and with Shift to the next or previous event. Escape clears the filter. */
function useKeys(round: Round, events: Moment[]) {
  useEffect(() => {
    const press = (e: KeyboardEvent) => {
      const { time, playing, play, pause, seek, selected, select } = useClock.getState();
      const target = e.target instanceof Element ? e.target : document.body;
      if (e.defaultPrevented || e.ctrlKey || e.metaKey || e.altKey || target.closest('input:not([type=range]), select, textarea')) return;
      if (e.key === ' ') {
        // The browser already presses a button or opens a menu that was reached with the keyboard.
        if (target.closest('button, summary')) return;
        if (!e.repeat) (playing ? pause : play)();
      } else if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') {
        const way = e.key === 'ArrowRight' ? 1 : -1;
        if (e.shiftKey) jump(round, events, way > 0 ? 'next' : 'previous');
        else seek(time + way);
      } else if (e.key === 'Escape' && useClock.getState().inspecting) useClock.getState().closeThrow();
      else if (e.key === 'Escape' && selected) select(null);
      else return;
      e.preventDefault();
    };
    window.addEventListener('keydown', press);
    return () => window.removeEventListener('keydown', press);
  }, [round, events]);
}

/** After a click with the mouse, the space bar should play and pause again instead of pressing the same button. */
function leaveControl(e: MouseEvent) {
  if (e.detail > 0 && e.target instanceof Element) e.target.closest<HTMLElement>('button, a, input')?.blur();
}
