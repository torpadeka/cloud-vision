import { useCallback, useLayoutEffect } from 'react';
import type { Match, Round } from '../data/types';
import { type At, parse, type Route, toList, toRound } from '../ui/route';
import { useClock } from './clock';
import { exists, type Selection } from './selection';
import type { Entry } from './together';

/** Milliseconds. Playing and dragging move all the time, and older Safari versions throw after 100 changes in 30 seconds. */
const GAP = 400;

/** Opens the round at the moment the address names, and keeps the address at what is shown. */
export function useAddress(match: Match, round: Round, list: string | null) {
  const open = useCallback(
    (route: Route) => {
      if (route.page !== 'match' || route.id !== match.id || route.round !== round.n) return false;
      useClock.getState().open(match.id, round, { t: route.t, selected: known(route.selected, [match]) });
      return true;
    },
    [match, round],
  );
  const link = useCallback((at: At) => toRound(match.id, round.n, { ...at, list }), [match, round, list]);
  useInStep(open, link);
}

/** The same for many rounds together. */
export function useListAddress(list: string, entries: Entry[]) {
  const open = useCallback(
    (route: Route) => {
      if (route.page !== 'rounds' || route.list !== list) return false;
      const rounds = entries.map((e) => e.round);
      useClock.getState().openTogether(list, rounds, { t: route.t, selected: known(route.selected, entries.map((e) => e.match)) });
      return true;
    },
    [list, entries],
  );
  const link = useCallback((at: At) => toList(list, at), [list]);
  useInStep(open, link);
}

const known = (selected: Selection | null, matches: Match[]) => (selected && matches.some((m) => exists(selected, m)) ? selected : null);

/** `open` says whether the address was for what is on screen. */
function useInStep(open: (route: Route) => boolean, link: (at: At) => string) {
  useLayoutEffect(() => {
    /** The address as last read or written. Another one is a link that has not been read yet, so it must stay. */
    let seen = '';
    let wrote = -Infinity;
    let waiting: number | undefined;

    const read = () => {
      const before = seen;
      // Opening moves the clock, and that already writes. So the address counts as read first.
      seen = window.location.hash;
      if (!open(parse(seen))) seen = before;
    };
    const write = () => {
      waiting = undefined;
      if (window.location.hash !== seen) return;
      const { time, selected } = useClock.getState();
      const next = link({ t: time, selected });
      if (next === seen) return;
      wrote = Date.now();
      // Replaced, so that moving in a round adds nothing to go back through.
      window.history.replaceState(window.history.state, '', next);
      seen = window.location.hash;
    };
    const later = () => {
      if (waiting !== undefined) return;
      const left = wrote + GAP - Date.now();
      if (left <= 0) write();
      else waiting = window.setTimeout(write, left);
    };

    const stop = useClock.subscribe(later);
    window.addEventListener('hashchange', read);
    read();
    return () => {
      stop();
      window.removeEventListener('hashchange', read);
      window.clearTimeout(waiting);
    };
  }, [open, link]);
}
