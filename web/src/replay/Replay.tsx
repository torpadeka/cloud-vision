import { type MouseEvent, type ReactNode, useEffect, useMemo, useState } from 'react';
import type { Match, Round } from '../data/types';
import { countdown, HOW, mapName } from '../data/words';
import { RoundStrip } from '../match/RoundStrip';
import { Message } from '../ui/parts';
import { toMatch, toRound } from '../ui/route';
import { useClock } from './clock';
import { Controls, jump } from './Controls';
import { letters } from './letters';
import { type Moment, moments, type Site, tell } from './moments';
import './replay.css';
import { involves } from './selection';
import { Stage } from './Stage';
import { stateAt, type Timer } from './state';
import { Sign, Teams } from './Teams';
import { useAddress } from './useAddress';
import { useFlatMap } from './useFlatMap';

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

/** Riot's own words, with our name in them. */
const NOTICE =
  "CloudVision isn't endorsed by Riot Games and doesn't reflect the views or opinions of Riot Games or anyone officially involved in producing or managing Riot Games properties. " +
  'Riot Games, and all associated properties are trademarks or registered trademarks of Riot Games, Inc.';

function Opened({ match, mapFile, round, order, canBuild, tabs }: Props & { round: Round }) {
  const { pause } = useClock.getState();
  useAddress(match, round);
  useEffect(() => pause, [pause]);
  usePlaying();

  // Until the clock has moved to this round, its time and selection belong to another one.
  const time = useClock((c) => (c.match === match.id && c.round === round.n ? c.time : 0));
  const selected = useClock((c) => (c.match === match.id && c.round === round.n ? c.selected : null));
  const events = useMemo(() => moments(round).filter((m) => involves(selected, m, match, round)), [match, round, selected]);
  useKeys(events);
  const [pointed, setPointed] = useState<string | null>(null);
  const flat = useFlatMap(mapFile, match.madeUp);
  const teams = useMemo(() => match.teams.map((t) => t.id).sort((a, b) => order.indexOf(a) - order.indexOf(b)), [match, order]);
  const marks = useMemo(() => letters(match.players), [match]);
  const shown = stateAt(match, round, time, selected);
  const sites = flat?.drawing?.sites ?? NO_SITES;
  const latest = shown.latest && tell(shown.latest, match, round, sites);
  const team = (id: string) => match.teams.find((t) => t.id === id);
  const at = match.rounds.indexOf(round);
  const [before, after] = [match.rounds[at - 1], match.rounds[at + 1]];
  const noPositions = !Object.values(round.positions).some((samples) => samples.length);

  return (
    <div className="replay" onClick={leaveControl}>
      <header>
        <h1>
          {teams.map((id, n) => (
            <span key={id}>
              <Sign shape={n ? 'two' : 'one'} />
              {team(id)?.name} <b>{team(id)?.score}</b>
            </span>
          ))}
        </h1>
        <p>
          {match.madeUp && (tabs ? 'Made-up match. ' : 'Made-up match on ')}
          {!tabs && `${mapName(match.map)}. `}
          <a href={toMatch(match.id)}>All rounds</a>
        </p>
        {tabs && (
          <details className="maps-menu">
            <summary>{mapName(match.map)}</summary>
            {tabs}
          </details>
        )}
      </header>
      <RoundStrip match={match} order={order} open={round.n} selected={selected} />
      <div className="now">
        <p className="timer" role="timer">
          {countdown(shown.timer.seconds)}
        </p>
        <p>{about(shown.timer.phase, round, team(round.winner)?.name)}</p>
        <nav aria-label="Rounds">
          <Step to={before && toRound(match.id, before.n, { selected })} label="Previous round" d="M15 5l-7 7 7 7" />
          <span aria-current="true">
            Round {round.n} of {match.rounds.length}
          </span>
          <Step to={after && toRound(match.id, after.n, { selected })} label="Next round" d="M9 5l7 7-7 7" />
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
      </div>
      {flat ? (
        <Stage match={match} round={round} shown={shown} flat={flat} teams={teams} letters={marks} pointed={pointed} onPoint={setPointed} />
      ) : (
        <div className="stage" />
      )}
      {noPositions && (
        <div className="empty">
          <p>This round has no positions.</p>
          {after && <a href={toRound(match.id, after.n, { selected })}>Go to the next round</a>}
        </div>
      )}
      <div className="notes">
        <p>Faded: last seen more than 5 s ago. A line between two players joins killer and victim, it is not the shot.</p>
        {flat && !flat.drawing && !flat.minimap && (
          <p>
            There is no picture of this map yet.{canBuild && <> To make one, run <code>uv run cloudvision build-map {match.map}</code></>}
          </p>
        )}
        <p>
          Match data by GRID.{flat?.minimap && ' The minimap belongs to Riot Games.'} This project is not endorsed by Riot Games.
        </p>
        {flat?.minimap && (
          <details>
            <summary>Riot's notice</summary>
            <p>{NOTICE}</p>
          </details>
        )}
      </div>
      <Teams match={match} round={round} shown={shown} teams={teams} letters={marks} onPoint={setPointed} />
      <Controls match={match} round={round} time={time} teams={teams} sites={sites} events={events} />
    </div>
  );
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

/** Moves the clock while it plays. Nothing plays before the coach asks for it. */
function usePlaying() {
  const playing = useClock((c) => c.playing);
  useEffect(() => {
    if (!playing) return;
    let last = performance.now();
    let next = requestAnimationFrame(function step(now) {
      useClock.getState().tick(Math.max(0, now - last) / 1000);
      last = now;
      next = requestAnimationFrame(step);
    });
    return () => cancelAnimationFrame(next);
  }, [playing]);
}

/** Space plays and pauses. The arrows move by a second, and with Shift to the next or previous event. Escape clears the filter. */
function useKeys(events: Moment[]) {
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
        if (e.shiftKey) jump(events, way > 0 ? 'next' : 'previous');
        else seek(time + way);
      } else if (e.key === 'Escape' && selected) select(null);
      else return;
      e.preventDefault();
    };
    window.addEventListener('keydown', press);
    return () => window.removeEventListener('keydown', press);
  }, [events]);
}

/** After a click with the mouse, the space bar should play and pause again instead of pressing the same button. */
function leaveControl(e: MouseEvent) {
  if (e.detail > 0 && e.target instanceof Element) e.target.closest<HTMLElement>('button, a, input')?.blur();
}
