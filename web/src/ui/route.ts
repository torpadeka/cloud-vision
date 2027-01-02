import { useSyncExternalStore } from 'react';
import type { Cast } from '../data/types';
import { readSelection, type Selection, writeSelection } from '../replay/selection';

/** Addresses after the #, so the page needs no help from a web server. */
export type Route =
  | { page: 'matches' }
  | { page: 'match'; id: string; /** Open in the replay. */ round: number | null; /** Seconds after the barriers dropped. */ t: number; selected: Selection | null; /** The rounds it was opened with, see `writeList`, or empty. */ list: string }
  | { page: 'lineups'; /** The game it was opened from. */ id: string; /** What is chosen there, see `lineups/asked.ts`. */ query: string }
  | { page: 'utility'; id: string; /** What is chosen there, see `heatmap/asked.ts`. */ query: string }
  | { page: 'rounds'; ids: string[]; selected: Selection | null }
  | { page: 'scouting'; /** What is chosen there, see `report/asked.ts`. */ query: string }
  | { page: 'settings' };

/** A moment in a round and who is shown there. With a list, the next round is the next one of that list. */
export type At = { t?: number; selected?: Selection | null; list?: string; cast?: string };

/** Round IDs as they are in an address. The same text for the same list, so it can be compared. */
export const writeList = (ids: readonly string[]) => [...new Set(ids)].map((id) => `r=${encodeURIComponent(id)}`).join('&');
export const readList = (query = '') => [...new Set(new URLSearchParams(query).getAll('r'))];

export function parse(hash: string): Route {
  const [path = '', query] = hash.replace(/^#\/?/, '').split('?');
  const [page, id, part, n] = path.split('/');
  if (page === 'settings') return { page };
  if (page === 'scouting') return { page, query: query ?? '' };
  const asked = new URLSearchParams(query);
  const selected = readSelection(asked.get('sel'));
  if (page === 'rounds') return { page, ids: readList(query), selected };
  if (page !== 'match' || !id) return { page: 'matches' };
  if (part === 'lineups' || part === 'utility') return { page: part, id: decoded(id), query: query ?? '' };
  const t = Number(asked.get('t') ?? 0);
  const round = part === 'round' && /^\d+$/.test(n ?? '') ? Number(n) : null;
  return { page, id: decoded(id), round, t: Number.isFinite(t) ? t : 0, selected, list: writeList(readList(query)) };
}

/** A link that was cut or mistyped must not break the page. */
function decoded(text: string): string {
  try {
    return decodeURIComponent(text);
  } catch {
    return text;
  }
}

export const toMatch = (id: string) => `#/match/${encodeURIComponent(id)}`;
/** Any list of throws can open a specific cast, even when two share a timestamp. */
export function toCast(match: string, round: number, cast: Cast, selected?: Selection) {
  return toRound(match, round, { t: cast.t, cast: cast.id, selected });
}
export function toRound(id: string, n: number, { t = 0, selected = null, list, cast }: At = {}) {
  // Event times are whole milliseconds. Rounding more would show the moment before an event.
  const at = Number(t.toFixed(3));
  const query = [(at !== 0 || cast) && `t=${at}`, selected && `sel=${writeSelection(selected)}`, list, cast && `cast=${encodeURIComponent(cast)}`].filter(Boolean).join('&');
  return `${toMatch(id)}/round/${n}${query && `?${query}`}`;
}
// The same round IDs the importer gives each round. This works across matches on the same map.
export function toRounds(ids: readonly string[], time = 0, selected: Selection | null = null) {
  const at = Number(time.toFixed(3));
  return `#/rounds?${[writeList(ids), at !== 0 && `t=${at}`, selected && `sel=${writeSelection(selected)}`].filter(Boolean).join('&')}`;
}

export const toLineups = (id: string, query = '') => `${toMatch(id)}/lineups${query && `?${query}`}`;

export const toUtility = (id: string, query = '') => `${toMatch(id)}/utility${query && `?${query}`}`;

export const toScouting = (query = '') => `#/scouting${query && `?${query}`}`;

export const TO_MATCHES = '#/';
export const TO_SETTINGS = '#/settings';

const listen = (changed: () => void) => {
  window.addEventListener('hashchange', changed);
  return () => window.removeEventListener('hashchange', changed);
};

/** Change what the address says without a new step to go back through. */
export function replaceAddress(href: string) {
  window.history.replaceState(window.history.state, '', href);
  window.dispatchEvent(new HashChangeEvent('hashchange'));
}

export function useRoute(): Route {
  return parse(useSyncExternalStore(listen, () => window.location.hash));
}
