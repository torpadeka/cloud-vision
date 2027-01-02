import { type ReactNode, useMemo, useRef, useState } from 'react';
import { abilityOf } from '../data/abilities';
import type { Catalog, Game, Lineups, LineupSpot, RepeatedAbility, Series, Side } from '../data/types';
import { count, day, mapName } from '../data/words';
import { MapTabs } from '../match/MapTabs';
import { letters } from '../replay/letters';
import { RIOT_NOTICE } from '../replay/MapBack';
import { useFlatMap } from '../replay/useFlatMap';
import { Choice, MadeUpLabel, Message, ProgressBar } from '../ui/parts';
import { replaceAddress, TO_MATCHES, toLineups, toMatch, toRound, toRounds, toScouting } from '../ui/route';
import { writeAsked as writeReport } from '../report/asked';
import { type Asked, gamesOf, type Played, readAsked, usualGames, writeAsked } from './asked';
import { ConfirmLanding, type Draft } from './ConfirmLanding';
import { LineupMap } from './LineupMap';
import { PlanSigns } from './PlanSigns';
import { useLineups } from './useLineups';
import { GROUPS, keyOf, placeOf, whenOf } from './words';
import './lineups.css';

interface Props {
  id: string;
  /** What is chosen, see `readAsked`. */
  query: string;
  catalog: Catalog;
  canImport: boolean;
  onImported: () => void;
}

const SIDES = [{ value: 'attack' as const, label: 'On attack' }, { value: 'defense' as const, label: 'On defense' }];

/** Which throws a team repeats over several games, so a coach knows what to prepare for. */
export function LineupsPage({ id, query, catalog, canImport, onImported }: Props) {
  const series = catalog.series.find((s) => s.games.some((g) => g.id === id));
  const game = series?.games.find((g) => g.id === id);
  const toAll = <a className="go" href={TO_MATCHES}>Show all matches</a>;
  if (!series || !game) return <Message title="This match is not in the list" action={toAll}>The link may be old, or its match data is missing on this computer.</Message>;
  if (game.whyNot || !series.teams.some((t) => t.id)) return <Message title="No lineups for this match" action={toAll}>{game.whyNot ?? 'The data does not say which teams played.'}</Message>;
  return <Opened series={series} game={game} query={query} catalog={catalog} canImport={canImport} onImported={onImported} />;
}

function Opened({ series, game, query, catalog, canImport, onImported }: Omit<Props, 'id'> & { series: Series; game: Game }) {
  const asked = useMemo(() => readAsked(query), [query]);
  const change = (part: Partial<Asked>) => replaceAddress(toLineups(game.id, writeAsked({ ...asked, ...part })));
  const team = series.teams.find((t) => t.id === asked.team) ?? series.teams[0]!;
  const all = useMemo(() => gamesOf(catalog, team.id, game.mapFile, canImport), [catalog, team.id, game.mapFile, canImport]);
  const usual = useMemo(() => usualGames(all, game.id), [all, game.id]);
  const chosen = all.filter((played) => (asked.games ?? usual).includes(played.game.id));
  const { state, last, tryAgain, recount } = useLineups(team.id, chosen, canImport, onImported);
  const enough = chosen.length >= 2;
  // A choice of other games keeps the board on screen, so the map doesn't flash.
  const shown = state.step === 'ready' ? state : state.step === 'counting' ? last : null;
  return (
    <div className="lineups">
      <header>
        <div>
          <h1>{team.name} on {mapName(game.map)}</h1>
          {series.madeUp && <MadeUpLabel />}
        </div>
        <Games all={all} chosen={chosen} usual={usual} team={team.id} onChoose={(games) => change({ games, spot: undefined })} />
        <div className="lineup-switches">
          {/* Another team has other players and games. Only the side stays. */}
          <Choice label="Team" options={series.teams.map((t) => ({ value: t.id, label: t.name }))} value={team.id} onChange={(id) => replaceAddress(toLineups(game.id, writeAsked({ team: id, side: asked.side })))} />
          {series.games.length > 1 && <MapTabs series={series} open={game.id} canImport={canImport} to={(id) => toLineups(id, writeAsked({ team: team.id, side: asked.side }))} />}
          <a className="to-report" href={toScouting(writeReport({ team: team.id, map: game.mapFile, side: asked.side, games: chosen.length >= 2 ? chosen.map((played) => played.game.id) : undefined }))}>Scouting report of these games</a>
        </div>
      </header>

      {!enough && (
        <Message
          title="Lineups need at least 2 games"
          action={all.length >= 2 ? <button type="button" className="go" onClick={() => change({ games: undefined })}>Use {count(usual.length, 'game')}</button> : <a className="go" href={toMatch(game.id)}>See the utility of this match</a>}
        >
          {all.length >= 2 ? 'Choose more games to see what the team repeats.' : `${team.name} has only one game on ${mapName(game.map)} here.`}
        </Message>
      )}
      {enough && state.step === 'counting' && !shown && <p role="status" className="hint">Comparing throws from {count(chosen.length, 'game')}…</p>}
      {enough && state.step === 'importing' && (
        <Message title={`Reading ${count(state.games, 'game')} for the first time`}>
          <p>Next time they open right away.</p>
          <ProgressBar share={state.progress} label="Importing the games" />
        </Message>
      )}
      {enough && state.step === 'failed' && (
        <Message title="The lineups could not be opened" action={<button type="button" className="go" onClick={tryAgain}>Try again</button>}>{state.problem}</Message>
      )}
      {enough && shown && (
        <div aria-busy={shown !== state}>
          {!!shown.failed.length && (
            <p className="note" role="status">
              {count(shown.failed.length, 'game')} could not be read, so the counts use the other {shown.lineups.games.length}. {shown.failed[0]?.why}{' '}
              <button type="button" className="link" onClick={tryAgain}>Try again</button>
            </p>
          )}
          <Board lineups={shown.lineups} game={game} madeUp={series.madeUp} all={all} asked={asked} shape={series.teams.indexOf(team) ? 'two' : 'one'} onChange={change} canImport={canImport} reload={recount} />
        </div>
      )}
    </div>
  );
}

export const rival = ({ series }: Played, team: string) => series.teams.find((t) => t.id !== team)?.name ?? 'an unknown team';

/** The team's own rounds come first. */
function scoreOf({ series, game }: Played, team: string): string {
  if (!game.score) return '';
  return (series.teams[0]?.id === team ? game.score : [...game.score].reverse()).join(':');
}

interface GamesProps {
  all: Played[];
  chosen: Played[];
  usual: string[];
  team: string;
  /** Who played for the team, by game ID. Only known for games that were read. */
  players?: Record<string, string>;
  onChoose: (games: string[] | undefined) => void;
}

export function Games({ all, chosen, usual, team, players = {}, onChoose }: GamesProps) {
  const ids = chosen.map(({ game }) => game.id);
  const toggle = (id: string) => {
    // The address needs at least one game, because none means the usual ones.
    const next = ids.includes(id) ? ids.filter((i) => i !== id) : [...ids, id];
    if (next.length) onChoose(next.length === usual.length && usual.every((i) => next.includes(i)) ? undefined : next);
  };
  return (
    <details className="lineup-games">
      <summary>{chosen.length} of {count(all.length, 'game')}</summary>
      <fieldset>
        <legend>Games to count</legend>
        {all.map((played) => (
          <label key={played.game.id}>
            <input type="checkbox" checked={ids.includes(played.game.id)} disabled={ids.length === 1 && ids.includes(played.game.id)} onChange={() => toggle(played.game.id)} />
            <span>{day(played.series.date)}, {rival(played, team)}</span> <b>{scoreOf(played, team)}</b>{' '}
            {players[played.game.id] && <small>{players[played.game.id]}</small>}
          </label>
        ))}
        <p className="hint">Every count on this page uses only these games.</p>
      </fieldset>
    </details>
  );
}

interface BoardProps {
  lineups: Lineups;
  game: Game;
  madeUp: boolean;
  all: Played[];
  asked: Asked;
  shape: 'one' | 'two';
  onChange: (part: Partial<Asked>) => void;
  canImport: boolean;
  /** Counts the same games again. */
  reload: () => void;
}

function Board({ lineups, game, madeUp, all, asked, shape, onChange, canImport, reload }: BoardProps) {
  const flat = useFlatMap(game.mapFile, madeUp);
  const board = useRef<HTMLDivElement>(null);
  const side = asked.side ?? 'defense';
  const onSide = lineups.abilities.filter((a) => a.side === side);
  const shown = onSide.filter((a) => (!asked.player || a.player === asked.player) && (!asked.ability || a.ability === asked.ability));
  const open = shown.find((a) => keyOf(a) === asked.open) ?? shown.find((a) => a.spots.length) ?? shown[0];
  const number = Math.min(asked.spot ?? 1, open?.spots.length || 1);
  const nameOf = (player: string) => lineups.players[player] ?? 'Someone';
  const badge = useMemo(() => {
    const users = new Map(lineups.abilities.map((a) => [`${a.player} ${a.agent}`, { id: `${a.player} ${a.agent}`, name: '', team: '', agent: a.agent }]));
    const found = letters([...users.values()]);
    return (a: RepeatedAbility) => <Badge letter={found[`${a.player} ${a.agent}`] ?? '?'} side={a.side} shape={shape} />;
  }, [lineups, shape]);
  const other: Side = side === 'attack' ? 'defense' : 'attack';
  const spot = open?.spots[number - 1];
  // Two spots can share a stance, and other games can give a number to another spot.
  const spotKey = open && spot ? JSON.stringify([lineups.team, side, keyOf(open), number, spot.stance]) : '';
  const [draft, setDraft] = useState<Draft | null>(null);
  if (draft && (draft.key !== spotKey || (draft.sentFrom && draft.sentFrom !== lineups))) setDraft(null);
  const marking = draft?.key === spotKey ? draft : null;
  // The map, not the whole board: on a phone the list comes first, and the map would stay out of view.
  const toMap = () => {
    const stage = board.current?.querySelector<HTMLElement>('.stage');
    stage?.scrollIntoView?.({ block: 'nearest' });
    stage?.focus({ preventScroll: true });
  };
  return (
    <>
      <div ref={board} className="lineup-board">
        <div className="lineup-panel">
          <Choice label="Side" options={SIDES} value={side} onChange={(value) => onChange({ side: value, open: undefined, spot: undefined })} />
          <div className="lineup-filters">
            <Filter label="Player" every="All players" value={asked.player} options={[...new Set(onSide.map((a) => a.player))].map((p) => [p, nameOf(p)])} onChange={(player) => onChange({ player, open: undefined, spot: undefined })} />
            <Filter label="Ability" every="All abilities" value={asked.ability} options={[...new Set(onSide.map((a) => a.ability))].map((a) => [a, abilityOf(a).name])} onChange={(ability) => onChange({ ability, open: undefined, spot: undefined })} />
          </div>
          {!shown.length && (
            <p className="hint">
              {asked.player || asked.ability ? 'Nobody used this on this side. ' : `No utility on ${side}. `}
              {(asked.player || asked.ability) && <button type="button" className="link" onClick={() => onChange({ player: undefined, ability: undefined })}>Clear the filters</button>}
            </p>
          )}
          {!!shown.length && !shown.some((a) => a.spots.length) && (
            <p className="hint">
              Nothing repeated here. <button type="button" className="link" onClick={() => onChange({ side: other, open: undefined, spot: undefined })}>Look at the other side</button>
            </p>
          )}
          {GROUPS.map(({ label, title }) => {
            const rows = shown.filter((a) => a.label === label);
            if (!rows.length) return null;
            return (
              <section key={title} aria-label={title}>
                <h2>{title}</h2>
                {rows.map((a) => (
                  <button key={keyOf(a)} type="button" aria-pressed={a === open} onClick={() => onChange({ open: keyOf(a), spot: undefined })}>
                    {badge(a)}
                    <span><b>{abilityOf(a.ability).name}</b> {nameOf(a.player)}</span>{' '}
                    <span>{a.repeated.length} of {a.used.length}</span>
                  </button>
                ))}
              </section>
            );
          })}
          <p className="hint">The numbers are rounds: from a repeated spot, out of all rounds where the player used it.</p>
        </div>

        {flat ? <LineupMap map={game.map} flat={flat} ability={open} chosen={number} shape={shape} onChoose={(spot) => onChange({ open: open && keyOf(open), spot })}
          marking={marking && { at: marking.at, onMark: (at) => setDraft((now) => now && !now.sending ? { ...now, at } : now) }} /> : <p role="status">Opening the map…</p>}

        <div className="lineup-panel">
          {open && <Spots key={`${side} ${keyOf(open)}`} ability={open} player={nameOf(open.player)} number={number} rounds={lineups.rounds[side]} all={all} team={lineups.team} onChoose={(spot) => onChange({ open: keyOf(open), spot })}
            lands={spot && <ConfirmLanding key={spotKey} id={spotKey} spot={spot} ability={open.ability} mapFile={game.mapFile} canChange={canImport} draft={marking} setDraft={setDraft} lineups={lineups} onStart={toMap} onChanged={reload} />} />}
        </div>
      </div>

      <div className="lineup-notes">
        {lineups.confirmedProblem && <p role="alert">{lineups.confirmedProblem}</p>}
        <p className="hint">
          A mark is where the player stood, and a dashed line shows where they aimed. The data doesn't record where anything landed, and a landing is only shown if somebody marked it in a custom game.
          {!lineups.hasPlaces && ' Places have no names until the map is built.'}
        </p>
        {flat?.minimap && (
          <details>
            <summary>The minimap belongs to Riot Games</summary>
            <p>{RIOT_NOTICE}</p>
          </details>
        )}
      </div>
      <PlanSigns
        lineups={lineups} game={game.id} ownChoice={!!asked.games} side={side} map={game.map} nameOf={nameOf}
        onShow={(ability, spot) => {
          // The filters could hide it.
          onChange({ side, player: undefined, ability: undefined, open: keyOf(ability), spot });
          toMap();
        }}
      />
      <Table abilities={shown} nameOf={nameOf} total={lineups.rounds[side].length} side={side} />
    </>
  );
}

function Badge({ letter, side, shape }: { letter: string; side: Side; shape: 'one' | 'two' }) {
  return (
    <svg className={`spot ${shape}`} width="24" height="24" viewBox="-12 -12 24 24" aria-hidden="true">
      {side === 'attack' ? <circle r="11" /> : <rect x="-11" y="-11" width="22" height="22" rx="4" />}
      <text>{letter}</text>
    </svg>
  );
}

function Filter({ label, every, value, options, onChange }: { label: string; every: string; value: string | undefined; options: [id: string, name: string][]; onChange: (value: string | undefined) => void }) {
  return (
    <label>
      {label}
      <select value={value ?? ''} onChange={(e) => onChange(e.target.value || undefined)}>
        <option value="">{every}</option>
        {/* Chosen on the other side, and not there on this one. */}
        {value && !options.some(([id]) => id === value) && <option value={value}>Not on this side</option>}
        {[...options].sort((a, b) => a[1].localeCompare(b[1])).map(([id, name]) => <option key={id} value={id}>{name}</option>)}
      </select>
    </label>
  );
}

export const splitRound = (id: string) => {
  const at = id.lastIndexOf(':');
  return { game: id.slice(0, at), n: Number(id.slice(at + 1)) };
};
const idsOf = (spot: LineupSpot) => [...new Set(spot.throws.map((t) => t.round))];
/** All rounds of a lineup together, at its usual time. */
const toSpot = (player: string, spot: LineupSpot) => toRounds(idsOf(spot), spot.t, { kind: 'player', id: player });

interface SpotsProps {
  ability: RepeatedAbility;
  player: string;
  number: number;
  /** Every round of the team on this side. */
  rounds: string[];
  all: Played[];
  team: string;
  onChoose: (spot: number) => void;
  /** Where the chosen spot lands. */
  lands: ReactNode;
}

/** The repeated spots of one ability, and in which rounds the chosen one was used. */
function Spots({ ability, player, number, rounds, all, team, onChoose, lands }: SpotsProps) {
  const { name } = abilityOf(ability.ability);
  const spot = ability.spots[number - 1];
  if (!spot) {
    return (
      <>
        <h2>{name}</h2>
        <p>{player} used it in {count(ability.used.length, 'round')}, but never often enough from the same spot. There is nothing to prepare for.</p>
      </>
    );
  }
  const games = all.map((played) => ({ played, ids: rounds.filter((id) => splitRound(id).game === played.game.id) })).filter(({ ids }) => ids.length).reverse();
  const used = idsOf(spot);
  return (
    <>
      <h2>{name}</h2>
      <p className="hint">{count(ability.spots.length, 'spot covers', 'spots cover')} {ability.repeated.length} of the {count(ability.used.length, 'round')} where {player} used it.</p>
      <div className="lineup-spots">
        {ability.spots.map((s, i) => (
          <button key={i} type="button" aria-pressed={s === spot} onClick={() => onChoose(i + 1)}>
            <i>{i + 1}</i> <b>{placeOf(s)}</b> <b>{s.rounds} of {rounds.length}</b>{' '}
            <small>{whenOf(s.t)}{s.rough && ', rough position'}{s.confirmed && (s.confirmed.covers < s.throws.length ? ', landing partly confirmed' : ', landing confirmed')}</small>
          </button>
        ))}
      </div>
      <a className="go" href={toSpot(ability.player, spot)}>Watch {count(spot.rounds, 'round')}</a>
      {lands}
      <p className="hint">Every round they {ability.side === 'attack' ? 'attacked' : 'defended'}. Filled: used from spot {number}.</p>
      {games.map(({ played, ids }) => (
        <div key={played.game.id} className="lineup-game">
          <p><span>{day(played.series.date)}, {rival(played, team)}</span> <b>{ids.filter((id) => used.includes(id)).length}</b></p>
          <div>
            {ids.map((id) => {
              const thrown = spot.throws.find((t) => t.round === id);
              const { game, n } = splitRound(id);
              if (!thrown) return <i key={id} />;
              const text = `Round ${n}, ${whenOf(thrown.t)}`;
              return <a key={id} title={text} aria-label={text} href={toRound(game, n, { t: thrown.t, cast: thrown.cast, selected: { kind: 'player', id: ability.player } })} />;
            })}
          </div>
        </div>
      ))}
    </>
  );
}

function Table({ abilities, nameOf, total, side }: { abilities: RepeatedAbility[]; nameOf: (player: string) => string; total: number; side: Side }) {
  const rows = abilities.flatMap((a) => a.spots.map((spot, i) => ({ a, spot, key: `${keyOf(a)} ${i}` }))).sort((x, y) => y.spot.rounds - x.spot.rounds);
  if (!rows.length) return null;
  return (
    <section>
      <h2>{count(rows.length, 'lineup')} on {side}</h2>
      <div className="scroll">
        <table>
          <thead>
            <tr>
              <th scope="col">Ability</th>
              <th scope="col">Player</th>
              <th scope="col">From</th>
              <th scope="col">Usual time</th>
              <th scope="col">Used in</th>
              <th scope="col">Games</th>
            </tr>
          </thead>
          <tbody>
            {rows.map(({ a, spot, key }) => (
              <tr key={key}>
                <th scope="row">{abilityOf(a.ability).name}</th>
                <td>{nameOf(a.player)}</td>
                <td>{placeOf(spot)}{spot.rough && ', rough position'}</td>
                <td>{whenOf(spot.t)}</td>
                <td><a href={toSpot(a.player, spot)}>{spot.rounds} of {count(total, 'round')}</a></td>
                <td>{spot.games}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}
