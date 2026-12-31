import { useSyncExternalStore } from 'react';

/** Addresses after the #, so the page needs no help from a web server. */
export type Route = { page: 'matches' } | { page: 'match'; id: string; /** Open in the replay. */ round: number | null } | { page: 'settings' };

export function parse(hash: string): Route {
  const [page, id, part, n] = hash.replace(/^#\/?/, '').replace(/\?.*/, '').split('/');
  if (page === 'settings') return { page };
  if (page !== 'match' || !id) return { page: 'matches' };
  return { page, id: decodeURIComponent(id), round: part === 'round' && /^\d+$/.test(n ?? '') ? Number(n) : null };
}

export const toMatch = (id: string) => `#/match/${encodeURIComponent(id)}`;
export const toRound = (id: string, n: number) => `${toMatch(id)}/round/${n}`;
export const TO_MATCHES = '#/';
export const TO_SETTINGS = '#/settings';

const listen = (changed: () => void) => {
  window.addEventListener('hashchange', changed);
  return () => window.removeEventListener('hashchange', changed);
};

export function useRoute(): Route {
  return parse(useSyncExternalStore(listen, () => window.location.hash));
}
