import { type ReactNode, useMemo, useRef } from 'react';
import { abilityOf } from '../data/abilities';
import { loadLandings, loadUtility } from '../data/load';
import type { Landings, Match } from '../data/types';
import { count, mapName } from '../data/words';
import { useCounts } from '../match/useCounts';
import { landingOf, tellLanding } from '../replay/landing';
import { RIOT_NOTICE } from '../replay/MapBack';
import { timeOf } from '../replay/say';
import { useFlatMap } from '../replay/useFlatMap';
import { Choice, MadeUpLabel, Message } from '../ui/parts';
import { replaceAddress, toMatch, toUtility } from '../ui/route';
import { type Asked, PARTS, readAsked, TYPES, writeAsked } from './asked';
import { byCount, FlatHeat, placeOfSquare } from './FlatHeat';
import { Map3D } from './Map3D';
import { OnePlayer } from './OnePlayer';
import { marksOf, NoFlashed, ThrowRow, watchOf } from './rows';
import { fits, floorOf, landedOf, type Picture, type Square, squaresOf, stepOf, STEPS, type Throw, throwsOf } from './throws';
import './heatmap.css';

interface Props {
  match: Match;
  mapFile: string;
  /** What is chosen, see `readAsked`. */
  query: string;
  /** Team IDs in the order of the series. */
  order: string[];
  /** The other maps of the series. */
  tabs: ReactNode;
}

const SHOWS = [{ value: 'from' as const, label: 'Thrown from' }, { value: 'landings' as const, label: 'Landings' }];
const VIEWS = [{ value: 'flat' as const, label: 'Flat map' }, { value: '3d' as const, label: '3D' }];
const LEGEND = STEPS.map((from, i) => {
  const next = STEPS[i + 1];
  return !next ? `${from} or more` : next - from === 2 ? `${from} or ${from + 1}` : `${from} to ${next - 1}`;
});
const BUSIEST = 5;
const NO_FILTERS: Partial<Asked> = { team: undefined, side: undefined, player: undefined, type: undefined, ability: undefined, part: undefined, spot: undefined };

const abilitiesOf = (throws: Throw[], { team, player, type }: Asked) => [...new Set(throws.filter((one) => fits(one, { team, player, type })).flatMap((one) => one.cast.ability ?? []))];

/** Without the choices that don't exist, such as a player of the other team, or an ability that player never used. */
function existing(asked: Asked, match: Match, throws: Throw[]): Asked {
  const team = match.teams.find((t) => t.id === asked.team)?.id;
  const player = match.players.find((p) => p.id === asked.player && (!team || p.team === team))?.id;
  const ability = abilitiesOf(throws, { team, player, type: asked.type }).find((a) => a === asked.ability);
  return { ...asked, team, player, ability };
}

/** Where utility was thrown from over a whole map, and everything one player used. */
export function UtilityPage({ match, mapFile, query, order, tabs }: Props) {
  const utility = useCounts(match.id, loadUtility);
  const found = useMemo(() => utility && throwsOf(match, utility), [match, utility]);
  return (
    <div className="utility">
      {found && (found.throws.length ? (
        <Board match={match} mapFile={mapFile} order={order} tabs={tabs} query={query} all={found.throws} lost={found.lost} />
      ) : (
        <>
          <Head match={match} tabs={tabs} />
          <Message title={found.lost ? 'No throw of this match has a position' : 'Nobody used utility in this match'} action={<a className="go" href={toMatch(match.id)}>See the summary</a>}>
            There is nothing to show on the map.
          </Message>
        </>
      ))}
      {!found && (
        <>
          <Head match={match} tabs={tabs} />
          {utility === null ? (
            <Message title="The utility of this match could not be loaded" action={<a className="go" href={toMatch(match.id)}>See the summary</a>}>
              Open the match again, or import it again.
            </Message>
          ) : (
            <p role="status" className="hint">Counting the throws…</p>
          )}
        </>
      )}
    </div>
  );
}

function Head({ match, tabs, children }: { match: Match; tabs: ReactNode; children?: ReactNode }) {
  return (
    <header>
      <div>
        <h1>Utility on {mapName(match.map)}</h1>
        {match.madeUp && <MadeUpLabel />}
        {tabs}
      </div>
      {children && <div className="utility-switches">{children}</div>}
    </header>
  );
}

interface BoardProps extends Props {
  all: Throw[];
  lost: number;
}

function Board({ match, mapFile, order, tabs, query, all, lost }: BoardProps) {
  const flat = useFlatMap(mapFile, match.madeUp);
  const landings = useCounts(match.id, loadLandings);
  const asked = existing(readAsked(query), match, all);
  const change = (part: Partial<Asked>) => replaceAddress(toUtility(match.id, writeAsked(existing({ ...asked, ...part }, match, all))));
  const shown = all.filter((one) => fits(one, asked));
  const squares = flat && squaresOf(shown, flat.drawing ? floorOf(flat.drawing) : null);
  const chosen = squares?.find((square) => square.id === asked.spot);
  const landed = landings === undefined ? [] : landedOf(shown, landings);
  const picture: Picture | null = asked.show ? { kind: 'landings', landed } : squares && { kind: 'squares', squares, chosen: chosen?.id };
  const choose = (spot: string | undefined) => change({ spot });
  const pick = (id: string) => {
    if (picture?.kind === 'squares') return choose(id);
    const one = shown.find((t) => t.id === id);
    if (one) window.location.hash = watchOf(match, one);
  };
  const flash = asked.type === 'flash' || (asked.ability !== undefined && abilityOf(asked.ability).type === 'flash');
  return (
    <>
      <Head match={match} tabs={tabs}>
        <Choice label="What the map shows" options={SHOWS} value={asked.show ?? 'from'} onChange={(value) => change({ show: value === 'landings' ? value : undefined })} />
        <Choice label="Map" options={VIEWS} value={asked.view ?? 'flat'} onChange={(value) => change({ view: value === '3d' ? value : undefined })} />
      </Head>

      <div className="utility-board">
        {!picture || (!asked.view && !flat) ? (
          <p role="status">Opening the map…</p>
        ) : asked.view ? (
          <div className="utility-3d">
            <Map3D mapFile={mapFile} picture={picture} onPick={pick} />
          </div>
        ) : (
          <FlatHeat match={match} flat={flat!} picture={picture} onPick={pick} />
        )}

        <aside className="utility-panel" aria-label="Filters and throws">
          <Filters match={match} order={order} all={all} asked={asked} onChange={change} />
          {flash && <NoFlashed />}
          {!shown.length ? (
            <p>
              No throw fits these filters. <button type="button" className="link" onClick={() => change(NO_FILTERS)}>Clear the filters</button>
            </p>
          ) : asked.show ? (
            <LandingList match={match} order={order} in3d={!!asked.view} landings={landings} shown={shown} landed={landed.map(({ one }) => one)} />
          ) : (
            <Spots match={match} order={order} in3d={!!asked.view} shown={shown} squares={squares} chosen={chosen} onChoose={choose} />
          )}
          {!!lost && <p className="hint">{count(lost, 'throw')} of this match {lost === 1 ? 'has' : 'have'} no position and {lost === 1 ? 'is' : 'are'} left out.</p>}
        </aside>
      </div>

      <div className="utility-notes">
        <p className="hint">
          {asked.show ? 'A landing is shown only where something is known about it.' : 'A square is where players stood when they used utility, not where it landed.'}
        </p>
        {flat?.minimap && (
          <details>
            <summary>The minimap belongs to Riot Games</summary>
            <p>{RIOT_NOTICE}</p>
          </details>
        )}
      </div>

      <OnePlayer match={match} mapFile={mapFile} order={order} flat={flat} throws={all} asked={asked} onChange={change} />
    </>
  );
}

interface FiltersProps {
  match: Match;
  order: string[];
  all: Throw[];
  asked: Asked;
  onChange: (part: Partial<Asked>) => void;
}

function Filters({ match, order, all, asked, onChange }: FiltersProps) {
  const teams = [...match.teams].sort((a, b) => order.indexOf(a.id) - order.indexOf(b.id));
  const players = match.players.filter((p) => !asked.team || p.team === asked.team).sort((a, b) => order.indexOf(a.team) - order.indexOf(b.team));
  const abilities = abilitiesOf(all, asked).map((value) => ({ value, label: abilityOf(value).name })).sort((a, b) => a.label.localeCompare(b.label));
  // The chosen square held other throws before.
  const set = (part: Partial<Asked>) => onChange({ ...part, spot: undefined });
  return (
    <div className="utility-filters">
      <Select label="Team" every="Both teams" value={asked.team} options={teams.map((t) => ({ value: t.id, label: t.name }))} onChange={(team) => set({ team })} />
      <Select label="Side" every="Both sides" value={asked.side} options={[{ value: 'attack', label: 'Attack' }, { value: 'defense', label: 'Defense' }]} onChange={(side) => set({ side })} />
      <Select label="Player" every="Everyone" value={asked.player} options={players.map((p) => ({ value: p.id, label: p.name }))} onChange={(player) => set({ player })} />
      <Select label="Type" every="All types" value={asked.type} options={TYPES} onChange={(type) => set({ type })} />
      <Select label="Ability" every="All abilities" value={asked.ability} options={abilities} onChange={(ability) => set({ ability })} />
      <Select label="Part of the round" every="Whole round" value={asked.part} options={PARTS} onChange={(part) => set({ part })} />
    </div>
  );
}

function Select<T extends string>({ label, every, value, options, onChange }: { label: string; every: string; value: T | undefined; options: { value: T; label: string }[]; onChange: (value: T | undefined) => void }) {
  return (
    <label>
      {label}
      <select value={value ?? ''} onChange={(e) => onChange(options.find((o) => o.value === e.target.value)?.value)}>
        <option value="">{every}</option>
        {options.map((o) => <option key={o.value} value={o.value}>{o.label}</option>)}
      </select>
    </label>
  );
}

interface SpotsProps {
  match: Match;
  order: string[];
  /** There, more is brighter and not darker. */
  in3d: boolean;
  shown: Throw[];
  /** Null while the map loads. */
  squares: Square[] | null;
  chosen: Square | undefined;
  onChoose: (id: string | undefined) => void;
}

/** How many throws there are, and either the busiest spots or every throw of the chosen one. */
function Spots({ match, order, in3d, shown, squares, chosen, onChoose }: SpotsProps) {
  // The button in the list goes away with the list, so the keyboard moves to the way back.
  const fromList = useRef(false);
  const mark = marksOf(match, order);
  const nameOf = (id: string) => match.players.find((p) => p.id === id)?.name ?? 'Someone';
  const namesOf = ({ throws }: Square) => {
    const [first, second, third] = byCount(throws.map((one) => one.cast.player)).map(nameOf);
    return third ? `${first}, ${second} and others` : [first, second].filter(Boolean).join(' and ');
  };
  return (
    <>
      <p>
        <b>{count(shown.length, 'throw')}</b> in {count(new Set(shown.map((one) => one.round.n)).size, 'round')}.
      </p>
      <ul className={`legend${in3d ? ' in-blocks' : ''}`} aria-label="Throws in one square">
        {LEGEND.map((text, i) => (
          <li key={text}>
            <i className={`step-${stepOf(STEPS[i]!)}`} />
            {text}
          </li>
        ))}
      </ul>
      {chosen ? (
        <>
          <h2>{placeOfSquare(chosen)}</h2>
          <p className="hint">{count(chosen.throws.length, 'throw')} from this spot, about 4 m wide.</p>
          <button
            type="button" className="link" onClick={() => onChoose(undefined)}
            ref={(button) => {
              if (button && fromList.current) button.focus();
              fromList.current = false;
            }}
          >
            Back to the busiest spots
          </button>
          <ul className="throw-list">
            {chosen.throws.map((one) => (
              <ThrowRow key={one.id} match={match} one={one}>
                {mark({ id: one.cast.player, team: one.team })}
                <span>
                  {abilityOf(one.cast.ability).name} <small>{nameOf(one.cast.player)}, {timeOf(one.round, one.cast.t)}</small>
                </span>
              </ThrowRow>
            ))}
          </ul>
        </>
      ) : (
        squares && (
          <>
            <h2>Busiest spots</h2>
            <ul className="busiest">
              {squares.slice(0, BUSIEST).map((square) => (
                <li key={square.id}>
                  <button
                    type="button"
                    onClick={() => {
                      fromList.current = true;
                      onChoose(square.id);
                    }}
                  >
                    <span>
                      <b>{placeOfSquare(square)}</b> {namesOf(square)}
                    </span>{' '}
                    <span>{square.throws.length}</span>
                  </button>
                </li>
              ))}
            </ul>
          </>
        )
      )}
    </>
  );
}

interface LandingListProps {
  match: Match;
  order: string[];
  in3d: boolean;
  /** Undefined while they load, and null if the file is not there. */
  landings: Landings | null | undefined;
  shown: Throw[];
  landed: Throw[];
}

function LandingList({ match, order, in3d, landings, shown, landed }: LandingListProps) {
  if (landings === undefined) return <p role="status" className="hint">Loading the landings…</p>;
  const mark = marksOf(match, order);
  const unknown = shown.length - landed.length;
  return (
    <>
      {landings === null && <p className="hint">The landings of this match could not be loaded, so only the ability says what is known.</p>}
      <p>
        <b>
          {landed.length} of {count(shown.length, 'throw')}
        </b>{' '}
        {landed.length === 1 ? 'has' : 'have'} an estimated landing. None is confirmed.
      </p>
      {!!unknown && <p>{count(unknown, 'landing')} not known.</p>}
      {!!landed.length && (
        <>
          <p className="area-key">
            <i />
            A soft area is an estimate: the ability was somewhere around there, and nobody measured where. {in3d ? 'Brighter' : 'Darker'} where areas overlap.
          </p>
          <h2>Estimated landings</h2>
          <ul className="throw-list">
            {landed.map((one) => (
              <ThrowRow key={one.id} match={match} one={one}>
                {mark({ id: one.cast.player, team: one.team })}
                <span>
                  {abilityOf(one.cast.ability).name} <small>{match.players.find((p) => p.id === one.cast.player)?.name ?? 'Someone'}, {timeOf(one.round, one.cast.t)}</small>
                  <small className="landing-label">{tellLanding(landingOf(landings, one.round, one.cast)).label}</small>
                </span>
              </ThrowRow>
            ))}
          </ul>
        </>
      )}
    </>
  );
}
