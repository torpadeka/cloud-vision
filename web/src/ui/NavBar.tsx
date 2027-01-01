import type { ReactNode } from 'react';
import { type Route, TO_MATCHES, TO_SETTINGS, toMatch, toRound } from './route';

/** The same bar on every page. Pages of a match are only there while a match is open. */
export function NavBar({ route, settings }: { route: Route; /** Only with the server. */ settings: boolean }) {
  const inReplay = route.page === 'match' && route.round !== null;
  return (
    <nav className="top" aria-label="Pages">
      <a className="brand" href={TO_MATCHES} aria-label="CloudVision">
        <svg width="20" height="18" viewBox="0 0 20 18" aria-hidden="true">
          <path className="up" d="M1 1h8v3h5v2h6v4H1z" />
          <path className="down" d="M1 10h13v2.5H6V17H1z" />
        </svg>
        <span>CloudVision</span>
      </a>
      <Page to={TO_MATCHES} open={route.page === 'matches'}>
        Matches
      </Page>
      {route.page === 'match' && (
        <>
          <i />
          <Page to={toMatch(route.id)} open={!inReplay}>
            Summary
          </Page>
          <Page to={toRound(route.id, 1)} open={inReplay}>
            Replay
          </Page>
        </>
      )}
      {route.page === 'rounds' && (
        <>
          <i />
          <span aria-current="page">Compare rounds</span>
        </>
      )}
      {settings && (
        <>
          <i />
          <Page to={TO_SETTINGS} open={route.page === 'settings'}>
            Settings
          </Page>
        </>
      )}
    </nav>
  );
}

/** The open page is no link, so a click on it can't lose the moment in the replay. */
const Page = ({ to, open, children }: { to: string; open: boolean; children: ReactNode }) => (open ? <span aria-current="page">{children}</span> : <a href={to}>{children}</a>);
