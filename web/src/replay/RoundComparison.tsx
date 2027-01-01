import { useEffect, useLayoutEffect, useMemo, useState } from 'react';
import { importMatch, LoadError, loadMatch } from '../data/load';
import type { Catalog, Game, Match, Round } from '../data/types';
import { clock, day, mapName } from '../data/words';
import { Choice, MadeUpLabel, Message } from '../ui/parts';
import { parse, TO_MATCHES, toRound, toRounds, writeList } from '../ui/route';
import { SPEEDS, useClock } from './clock';
import { ComparisonStage } from './ComparisonStage';
import { keepAddress } from './useAddress';
import { RIOT_NOTICE } from './MapBack';
import { exists, readSelection, type Selection, writeSelection } from './selection';
import { useFlatMap } from './useFlatMap';
import { usePlaying } from './usePlaying';
import './replay.css';
import './roundComparison.css';

interface Entry {
  match: Match;
  round: Round;
}

type Ready = { mapFile: string; entries: [Entry, ...Entry[]] };
type Result = { step: 'loading' } | { step: 'ready'; data: Ready } | { step: 'failed'; message: string };
const ROUND_ID = /^([a-zA-Z0-9][a-zA-Z0-9-]{0,80}):([1-9][0-9]*)$/;
const MODES = [{ value: 'all' as const, label: 'All together' }, { value: 'one' as const, label: 'One round' }];

/** Rounds that can't be opened are left out. It only fails if none is left, with the first reason. */
async function loadRounds(ids: string[], catalog: Catalog, canImport: boolean, signal: AbortSignal): Promise<Ready> {
  let problem = ids.length ? '' : 'This link has no rounds.';
  const leaveOut = (why: string) => {
    problem ||= why;
    return [];
  };
  const games = new Map(catalog.series.flatMap((series) => series.games.map((game) => [game.id, game] as const)));
  const requests = ids.flatMap((id) => {
    const [, gameId, n] = ROUND_ID.exec(id) ?? [];
    if (!gameId || !n) return leaveOut('This link has an invalid round ID.');
    const game = games.get(gameId);
    if (!game) return leaveOut('A match in this link is missing from the match list.');
    if (game.whyNot) return leaveOut(game.whyNot);
    return [{ game, n: Number(n) }];
  });
  const firstGame = requests[0]?.game;
  if (!firstGame) throw new Error(problem);
  if (requests.some(({ game }) => game.map !== firstGame.map || game.mapFile !== firstGame.mapFile)) {
    throw new Error('Choose rounds played on the same version of one map.');
  }

  // Several rounds of one match share a single request.
  const unique = new Map(requests.map(({ game }) => [game.id, game] as const));
  const opened = await Promise.all([...unique.values()].map(async (game) => [game.id, await openMatch(game).catch((error: unknown) => (error instanceof Error ? error : new Error('A match could not be read. Try again.')))] as const));
  const matches = new Map(opened);
  const [first, ...others] = requests.flatMap(({ game, n }) => {
    const match = matches.get(game.id);
    if (!match || match instanceof Error) return leaveOut(match?.message ?? '');
    const round = match.rounds.find((r) => r.n === n);
    return round ? [{ match, round }] : leaveOut(`Round ${n} is missing from one of the matches.`);
  });
  if (!first) throw new Error(problem);
  return { mapFile: firstGame.mapFile, entries: [first, ...others] };

  async function openMatch(game: Game) {
    try {
      return await loadMatch(game.id);
    } catch (error) {
      if (!(error instanceof LoadError) || error.failure !== 'missing') throw new Error('A match could not be read. Try again.');
      if (!canImport) throw new Error('A match in this link has not been saved with this copy of the app.');
      if (signal.aborted) throw error;
      const job = await importMatch(game.id, () => {}, signal);
      if (job.state !== 'done') throw new Error(job.problem ?? 'A match could not be imported.');
      return loadMatch(game.id);
    }
  }
}

export function RoundComparison({ ids: requested, catalog, canImport }: { ids: string[]; catalog: Catalog; canImport: boolean }) {
  // App keys this page by the list, so changing only the time never reloads the matches.
  const [ids] = useState(requested);
  const [result, setResult] = useState<Result>({ step: 'loading' });
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    const stop = new AbortController();
    loadRounds(ids, catalog, canImport, stop.signal).then(
      (data) => { if (!stop.signal.aborted) setResult({ step: 'ready', data }); },
      (error: unknown) => {
        if (!stop.signal.aborted) setResult({ step: 'failed', message: error instanceof Error ? error.message : 'The rounds could not be opened.' });
      },
    );
    return () => stop.abort();
  }, [ids, catalog, canImport, attempt]);
  if (result.step === 'failed') {
    return (
      <Message title="Could not open these rounds" action={<button className="go" type="button" onClick={() => { setResult({ step: 'loading' }); setAttempt(attempt + 1); }}>Try again</button>}>
        <p>{result.message}</p>
        <a href={TO_MATCHES}>All matches</a>
      </Message>
    );
  }
  if (result.step === 'loading') return <p role="status">Opening the rounds…</p>;
  return <Comparison data={result.data} ids={ids} />;
}

function Comparison({ data: { entries, mapFile }, ids }: { data: Ready; ids: string[] }) {
  const [{ match }] = entries;
  const flat = useFlatMap(mapFile, match.madeUp);
  const [mode, setMode] = useState<'one' | 'all'>('all');
  const [one, setOne] = useState(0);
  const from = Math.min(0, ...entries.map(({ round }) => round.start));
  const to = Math.max(0, ...entries.map(({ round }) => round.end));
  useLayoutEffect(() => {
    const stop = keepAddress((hash) => {
      const route = parse(hash);
      if (route.page !== 'rounds' || JSON.stringify(route.ids) !== JSON.stringify(ids)) return false;
      const time = Number(new URLSearchParams(hash.split('?')[1]).get('t'));
      const selected = route.selected && entries.some((e) => exists(route.selected!, e.match)) ? route.selected : null;
      useClock.getState().compare(from, to, Number.isFinite(time) ? time : 0, selected);
      return true;
    }, ({ time, selected }) => toRounds(ids, time, selected));
    return () => { stop(); useClock.getState().pause(); };
  }, [ids, entries, from, to]);
  usePlaying();

  // Without what was left out, so nobody steps into a round that can't be opened.
  const list = useMemo(() => writeList(entries.map(({ match, round }) => `${match.id}:${round.n}`)), [entries]);
  const shown = useMemo(() => mode === 'all' ? entries : [entries[one] ?? entries[0]], [entries, mode, one]);
  return (
    <section className="round-compare">
      <h1>{entries.length} {entries.length === 1 ? 'round' : 'rounds'} on {mapName(match.map)}</h1>
      {match.madeUp && <MadeUpLabel />}
      {entries.length < ids.length && (
        <p role="status">
          {entries.length} of {ids.length} rounds are shown. {ids.length - entries.length} can't be opened on this computer.
        </p>
      )}
      <div className="compare-options">
        <Choice label="How to show the rounds" options={MODES} value={mode} onChange={setMode} />
        {mode === 'one' && (
          <label>
            Round
            <select value={one} onChange={(e) => setOne(Number(e.target.value))}>
              {entries.map((entry, index) => <option key={entry.round.id} value={index}>{label(entry)}</option>)}
            </select>
          </label>
        )}
        <Who entries={entries} />
      </div>
      <ComparisonControls />
      {flat ? (
        <ComparisonStage flat={flat} entries={shown} list={list} />
      ) : (
        <p role="status">Opening the map…</p>
      )}
      <p className="hint">Circles are attackers. Squares are defenders. Open a dot to watch its round.</p>
      {flat && !flat.drawing && !flat.minimap && <p className="hint">There is no drawing of this map yet. Positions use the recorded map bounds.</p>}
      {flat?.minimap && (
        <>
          <p className="hint">The minimap belongs to Riot Games.</p>
          <details>
            <summary>Riot's notice</summary>
            <p>{RIOT_NOTICE}</p>
          </details>
        </>
      )}
      <RoundLinks entries={shown} list={list} />
    </section>
  );
}

const label = ({ match, round }: Entry) => `Round ${round.n} · ${match.teams.map((team) => team.name).join(' vs ')} · ${day(match.date)}`;

/** One player or one team from all matches of the list. The team in the most rounds comes first. */
function Who({ entries }: { entries: Entry[] }) {
  const selected = useClock((state) => state.selected);
  const teams = useMemo(() => {
    const found = new Map<string, { name: string; rounds: number; players: Map<string, string> }>();
    for (const { match } of entries) {
      for (const { id, name } of match.teams) {
        const team = found.get(id) ?? { name, rounds: 0, players: new Map<string, string>() };
        team.rounds += 1;
        for (const player of match.players) if (player.team === id) team.players.set(player.id, player.name);
        found.set(id, team);
      }
    }
    return [...found].sort(([, a], [, b]) => b.rounds - a.rounds);
  }, [entries]);
  const value = (kind: Selection['kind'], id: string) => writeSelection({ kind, id });
  return (
    <label>
      Show
      <select value={selected ? writeSelection(selected) : ''} onChange={(e) => useClock.getState().select(readSelection(e.target.value && decodeURIComponent(e.target.value)))}>
        <option value="">Everyone</option>
        {teams.map(([id, team]) => (
          <optgroup key={id} label={team.name}>
            <option value={value('team', id)}>All of {team.name}</option>
            {[...team.players].map(([player, name]) => <option key={player} value={value('player', player)}>{name}</option>)}
          </optgroup>
        ))}
      </select>
    </label>
  );
}

function RoundLinks({ entries, list }: { entries: Entry[]; list: string }) {
  const time = useClock((state) => state.time);
  const selected = useClock((state) => state.selected);
  return (
    <details className="note" open={entries.length === 1 || undefined}>
      <summary>{entries.length === 1 ? 'Watch this round' : 'Watch a round'}</summary>
      <ul>
        {entries.map((entry) => (
          <li key={entry.round.id}>
            <a href={toRound(entry.match.id, entry.round.n, { t: Math.min(time, entry.round.end), selected, list })}>{label(entry)}</a>
          </li>
        ))}
      </ul>
    </details>
  );
}

function ComparisonControls() {
  const { from, to, time, playing, speed, play, pause, seek, setSpeed } = useClock();
  const stamp = clock(Math.abs(time));
  return (
    <div className="compare-controls" role="group" aria-label="Playback">
      <button type="button" className="go" onClick={playing ? pause : play}>{playing ? 'Pause' : 'Play'}</button>
      <label>
        Time from the barriers dropping
        <input
          type="range" min={from} max={to} step="any" value={time}
          aria-valuetext={time < 0 ? `${stamp} before the barriers drop` : `${stamp} after the barriers drop`}
          onChange={(e) => seek(e.target.valueAsNumber)}
        />
      </label>
      <span>{time < 0 ? '−' : ''}{stamp}</span>
      <label>
        Speed
        <select value={speed} onChange={(e) => setSpeed(SPEEDS.find((value) => value === Number(e.target.value)) ?? 1)}>
          {SPEEDS.map((value) => <option key={value} value={value}>{value}x</option>)}
        </select>
      </label>
    </div>
  );
}
