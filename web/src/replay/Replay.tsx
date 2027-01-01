import { type ReactNode, useCallback, useEffect, useMemo, useState } from 'react';
import type { Match, Round } from '../data/types';
import { count, countdown, HOW, mapName } from '../data/words';
import { RoundStrip } from '../match/RoundStrip';
import { Choice, Message } from '../ui/parts';
import { type At, toList, toMatch, toRound, toRounds } from '../ui/route';
import { useIcons } from './AbilityIcon';
import { useClock } from './clock';
import { Controls, jump } from './Controls';
import { EventList } from './EventList';
import { letters } from './letters';
import { moments, type Site, tell } from './moments';
import { Notes } from './Notes';
import { leaveControl, useKeys, usePlaying } from './playing';
import './replay.css';
import { readList, roundId, splitId } from './roundList';
import { involves } from './selection';
import { Stage } from './Stage';
import { stateAt, type Timer } from './state';
import { Teams } from './Teams';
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
  /** The list this round was opened from, see `readList`. */
  list?: string | null;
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

function Opened({ match, mapFile, round, order, canBuild, tabs, list: asked = null }: Props & { round: Round }) {
  const { pause } = useClock.getState();
  useAddress(match, round, asked);
  useEffect(() => pause, [pause]);
  usePlaying();

  // Until the clock has moved to this round, its time and selection belong to another one.
  const time = useClock((c) => (c.match === match.id && c.round === round.n ? c.time : 0));
  const selected = useClock((c) => (c.match === match.id && c.round === round.n ? c.selected : null));
  const events = useMemo(() => moments(round).filter((m) => involves(selected, m, match, round)), [match, round, selected]);
  useKeys(useCallback((way: 'next' | 'previous') => jump(round, events, way), [round, events]));
  const [pointed, setPointed] = useState<string | null>(null);
  const [panel, setPanel] = useState<'players' | 'events'>('players');
  const flat = useFlatMap(mapFile, match.madeUp);
  const icons = useIcons();
  const teams = useMemo(() => match.teams.map((t) => t.id).sort((a, b) => order.indexOf(a) - order.indexOf(b)), [match, order]);
  const marks = useMemo(() => letters(match.players), [match]);
  const shown = stateAt(match, round, time, selected);
  const sites = flat?.drawing?.sites ?? NO_SITES;
  const latest = shown.latest && tell(shown.latest, match, round, sites);
  const team = (id: string) => match.teams.find((t) => t.id === id);
  const way = neighbors(match, round, asked, { t: time, selected });
  const noPositions = !Object.values(round.positions).some((samples) => samples.length);

  return (
    <div className="replay" onClick={leaveControl}>
      <header>
        <h1>{mapName(match.map)}</h1>
        <p>
          {match.madeUp && 'Made-up match. '}
          <a href={toMatch(match.id)}>All rounds</a>
        </p>
        <p>
          {way.list ? (
            <a href={toList(way.list, { t: time, selected })}>Show {count(way.of, 'round')} together</a>
          ) : (
            <a href={toRounds(match.rounds.map((r) => r.id), { t: time, selected })}>All together</a>
          )}
        </p>
        {tabs && (
          <details className="maps-menu">
            <summary>Other maps</summary>
            {tabs}
          </details>
        )}
      </header>
      <RoundStrip match={match} order={order} open={round.n} selected={selected} list={way.list} />
      <div className="now">
        <p className="timer" role="timer">
          {countdown(shown.timer.seconds)}
        </p>
        <p>{about(shown.timer.phase, round, team(round.winner)?.name)}</p>
        <nav aria-label="Rounds">
          <Step to={way.before} label="Previous round" d="M15 5l-7 7 7 7" />
          <span aria-current="true">
            Round {round.n}{way.list ? `, ${way.at} of ${way.of} in the list` : ` of ${match.rounds.length}`}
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
      </div>
      {flat ? (
        <Stage match={match} round={round} shown={shown} flat={flat} teams={teams} letters={marks} icons={icons} pointed={pointed} onPoint={setPointed} />
      ) : (
        <div className="stage" />
      )}
      {noPositions && (
        <div className="empty">
          <p>This round has no positions.</p>
          {way.after && <a href={way.after}>Go to the next round</a>}
        </div>
      )}
      <Notes map={match.map} flat={flat} icons={icons} canBuild={canBuild}>
        {shown.kills.length > 0 && <p>The line joins killer and victim, it is not the shot.</p>}
      </Notes>
      <div className="side">
        <Choice label="Next to the map" options={PANELS} value={panel} onChange={setPanel} />
        {panel === 'players' ? (
          <Teams match={match} round={round} shown={shown} teams={teams} letters={marks} onPoint={setPointed} />
        ) : (
          <EventList match={match} round={round} time={time} teams={teams} sites={sites} icons={icons} selected={selected} />
        )}
      </div>
      <Controls match={match} round={round} time={time} teams={teams} sites={sites} events={events} />
    </div>
  );
}

/** The rounds before and after this one: of the match, or of the list it was opened from. */
function neighbors(match: Match, round: Round, asked: string | null, { t, selected }: At) {
  const ids = asked ? readList(asked) : [];
  const here = ids.indexOf(roundId(match.id, round.n));
  if (here < 0) {
    const at = match.rounds.indexOf(round);
    const to = (next?: Round) => next && toRound(match.id, next.n, { selected });
    return { list: null, before: to(match.rounds[at - 1]), after: to(match.rounds[at + 1]), at: at + 1, of: match.rounds.length };
  }
  // A list is there to compare the same moment, so the time stays too.
  const to = (id?: string) => id && toRound(splitId(id).match, splitId(id).n, { t, selected, list: asked });
  return { list: asked, before: to(ids[here - 1]), after: to(ids[here + 1]), at: here + 1, of: ids.length };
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
