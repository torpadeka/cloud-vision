import type { Catalog, Game, Match, Report, Series, Status } from '../data/types';
import { useMatch } from '../data/useMatch';
import { count, day, mapName } from '../data/words';
import { Replay } from '../replay/Replay';
import { readList, roundId } from '../replay/roundList';
import { Sign } from '../replay/Teams';
import { pick, sharedTeams } from '../replay/together';
import { MadeUpLabel, Message, ProgressBar } from '../ui/parts';
import { RoundsLink } from '../ui/RoundsLink';
import { TO_MATCHES, toMatch, toRound } from '../ui/route';
import { MapTabs } from './MapTabs';
import { RoundStrip } from './RoundStrip';
import { RoundTable } from './RoundTable';

interface Props {
  id: string;
  /** The round to show in the replay, or null for the page of the match. */
  round: number | null;
  /** The list this round was opened from, see `readList`. */
  list: string | null;
  catalog: Catalog;
  status: Status | null;
  onImported: () => void;
}

export function MatchPage({ id, round, list, catalog, status, onImported }: Props) {
  const series = catalog.series.find((s) => s.games.some((g) => g.id === id));
  const game = series?.games.find((g) => g.id === id);
  if (series && game) {
    // A team keeps the color it has in the list. Otherwise the first team of the match is blue.
    const shared = list ? sharedTeams(pick(readList(list), catalog).games.map((g) => g.series)) : [];
    const order = [...new Set([...shared, ...series.teams].map((t) => t.id))].filter((t) => series.teams.some((s) => s.id === t));
    return <Opened key={id} series={series} game={game} round={round} list={list} order={order} canImport={!!status} onImported={onImported} />;
  }
  return (
    <Message title="This match is not in the list" action={<a className="go" href={TO_MATCHES}>Show all matches</a>}>
      The link may be old, or its match data is missing on this computer.
    </Message>
  );
}

/** "Red beat Blue", or only the names while the score is not known. */
function result({ teams }: Series, { score }: Game): string {
  const [one = '', two = ''] = teams.map((t) => t.name);
  if (!score || score[0] === score[1]) return `${one} vs ${two}`;
  return score[0] > score[1] ? `${one} beat ${two}` : `${two} beat ${one}`;
}

function Opened({ series, game, round, list, order, canImport, onImported }: { series: Series; game: Game; round: number | null; list: string | null; order: string[]; canImport: boolean; onImported: () => void }) {
  const { state, importAgain } = useMatch(game.id, canImport && !game.whyNot, onImported);
  const name = `${series.teams.map((t) => t.name).join(' vs ')} on ${mapName(game.map)}`;
  const again = canImport && (
    <button type="button" className="go" onClick={importAgain}>
      Import again
    </button>
  );
  // In the replay, the other map opens in the replay too.
  const tabs = series.games.length > 1 && <MapTabs series={series} open={game.id} canImport={canImport} to={round === null ? toMatch : (id) => toRound(id, 1)} />;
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
      {state.step === 'ready' && <Review match={state.match} report={state.report} order={order} />}
    </>
  );
}

function Review({ match, report, order }: { match: Match; report: Report | null; order: string[] }) {
  return (
    <>
      <section>
        <div className="section-head">
          <h2>Rounds</h2>
          <a className="go" href={toRound(match.id, match.rounds[0]?.n ?? 1)}>
            Watch the rounds
          </a>
        </div>
        <RoundStrip match={match} order={order} />
        <Together match={match} order={order} />
        <details>
          <summary>Sides, round types and times</summary>
          <RoundTable match={match} order={order} />
        </details>
      </section>
      {report && <Missing report={report} match={match} />}
    </>
  );
}

/** Many rounds on top of each other. Each side is on its own too, because a team plays differently there. */
function Together({ match, order }: { match: Match; order: string[] }) {
  const ids = (rounds: Match['rounds']) => rounds.map((r) => r.id);
  return (
    <p className="together-links">
      Watch together: <RoundsLink rounds={ids(match.rounds)}>all {count(match.rounds.length, 'round')}</RoundsLink>
      {order.map((team) => {
        const attacks = match.rounds.filter((r) => r.teams[team]?.side === 'attack');
        return (
          attacks.length > 0 && (
            <span key={team}>
              , <RoundsLink rounds={ids(attacks)}>{count(attacks.length, 'round')} with {match.teams.find((t) => t.id === team)?.name} on attack</RoundsLink>
            </span>
          )
        );
      })}
    </p>
  );
}

function Missing({ report, match }: { report: Report; match: Match }) {
  // A round that could not be read is named here too, but there is nothing to open.
  const opens = (rounds: number[]) => rounds.every((n) => match.rounds.some((r) => r.n === n));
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
                  <RoundsLink rounds={opens(g.rounds) ? g.rounds.map((n) => roundId(match.id, n)) : []}>
                    {g.rounds.length === 1 ? 'Round' : 'Rounds'} {g.rounds.join(', ')}
                  </RoundsLink>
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
