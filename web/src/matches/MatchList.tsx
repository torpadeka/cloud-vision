import { useMemo, useState } from 'react';
import type { Catalog, Game, Series, Status } from '../data/types';
import { count, day, mapName } from '../data/words';
import { isDemo } from '../start/isDemo';
import { Choice, MadeUpLabel, Message, ProgressBar } from '../ui/parts';
import { toMatch } from '../ui/route';
import { choices, type Filter, find, isFiltered, NO_FILTER } from './filter';

const PAGE = 40;
const MONTH = new Intl.DateTimeFormat('en-GB', { month: 'long', year: 'numeric', timeZone: 'UTC' });

interface Props {
  catalog: Catalog;
  status: Status | null;
  filter: Filter;
  onFilter: (filter: Filter) => void;
}

export function MatchList({ catalog, status, filter, onFilter }: Props) {
  const [shown, setShown] = useState(PAGE);
  const found = useMemo(() => find(catalog, filter), [catalog, filter]);
  const { teams, maps } = useMemo(() => choices(catalog, filter.madeUp), [catalog, filter.madeUp]);
  const both = useMemo(() => new Set(catalog.series.map((s) => s.madeUp)).size > 1, [catalog]);

  const demo = isDemo(catalog, status);

  const change = (part: Partial<Filter>) => {
    setShown(PAGE);
    onFilter({ ...filter, ...part });
  };
  const clear = () => change({ ...NO_FILTER, madeUp: filter.madeUp });
  const creating = filter.madeUp && status && status.samples.state !== 'done' ? status.samples : null;

  return (
    <>
      {/* The public demo has its own title above, which also says that the matches are made up. */}
      {demo ? <h2>All matches</h2> : <h1>Matches</h1>}
      {status && !status.hasGrid && <HowToAddMatches commands={status.howToGetGrid ?? ''} />}
      {both && (
        <Choice
          label="Which matches"
          options={[
            { value: 'pro', label: 'Pro matches' },
            { value: 'made-up', label: 'Made-up matches' },
          ]}
          value={filter.madeUp ? 'made-up' : 'pro'}
          onChange={(which) => onFilter({ ...NO_FILTER, madeUp: which === 'made-up' })}
        />
      )}
      {filter.madeUp ? !demo && (
        <p className="hint">Teams, players and rounds here are invented. They show what the app can do without real match data.</p>
      ) : (
        <MatchCoverage series={catalog.series} />
      )}

      <form className="filters" role="search" onSubmit={(e) => e.preventDefault()}>
        <label className="grow">
          Search teams
          <input type="search" value={filter.text} placeholder="Team name" onChange={(e) => change({ text: e.target.value })} />
        </label>
        <label>
          Team
          <select value={filter.team} onChange={(e) => change({ team: e.target.value })}>
            <option value="">All teams</option>
            {teams.map((t) => (
              <option key={t.id} value={t.id}>
                {t.label}
              </option>
            ))}
          </select>
        </label>
        <label>
          Map
          <select value={filter.map} onChange={(e) => change({ map: e.target.value })}>
            <option value="">All maps</option>
            {maps.map((m) => (
              <option key={m} value={m}>
                {mapName(m)}
              </option>
            ))}
          </select>
        </label>
        <label>
          From
          <input type="date" value={filter.from} max={filter.to || undefined} onChange={(e) => change({ from: e.target.value })} />
        </label>
        <label>
          To
          <input type="date" value={filter.to} min={filter.from || undefined} onChange={(e) => change({ to: e.target.value })} />
        </label>
      </form>

      {creating?.state === 'failed' && <Message title="The made-up matches could not be created">{creating.problem}</Message>}
      {creating && creating.state !== 'failed' && (
        <Message title="Creating the made-up matches">
          <ProgressBar share={creating.progress} label="Creating the made-up matches" />
        </Message>
      )}

      {!creating && !found.length ? (
        <Message
          title="No match fits"
          action={
            isFiltered(filter) && (
              <button type="button" className="go" onClick={clear}>
                Clear filters
              </button>
            )
          }
        >
          {isFiltered(filter) ? 'Try another team, map or date.' : 'There are no matches yet.'}
        </Message>
      ) : (
        !!found.length && (
          <>
            <p className="found">
              <span aria-live="polite">{count(found.length, 'match', 'matches')}</span>
              {isFiltered(filter) && (
                <button type="button" className="link" onClick={clear}>
                  Clear filters
                </button>
              )}
            </p>
            <ul className="matches">
              {found.slice(0, shown).map((s) => (
                <Row key={s.id} series={s} map={filter.map} readOnly={!status} />
              ))}
            </ul>
            {found.length > shown && (
              <button type="button" className="go plain" onClick={() => setShown(shown + PAGE)}>
                Show {Math.min(PAGE, found.length - shown)} more
              </button>
            )}
          </>
        )
      )}
    </>
  );
}

function MatchCoverage({ series }: { series: Series[] }) {
  const real = series.filter((match) => !match.madeUp);
  const dates = real.map((match) => match.date).filter((date) => Number.isFinite(Date.parse(date))).sort();
  const first = dates[0];
  const last = dates.at(-1);
  if (!first || !last) return null;

  const start = MONTH.format(new Date(first));
  const end = MONTH.format(new Date(last));
  const period = start === end ? 'in ' + start : 'from ' + start + ' to ' + end;
  const events = [...new Set(real.map((match) => match.event).filter(Boolean))].sort();

  return (
    <aside className="note match-coverage" aria-label="Real match coverage">
      <p>Real matches {period}. Newer matches are outside this dataset.</p>
      {!!events.length && (
        <details>
          <summary>{count(events.length, 'event')} covered</summary>
          <ul>
            {events.map((event) => <li key={event}>{event}</li>)}
          </ul>
        </details>
      )}
    </aside>
  );
}

const NOT_HERE = 'This map is not part of this demo.';

function Row({ series, map, readOnly }: { series: Series; map: string; readOnly: boolean }) {
  const whyNot = (g: Game) => g.whyNot ?? (readOnly && !g.ready ? NOT_HERE : null);
  const reasons = new Set(series.games.map(whyNot).filter((r) => r !== null));
  const allClosed = series.games.every((g) => whyNot(g));
  return (
    <li>
      <time dateTime={series.date}>{day(series.date)}</time>
      <div className="who">
        <strong>{series.teams.map((t) => t.name).join(' vs ')}</strong>
        <span>
          {[series.event, series.stage].filter(Boolean).join(', ')} {series.madeUp && <MadeUpLabel />}
        </span>
      </div>
      <div className="maps">
        {series.games.map((g) => {
          const text = (
            <>
              {mapName(g.map)} {g.score && <b>{g.score.join(':')}</b>}
            </>
          );
          return whyNot(g) ? (
            <span key={g.id} className="chip off" aria-disabled="true">
              {text}
            </span>
          ) : (
            <a key={g.id} className={g.map === map ? 'chip hit' : 'chip'} href={toMatch(g.id)}>
              {text}
            </a>
          );
        })}
        {[...reasons].map((reason) => (
          <small key={reason}>
            {allClosed ? '' : `${series.games.filter((g) => whyNot(g) === reason).map((g) => mapName(g.map)).join(', ')}: `}
            {reason}
          </small>
        ))}
        {!series.games.length && <small>No maps recorded.</small>}
      </div>
    </li>
  );
}

function HowToAddMatches({ commands }: { commands: string }) {
  return (
    <details className="note">
      <summary>Only made-up matches are here. How to add real ones</summary>
      <p>Close CloudVision, run these two commands, then start it again. They download about 1 GB of official match data from GRID.</p>
      <pre>{commands}</pre>
    </details>
  );
}
