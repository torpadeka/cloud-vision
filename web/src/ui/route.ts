import { useSyncExternalStore } from 'react';

/** Addresses after the #, so the page needs no help from a web server. */
export type Route = { page: 'matches' } | { page: 'match'; id: string } | { page: 'settings' };

export function parse(hash: string): Route {
  const [page, id] = hash.replace(/^#\/?/, '').split('/');
  if (page === 'settings') return { page };
  return page === 'match' && id ? { page, id: decodeURIComponent(id) } : { page: 'matches' };
}

export const toMatch = (id: string) => `#/match/${encodeURIComponent(id)}`;
export const TO_MATCHES = '#/';
export const TO_SETTINGS = '#/settings';

const listen = (changed: () => void) => {
  window.addEventListener('hashchange', changed);
  return () => window.removeEventListener('hashchange', changed);
};

export function useRoute(): Route {
  return parse(useSyncExternalStore(listen, () => window.location.hash));
}
