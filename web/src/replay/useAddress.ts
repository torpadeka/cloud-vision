import { useLayoutEffect } from 'react';
import type { Match, Round } from '../data/types';
import { parse, toRound } from '../ui/route';
import { useClock } from './clock';
import { exists } from './selection';

/** Milliseconds. Playing and dragging move all the time, and older Safari versions throw after 100 changes in 30 seconds. */
const GAP = 400;

/** Opens the round at the moment the address names, and keeps the address at what is shown. */
export function useAddress(match: Match, round: Round) {
  useLayoutEffect(() => {
    /** The address as last read or written. Another one is a link that has not been read yet, so it must stay. */
    let known = '';
    let wrote = -Infinity;
    let waiting: number | undefined;

    const read = () => {
      const route = parse(window.location.hash);
      if (route.page !== 'match' || route.id !== match.id || route.round !== round.n) return;
      known = window.location.hash;
      const selected = route.selected && exists(route.selected, match) ? route.selected : null;
      useClock.getState().open(match.id, round, { t: route.t, selected });
    };
    const write = () => {
      waiting = undefined;
      if (window.location.hash !== known) return;
      const { time, selected } = useClock.getState();
      const next = toRound(match.id, round.n, { t: time, selected });
      if (next === known) return;
      wrote = Date.now();
      // Replaced, so that moving in a round adds nothing to go back through.
      window.history.replaceState(window.history.state, '', next);
      known = window.location.hash;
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
  }, [match, round]);
}
