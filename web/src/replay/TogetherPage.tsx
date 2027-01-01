import { memo, useCallback, useEffect, useMemo, useState } from 'react';
import type { Catalog, Status } from '../data/types';
import { useMatches } from '../data/useMatches';
import { count, countdown, day, HOW, mapName } from '../data/words';
import { Choice, Message, ProgressBar } from '../ui/parts';
import { TO_MATCHES, toMatch, toRound } from '../ui/route';
import { useClock } from './clock';
import { Playback } from './Controls';
import { Notes } from './Notes';
import { leaveControl, useKeys, usePlaying } from './playing';
import './replay.css';
import { readList, splitId, writeList } from './roundList';
import { type Selection, toggle } from './selection';
import { ROUND } from './state';
import { Sign } from './Teams';
import { type Entry, type Groups, groupsOf, pick, type Picked, sharedTeams, togetherAt } from './together';
import { TogetherStage } from './TogetherStage';
import './together.css';
import { useListAddress } from './useAddress';
import { useFlatMap } from './useFlatMap';

interface Props {
  /** See `readList`. */
  list: string;
  catalog: Catalog;
  status: Status | null;
  onImported: () => void;
}

/** Many rounds of one map on top of each other, at the same moment. */
export function TogetherPage({ list, catalog, status, onImported }: Props) {
  const ids = useMemo(() => readList(list), [list]);
  const picked = useMemo(() => pick(ids, catalog), [ids, catalog]);
  const { done, matches } = useMatches(picked.games.map((g) => g.game.id), !!status, onImported);
  const entries = useMemo(
    () =>
      ids.flatMap((id): Entry[] => {
        const { match: wanted, n } = splitId(id);
        const match = matches?.find((m) => m.id === wanted);
        const round = match?.rounds.find((r) => r.n === n);
        return match && round ? [{ match, round }] : [];
      }),
    [ids, matches],
  );

  const first = picked.games[0];
  if (first && !matches)
    return (
      <Message title={`Opening ${count(ids.length, 'round')}`}>
        <p>Matches that were never opened before take a few seconds each.</p>
        <ProgressBar share={done / picked.games.length} label="Opening the matches" />
      </Message>
    );
  const [start] = entries;
  if (!first || !start)
    return (
      <Message title="These rounds can't be opened" action={<a className="go" href={TO_MATCHES}>Show all matches</a>}>
        The link may be old or cut, or the match data is missing on this computer.
      </Message>
    );
  return <Opened list={list} ids={ids} entries={entries} start={start} picked={picked} mapFile={first.game.mapFile} canBuild={!!status} />;
}

const PANELS = [{ value: 'rounds' as const, label: 'Rounds' }, { value: 'players' as const, label: 'Players' }];

function Opened({ list, ids, entries, start, picked, mapFile, canBuild }: { list: string; ids: string[]; entries: Entry[]; /** The first one. */ start: Entry; picked: Picked; mapFile: string; canBuild: boolean }) {
  const { pause } = useClock.getState();
  useListAddress(list, entries);
  useEffect(() => pause, [pause]);
  usePlaying();
  useKeys();

  // Until the clock has moved to this list, its time and selection belong to something else.
  const time = useClock((c) => (c.list === list ? c.time : 0));
  const selected = useClock((c) => (c.list === list ? c.selected : null));
  const [pointed, setPointed] = useState<string | null>(null);
  const [panel, setPanel] = useState<'rounds' | 'players'>('rounds');
  const matches = useMemo(() => [...new Set(entries.map((e) => e.match))], [entries]);
  const colors = useMemo(() => groupsOf(sharedTeams(picked.games.filter((g) => matches.some((m) => m.id === g.game.id)).map((g) => g.series))), [picked, matches]);
  const flat = useFlatMap(mapFile, matches.every((m) => m.madeUp));
  const { dots, going } = togetherAt(entries, time, selected);
  // A round that was just decided has nobody left to bring out, so the others must not stay dimmed.
  const lit = dots.some((d) => d.entry.round.id === pointed) ? pointed : null;
  const playing = useClock((c) => c.playing);
  // One by one skips what is left out here, or the coach would get stuck on a round that can't be opened.
  const usable = useMemo(() => (entries.length === ids.length ? list : writeList(entries.map((e) => e.round.id))), [list, ids, entries]);
  const open = useCallback(({ match, round }: Entry, t: number) => toRound(match.id, round.n, { t, selected, list: usable }), [selected, usable]);
  // While it plays, the links follow once a second. Writing them for every frame is slow with many rounds.
  const steady = playing ? Math.floor(time) : time;
  const only = matches.length === 1 ? matches[0] : undefined;
  const timer = timerOf(time);

  return (
    <div className="replay together" onClick={leaveControl}>
      <header>
        <h1>{mapName(start.match.map)}</h1>
        <p>
          {matches.some((m) => m.madeUp) && (only ? 'Made-up match. ' : 'Made-up matches. ')}
          {only ? `${only.teams.map((t) => t.name).join(' vs ')}, ${day(only.date)}` : `From ${matches.length} matches`}
        </p>
        {only && (
          <p>
            <a href={toMatch(only.id)}>All rounds</a>
          </p>
        )}
      </header>
      <div className="now">
        <p className="timer" role="timer">
          {countdown(timer.seconds)}
        </p>
        <p>{timer.about}</p>
        <p className="alive">{count(entries.length, 'round')} together</p>
        <p>{going.length === entries.length ? 'None is decided yet.' : `${entries.length - going.length} already decided, so not on the map.`}</p>
        <a className="go" href={open(start, steady)}>
          One by one
        </a>
      </div>
      {flat ? (
        <TogetherStage match={start.match} dots={dots} flat={flat} colors={colors} several={!only} pointed={lit} onPoint={setPointed} onOpen={(entry) => (window.location.hash = open(entry, time))} />
      ) : (
        <div className="stage" />
      )}
      <Notes map={start.match.map} flat={flat} canBuild={canBuild}>
        <LeftOut asked={ids.length} shown={entries.length} otherMap={picked.otherMap} />
        <p>Click a player to open their round at this moment.</p>
      </Notes>
      <div className="side">
        <Choice label="Next to the map" options={PANELS} value={panel} onChange={setPanel} />
        {panel === 'rounds' ? (
          <Rounds entries={entries} time={steady} several={!only} pointed={pointed} onPoint={setPointed} open={open} />
        ) : (
          <Filter entries={entries} colors={colors} selected={selected} />
        )}
      </div>
      <Playback label="Time in the rounds" time={time} says={`${countdown(timer.seconds)} ${timer.about}`} />
    </div>
  );
}

/** The rounds share the time since the barriers dropped. Their own timers differ once a spike is planted. */
function timerOf(t: number): { seconds: number; about: string } {
  if (t < 0) return { seconds: -t, about: 'until the barriers drop' };
  if (t > ROUND) return { seconds: 0, about: `${Math.floor(t)} s after the barriers dropped. The spike is planted in the rounds still shown.` };
  return { seconds: ROUND - t, about: `${Math.floor(t)} s after the barriers dropped. After a plant, a round's own timer differs.` };
}

/** Nothing is left out in silence, because a habit is only as good as its count. */
function LeftOut({ asked, shown, otherMap }: { asked: number; shown: number; otherMap: number }) {
  if (asked === shown) return null;
  const closed = asked - shown - otherMap;
  const why = [otherMap && `${otherMap} on another map or an older version of it`, closed && `${closed} that can't be opened here`].filter(Boolean).join(', ');
  return (
    <p role="status">
      <b>
        {shown} of {asked} rounds are shown.
      </b>{' '}
      Left out: {why}.
    </p>
  );
}

interface RoundsProps {
  entries: Entry[];
  time: number;
  several: boolean;
  pointed: string | null;
  onPoint: (round: string | null) => void;
  open: (entry: Entry, t: number) => string;
}

/** Every round of the list. This is also the way to open one with the keyboard. */
const Rounds = memo(function Rounds({ entries, time, several, pointed, onPoint, open }: RoundsProps) {
  return (
    <ol className="events rounds" aria-label="Rounds in the list">
      {entries.map((entry) => {
        const { match, round } = entry;
        const winner = match.teams.find((t) => t.id === round.winner)?.name ?? 'Nobody';
        return (
          <li key={round.id}>
            <a
              href={open(entry, time)}
              className={[round.id === pointed && 'named', time > round.decided && 'over'].filter(Boolean).join(' ') || undefined}
              onPointerEnter={() => onPoint(round.id)}
              onPointerLeave={() => onPoint(null)}
              onFocus={() => onPoint(round.id)}
              onBlur={() => onPoint(null)}
            >
              <b>Round {round.n}</b>
              <small>
                {winner} won: {HOW[round.endReason].toLowerCase()}
              </small>
              {several && (
                <small>
                  {match.teams.map((t) => t.name).join(' vs ')}, {day(match.date)}
                </small>
              )}
            </a>
          </li>
        );
      })}
    </ol>
  );
});

/** Which color is who, and the filter. Opponents from different matches have no list, because nobody of them is in every round. */
function Filter({ entries, colors, selected }: { entries: Entry[]; colors: Groups; selected: Selection | null }) {
  const { select } = useClock.getState();
  const only = (kind: Selection['kind'], id: string) => selected?.kind === kind && selected.id === id;
  return (
    <div className="teams">
      <button type="button" className="everyone" aria-pressed={!selected} onClick={() => select(null)}>
        Everyone
      </button>
      {colors.groups.map(({ team, name }, n) => {
        const sign = <Sign shape={n ? 'two' : 'one'} />;
        if (team === null)
          return (
            <section key={name} aria-label={name}>
              <h2 className="no-filter">
                {sign} <span className="name">{name}</span>
              </h2>
            </section>
          );
        const players = new Map(entries.flatMap((e) => e.match.players.filter((p) => p.team === team).map((p) => [p.id, p.name] as const)));
        return (
          <section key={team} aria-label={name}>
            <h2>
              <button type="button" aria-pressed={only('team', team)} onClick={() => select(toggle(selected, { kind: 'team', id: team }))}>
                {sign} <span className="name">{name}</span>
              </button>
            </h2>
            <ul>
              {[...players].map(([id, player]) => (
                <li key={id}>
                  <button type="button" aria-pressed={only('player', id)} onClick={() => select(toggle(selected, { kind: 'player', id }))}>
                    <span className="name">{player}</span>
                  </button>
                </li>
              ))}
            </ul>
          </section>
        );
      })}
    </div>
  );
}
