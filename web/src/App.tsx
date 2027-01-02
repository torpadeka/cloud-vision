import { useEffect, useState } from 'react';
import { useApp } from './data/useApp';
import { LineupsPage } from './lineups/LineupsPage';
import { MatchPage } from './match/MatchPage';
import { type Filter, NO_FILTER } from './matches/filter';
import { MatchList } from './matches/MatchList';
import { RoundComparison } from './replay/RoundComparison';
import { ReportPage } from './report/ReportPage';
import { SettingsPage } from './settings/SettingsPage';
import { isDemo } from './start/isDemo';
import { StartHere } from './start/StartHere';
import { ErrorBoundary } from './ui/ErrorBoundary';
import { NavBar } from './ui/NavBar';
import { NOTICE } from './ui/notice';
import { Message } from './ui/parts';
import { TO_MATCHES, useRoute } from './ui/route';

export function App() {
  const route = useRoute();
  const { app, reload } = useApp();
  // Kept here, so the list looks the same after coming back from a match.
  const [chosen, setFilter] = useState<Filter | null>(null);
  const filter = chosen ?? { ...NO_FILTER, madeUp: app.state === 'ready' && !app.catalog.series.some((s) => !s.madeUp) };
  const page = route.page === 'match' || route.page === 'lineups' ? `${route.page}/${route.id}` : route.page;
  const inReplay = route.page === 'match' && route.round !== null;
  useEffect(() => {
    // No short arrow form: newer browsers return a promise here, and React would call it.
    window.scrollTo(0, 0);
  }, [page, inReplay]);

  const content = () => {
    if (app.state === 'loading') return <p className="hint">Loading…</p>;
    if (app.state === 'failed')
      return (
        <Message
          title="The list of matches could not be loaded"
          action={
            <button type="button" className="go" onClick={reload}>
              Try again
            </button>
          }
        >
          Check that CloudVision is still running on this computer. To start it, run <code>uv run cloudvision</code> in the project folder.
        </Message>
      );
    if (route.page === 'settings')
      return app.status ? (
        <SettingsPage />
      ) : (
        <Message title="Settings need the app on this computer" action={<a className="go" href={TO_MATCHES}>Back to all matches</a>}>
          This copy of the page only shows saved files. To change or test anything, run CloudVision on your computer.
        </Message>
      );
    if (route.page === 'match') return <MatchPage id={route.id} round={route.round} list={route.list} catalog={app.catalog} status={app.status} onImported={reload} />;
    if (route.page === 'lineups') return <LineupsPage key={route.id} id={route.id} query={route.query} catalog={app.catalog} canImport={!!app.status} onImported={reload} />;
    if (route.page === 'scouting') return <ReportPage query={route.query} catalog={app.catalog} canImport={!!app.status} onImported={reload} />;
    if (route.page === 'rounds') return <RoundComparison key={JSON.stringify(route.ids)} ids={route.ids} catalog={app.catalog} canImport={!!app.status} />;
    return (
      <>
        {isDemo(app.catalog, app.status) && <StartHere catalog={app.catalog} />}
        <MatchList catalog={app.catalog} status={app.status} filter={filter} onFilter={setFilter} />
      </>
    );
  };

  return (
    <>
      <NavBar route={route} settings={app.state === 'ready' && !!app.status} />
      <main>
        <ErrorBoundary key={page}>{content()}</ErrorBoundary>
      </main>
      <footer>Match data is provided by GRID. {NOTICE}</footer>
    </>
  );
}
