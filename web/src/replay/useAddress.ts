import { useLayoutEffect } from 'react';
import type { Match, Round } from '../data/types';
import { parse, toRound } from '../ui/route';
import { type Clock, useClock } from './clock';
import { exists } from './selection';

/** Milliseconds. Playing and dragging move all the time, and older Safari versions throw after 100 changes in 30 seconds. */
const GAP = 400;

/** Opens the round at the moment the address names, and keeps the address at what is shown. The list it was opened with stays. */
export function useAddress(match: Match, round: Round, list: string) {
  useLayoutEffect(() => keepAddress((hash) => {
    const route = parse(hash);
    if (route.page !== 'match' || route.id !== match.id || route.round !== round.n) return false;
    const selected = route.selected && exists(route.selected, match) ? route.selected : null;
    const query = new URLSearchParams(hash.split('?')[1]);
    const id = query.get('cast');
    const cast = id && round.casts.find((c) => c.id === id);
    const t = cast && !query.has('t') ? cast.t : route.t;
    useClock.getState().open(match.id, round, { t, selected, cast: cast ? cast.id : undefined });
    return true;
  }, ({ time, selected, event, inspecting }) => toRound(match.id, round.n, {
    t: time, selected, list, cast: inspecting && event ? event : undefined,
  })), [match, round, list]);
}

/** Keep a replay link current without adding a history entry at each step. */
export function keepAddress(open: (hash: string) => boolean, href: (clock: Clock) => string) {
  /** The address as last read or written. Another one is a link that has not been read yet, so it must stay. */
  let known = '';
  let wrote = -Infinity;
  let waiting: number | undefined;

  const read = () => {
    const hash = window.location.hash;
    // Set it before opening the clock, which can notify the writer synchronously.
    const before = known;
    known = hash;
    if (!open(hash)) known = before;
  };
  const write = () => {
    waiting = undefined;
    if (window.location.hash !== known) return;
    const next = href(useClock.getState());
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
}
