import { useEffect, useState } from 'react';
import { importMatch, LoadError, loadMatch } from './load';
import type { Match } from './types';

export interface MatchesState {
  /** How many were tried so far. */
  done: number;
  /** Null until all of them were tried. Those that can't be opened are not in it. */
  matches: Match[] | null;
}

/** Opens several matches at once, in this order. Those that were never imported are imported first. */
export function useMatches(ids: string[], canImport: boolean, onImported: () => void): MatchesState {
  const [state, setState] = useState<MatchesState>({ done: 0, matches: null });
  // IDs never hold a line break, so this changes exactly when the matches do.
  const key = ids.join('\n');

  useEffect(() => {
    const stop = new AbortController();
    let imported = false;

    const open = async (id: string): Promise<Match | null> => {
      try {
        return await loadMatch(id);
      } catch (error) {
        if (!canImport || !(error instanceof LoadError) || error.failure !== 'missing') return null;
      }
      const job = await importMatch(id, () => {}, stop.signal);
      if (stop.signal.aborted || job.state !== 'done') return null;
      imported = true;
      return loadMatch(id).catch(() => null);
    };
    const count = (match: Match | null) => {
      if (!stop.signal.aborted) setState((old) => ({ ...old, done: old.done + 1 }));
      return match;
    };

    setState({ done: 0, matches: null });
    void Promise.all((key ? key.split('\n') : []).map((id) => open(id).catch(() => null).then(count))).then((found) => {
      if (stop.signal.aborted) return;
      setState({ done: found.length, matches: found.filter((m) => m !== null) });
      if (imported) onImported();
    });
    return () => stop.abort();
    // `onImported` only refreshes the list, so a new one must not start over.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key, canImport]);

  return state;
}
