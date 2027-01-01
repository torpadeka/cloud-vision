import { useSyncExternalStore } from 'react';
import { splitId, writeList } from '../replay/roundList';
import { readSelection, type Selection, writeSelection } from '../replay/selection';

/** Addresses after the #, so the page needs no help from a web server. */
export type Route =
  | { page: 'matches' }
  | { page: 'match'; id: string; /** Open in the replay. */ round: number | null; /** Seconds after the barriers dropped. */ t: number; selected: Selection | null; /** The list this round was opened from, see `readList`. */ list: string | null }
  /** Many rounds on top of each other. */
  | { page: 'rounds'; list: string; t: number; selected: Selection | null }
  | { page: 'settings' };

/** A moment in a round and who is shown there. A round that was opened from a list keeps it, to go on to the next one. */
export type At = { t?: number; selected?: Selection | null; list?: string | null };

export function parse(hash: string): Route {
  const [path = '', query] = hash.replace(/^#\/?/, '').split('?');
  const [page, id, part, n, of, list] = path.split('/');
  if (page === 'settings') return { page };
  const asked = new URLSearchParams(query);
  const time = Number(asked.get('t') ?? 0);
  const at = { t: Number.isFinite(time) ? time : 0, selected: readSelection(asked.get('sel')) };
  if (page === 'rounds') return { page, list: id ?? '', ...at };
  if (page !== 'match' || !id) return { page: 'matches' };
  const round = part === 'round' && /^\d+$/.test(n ?? '') ? Number(n) : null;
  return { page, id: decoded(id), round, ...at, list: (round !== null && of === 'of' && list) || null };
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
function query({ t = 0, selected = null }: At): string {
  // Event times are whole milliseconds. Rounding more would show the moment before an event.
  const at = Number(t.toFixed(3));
  const parts = [at !== 0 && `t=${at}`, selected && `sel=${writeSelection(selected)}`].filter(Boolean).join('&');
  return parts && `?${parts}`;
}

export const toRound = (id: string, n: number, at: At = {}) => `${toMatch(id)}/round/${n}${at.list ? `/of/${at.list}` : ''}${query(at)}`;

/** All rounds of a list on top of each other. */
export const toList = (list: string, at: At = {}) => `#/rounds/${list}${query(at)}`;

/** The way from any count to the rounds behind it, by round ID. They must be on the same map. A single round opens alone. */
export function toRounds(ids: string[], at: At = {}): string {
  const [first, ...others] = [...new Set(ids)];
  if (first === undefined || others.length) return toList(writeList(ids), at);
  const { match, n } = splitId(first);
  return toRound(match, n, at);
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
