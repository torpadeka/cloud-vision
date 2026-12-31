import type { Catalog, Game, Match, Report, Series, Status } from '../data/types';
import { useMatch } from '../data/useMatch';
import { day, mapName } from '../data/words';
import { Replay } from '../replay/Replay';
import { MadeUpLabel, Message, ProgressBar } from '../ui/parts';
import { TO_MATCHES, toMatch, toRound } from '../ui/route';
import { RoundTable } from './RoundTable';

interface Props {
  id: string;
  /** The round to show in the replay, or null for the page of the match. */
  round: number | null;
  catalog: Catalog;
  status: Status | null;
  onImported: () => void;
}

export function MatchPage({ id, round, catalog, status, onImported }: Props) {
  const series = catalog.series.find((s) => s.games.some((g) => g.id === id));
  const game = series?.games.find((g) => g.id === id);
  if (series && game) return <Opened key={id} series={series} game={game} round={round} canImport={!!status} onImported={onImported} />;
  return (
    <>
      <Back />
      <Message title="This match is not in the list" action={<a className="go" href={TO_MATCHES}>Show all matches</a>}>
        The link may be old, or its match data is missing on this computer.
      </Message>
    </>
  );
}

const Back = () => (
  <a className="back" href={TO_MATCHES}>
    All matches
  </a>
);

function Opened({ series, game, round, canImport, onImported }: { series: Series; game: Game; round: number | null; canImport: boolean; onImported: () => void }) {
  const { state, importAgain } = useMatch(game.id, canImport && !game.whyNot, onImported);
  const name = `${series.teams.map((t) => t.name).join(' vs ')} on ${mapName(game.map)}`;
  const again = canImport && (
    <button type="button" className="go" onClick={importAgain}>
      Import again
    </button>
  );
  const order = series.teams.map((t) => t.id);
  if (state.step === 'ready' && round !== null) return <Replay match={state.match} mapFile={game.mapFile} n={round} order={order} canBuild={canImport} />;
  return (
    <>
      <Back />
      <header className="match-head">
        {series.madeUp && <MadeUpLabel />}
        <h1 className="score">
          <span className="team-a">{series.teams[0]?.name}</span>
          <b>{game.score?.join(' : ') ?? 'vs'}</b>
          <span className="team-b">{series.teams[1]?.name}</span>
        </h1>
        <p>{[mapName(game.map), day(series.date), series.event, series.stage].filter(Boolean).join(', ')}</p>
      </header>
      {series.games.length > 1 && <MapTabs series={series} open={game.id} />}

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

function MapTabs({ series, open }: { series: Series; open: string }) {
  return (
    <nav className="seg tabs" aria-label="Maps of this match">
      {series.games.map((g) => {
        const text = `${mapName(g.map)}${g.score ? ` ${g.score.join(':')}` : ''}`;
        return g.whyNot ? (
          <span key={g.id} aria-disabled="true" title={g.whyNot}>
            {text}
          </span>
        ) : (
          <a key={g.id} href={toMatch(g.id)} aria-current={g.id === open ? 'page' : undefined}>
            {text}
          </a>
        );
      })}
    </nav>
  );
}

function Review({ match, report, order }: { match: Match; report: Report | null; order: string[] }) {
  return (
    <>
      <section>
        <h2>Rounds</h2>
        <a className="go watch" href={toRound(match.id, match.rounds[0]?.n ?? 1)}>
          Watch the rounds
        </a>
        <RoundTable match={match} order={order} />
      </section>
      {report && <Missing report={report} />}
    </>
  );
}

function Missing({ report }: { report: Report }) {
  return (
    <section>
      <h2>What the data is missing</h2>
      {report.gaps.length ? (
        <ul className="plain">
          {report.gaps.map((g) => (
            <li key={g.text}>
              {g.text}
              {!!g.rounds.length && <span className="hint"> {g.rounds.length === 1 ? 'Round' : 'Rounds'} {g.rounds.join(', ')}.</span>}
            </li>
          ))}
        </ul>
      ) : (
        <p>Nothing. Every round has its players, positions, kills and ability uses.</p>
      )}
    </section>
  );
}
