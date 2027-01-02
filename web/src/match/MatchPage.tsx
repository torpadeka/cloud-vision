import type { Catalog, Game, Match, Report, Series, Status } from '../data/types';
import { useMatch } from '../data/useMatch';
import { count, day, mapName } from '../data/words';
import { readAsked, writeAsked } from '../heatmap/asked';
import { UtilityPage } from '../heatmap/UtilityPage';
import { Replay } from '../replay/Replay';
import { Sign } from '../replay/Teams';
import { MadeUpLabel, Message, ProgressBar } from '../ui/parts';
import { TO_MATCHES, toMatch, toRound, toRounds, toUtility } from '../ui/route';
import { Economy } from './Economy';
import { comesSoon, KeyRounds } from './KeyRounds';
import { MapTabs } from './MapTabs';
import { Operator } from './Operator';
import { Plans } from './Plans';
import { Players } from './Players';
import { RoundStrip } from './RoundStrip';
import { RoundTable } from './RoundTable';
import { UtilityUse } from './UtilityUse';
import { useWinChances } from './useWinChances';

interface Props {
  id: string;
  /** The round to show in the replay, or null for the page of the match. */
  round: number | null;
  /** The rounds it was opened with, see `readList`, or empty. */
  list: string;
  /** What is chosen on the utility page, or nothing on the other pages. */
  utility?: string;
  catalog: Catalog;
  status: Status | null;
  onImported: () => void;
}

export function MatchPage({ id, round, list, utility, catalog, status, onImported }: Props) {
  const series = catalog.series.find((s) => s.games.some((g) => g.id === id));
  const game = series?.games.find((g) => g.id === id);
  if (series && game) return <Opened key={id} series={series} game={game} round={round} list={list} utility={utility} canImport={!!status} onImported={onImported} />;
  return (
    <Message title="This match is not in the list" action={<a className="go" href={TO_MATCHES}>Show all matches</a>}>
      The link may be old, or its match data is missing on this computer.
    </Message>
  );
}

/** Squares are places on one map, and the agents can differ, so those choices stay behind. */
const onOtherMap = (query: string) => writeAsked({ ...readAsked(query), spot: undefined, ability: undefined, used: undefined });

/** "Red beat Blue", or only the names while the score is not known. */
function result({ teams }: Series, { score }: Game): string {
  const [one = '', two = ''] = teams.map((t) => t.name);
  if (!score || score[0] === score[1]) return `${one} vs ${two}`;
  return score[0] > score[1] ? `${one} beat ${two}` : `${two} beat ${one}`;
}

function Opened({ series, game, round, list, utility, canImport, onImported }: { series: Series; game: Game; round: number | null; list: string; utility: string | undefined; canImport: boolean; onImported: () => void }) {
  const { state, importAgain } = useMatch(game.id, canImport && !game.whyNot, onImported);
  const name = `${series.teams.map((t) => t.name).join(' vs ')} on ${mapName(game.map)}`;
  const again = canImport && (
    <button type="button" className="go" onClick={importAgain}>
      Import again
    </button>
  );
  const order = series.teams.map((t) => t.id);
  // The other map opens on the same page.
  const other = (id: string) => {
    if (utility !== undefined) return toUtility(id, onOtherMap(utility));
    return round === null ? toMatch(id) : toRound(id, 1);
  };
  const tabs = series.games.length > 1 && <MapTabs series={series} open={game.id} canImport={canImport} to={other} />;
  if (state.step === 'ready' && utility !== undefined) return <UtilityPage match={state.match} mapFile={game.mapFile} query={utility} order={order} tabs={tabs} />;
  if (state.step === 'ready' && round !== null) return <Replay match={state.match} mapFile={game.mapFile} n={round} order={order} canBuild={canImport} tabs={tabs} list={list} />;
  const [one, two] = series.teams;
  return (
    <>
      <header className="match-head">
        <div>
          <h1>{result(series, game)}</h1>
          <p>{[mapName(game.map), day(series.date), series.event, series.stage].filter(Boolean).join(', ')}</p>
          {series.madeUp && <MadeUpLabel />}
          {tabs}
        </div>
        {[one, two].map((team, n) => (
          <p key={team?.id ?? n} className="score">
            <b>{game.score?.[n] ?? ' '}</b>
            <span>
              <Sign shape={n ? 'two' : 'one'} />
              {team?.name}
            </span>
          </p>
        ))}
      </header>

      {state.step === 'reading' && <p className="hint">Opening the match…</p>}
      {state.step === 'importing' && (
        <Message title="Reading the match for the first time">
          <p>This takes a few seconds. Next time it opens right away.</p>
          <ProgressBar share={state.progress} label={`Importing ${name}`} />
        </Message>
      )}
      {state.step === 'failed' && (
        <Message title={`${name} could not be opened`} action={again}>
          {state.problem}
        </Message>
      )}
      {state.step === 'damaged' && (
        <Message title={`The file of ${name} is damaged`} action={again}>
          {canImport ? 'Import it again to repair it. Nothing else is affected.' : 'Please tell whoever runs this page.'}
        </Message>
      )}
      {state.step === 'missing' && (
        <Message title={`${name} is not available here`} action={<a className="go" href={TO_MATCHES}>Show all matches</a>}>
          {game.whyNot ?? 'This page only holds the matches that were saved with it.'}
        </Message>
      )}
      {state.step === 'ready' && <Review match={state.match} mapFile={game.mapFile} report={state.report} order={order} hasServer={canImport} />}
    </>
  );
}

function Review({ match, mapFile, report, order, hasServer }: { match: Match; mapFile: string; report: Report | null; order: string[]; hasServer: boolean }) {
  const chances = useWinChances(match.id, comesSoon(match, hasServer));
  return (
    <>
      <section>
        <div className="section-head">
          <h2>Rounds</h2>
          <a className="go" href={toRound(match.id, match.rounds[0]?.n ?? 1)}>
            Watch the rounds
          </a>
        </div>
        {match.rounds.length > 1 && (
          <p>
            <a href={toRounds(match.rounds.map((round) => round.id))}>Open {count(match.rounds.length, 'round')} together</a>
            {order.map((team) => {
              // A team plays differently on each side, so habits show better on one of them.
              const attacks = match.rounds.filter((r) => r.teams[team]?.side === 'attack');
              if (!attacks.length) return null;
              return (
                <span key={team}>
                  , <a href={toRounds(attacks.map((r) => r.id))}>{attacks.length} with {match.teams.find((t) => t.id === team)?.name} on attack</a>
                </span>
              );
            })}
          </p>
        )}
        <RoundStrip match={match} order={order} lead />
        <details>
          <summary>Sides, round types and times</summary>
          <RoundTable match={match} order={order} />
        </details>
      </section>
      <KeyRounds match={match} order={order} chances={chances} hasServer={hasServer} />
      <Players match={match} order={order} chances={chances} />
      <Operator match={match} mapFile={mapFile} order={order} />
      <Economy match={match} order={order} />
      <Plans match={match} order={order} />
      <UtilityUse match={match} order={order} />
      {report && <Missing match={match} report={report} />}
    </>
  );
}

function Missing({ match, report }: { match: Match; report: Report }) {
  return (
    <section>
      <h2>What the data is missing</h2>
      {report.gaps.length ? (
        <ul className="plain">
          {report.gaps.map((g) => (
            <li key={g.text}>
              {g.text}
              {!!g.rounds.length && (
                <span className="hint">
                  {' '}
                  {g.rounds.length === 1 ? 'Round' : 'Rounds'}{' '}
                  {g.rounds.map((n, i) => (
                    <span key={n}>
                      {!!i && ', '}
                      <a href={toRound(match.id, n)}>{n}</a>
                    </span>
                  ))}
                  .
                </span>
              )}
            </li>
          ))}
        </ul>
      ) : (
        <p>Nothing. Every round has its players, positions, kills and ability uses.</p>
      )}
    </section>
  );
}
