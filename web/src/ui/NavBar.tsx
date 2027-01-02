import { type ReactNode, useLayoutEffect, useRef } from 'react';
import { type Route, TO_MATCHES, TO_SETTINGS, toLineups, toMatch, toRound, toScouting, toUtility } from './route';

/** The same bar on every page. Pages of a match are only there while a match is open. */
export function NavBar({ route, settings }: { route: Route; /** Only with the server. */ settings: boolean }) {
  const inReplay = route.page === 'match' && route.round !== null;
  const bar = useRef<HTMLElement>(null);
  // On a phone the bar is wider than the window, so it scrolls until the open page is in view.
  useLayoutEffect(() => {
    const show = () => {
      const open = bar.current?.querySelector('[aria-current]')?.getBoundingClientRect();
      if (!bar.current || !open) return;
      const { left, right } = bar.current.getBoundingClientRect();
      if (open.right > right) bar.current.scrollLeft += open.right - right + 12;
      else if (open.left < left) bar.current.scrollLeft -= left - open.left + 12;
    };
    show();
    // Our font is wider than the one before it. Old browsers and the tests don't have this list.
    const fonts = document.fonts as FontFaceSet | undefined;
    fonts?.addEventListener('loadingdone', show);
    return () => fonts?.removeEventListener('loadingdone', show);
  }, [route.page, inReplay, settings]);
  return (
    <nav ref={bar} className="top" aria-label="Pages">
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
      <Page to={toScouting()} open={route.page === 'scouting'}>
        Scouting
      </Page>
      {(route.page === 'match' || route.page === 'lineups' || route.page === 'utility') && (
        <>
          <i />
          <Page to={toMatch(route.id)} open={route.page === 'match' && !inReplay}>
            Summary
          </Page>
          <Page to={toRound(route.id, 1)} open={inReplay}>
            Replay
          </Page>
          <Page to={toLineups(route.id)} open={route.page === 'lineups'}>
            Lineups
          </Page>
          <Page to={toUtility(route.id)} open={route.page === 'utility'}>
            Utility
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
