import { useSyncExternalStore } from 'react';
import { readSelection, type Selection, writeSelection } from '../replay/selection';

/** Addresses after the #, so the page needs no help from a web server. */
export type Route =
  | { page: 'matches' }
  | { page: 'match'; id: string; /** Open in the replay. */ round: number | null; /** Seconds after the barriers dropped. */ t: number; selected: Selection | null }
  | { page: 'rounds'; ids: string[] }
  | { page: 'settings' };

/** A moment in a round and who is shown there. */
export type At = { t?: number; selected?: Selection | null };

export function parse(hash: string): Route {
  const [path = '', query] = hash.replace(/^#\/?/, '').split('?');
  const [page, id, part, n] = path.split('/');
  if (page === 'settings') return { page };
  if (page === 'rounds') return { page, ids: [...new Set(new URLSearchParams(query).getAll('r'))] };
  if (page !== 'match' || !id) return { page: 'matches' };
  const asked = new URLSearchParams(query);
  const t = Number(asked.get('t') ?? 0);
  const round = part === 'round' && /^\d+$/.test(n ?? '') ? Number(n) : null;
  return { page, id: decoded(id), round, t: Number.isFinite(t) ? t : 0, selected: readSelection(asked.get('sel')) };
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
export function toRound(id: string, n: number, { t = 0, selected = null }: At = {}) {
  // Event times are whole milliseconds. Rounding more would show the moment before an event.
  const at = Number(t.toFixed(3));
  const query = [at !== 0 && `t=${at}`, selected && `sel=${writeSelection(selected)}`].filter(Boolean).join('&');
  return `${toMatch(id)}/round/${n}${query && `?${query}`}`;
}
// The same round IDs the importer gives each round. This works across matches on the same map.
export function toRounds(ids: readonly string[], time = 0) {
  const query = new URLSearchParams();
  for (const id of new Set(ids)) query.append('r', id);
  const at = Number(time.toFixed(3));
  if (at) query.set('t', String(at));
  return '#/rounds?' + query;
}

export const TO_MATCHES = '#/';
export const TO_SETTINGS = '#/settings';

const listen = (changed: () => void) => {
  window.addEventListener('hashchange', changed);
  return () => window.removeEventListener('hashchange', changed);
};

export function useRoute(): Route {
  return parse(useSyncExternalStore(listen, () => window.location.hash));
}
