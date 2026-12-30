import { useCallback, useEffect, useState } from 'react';
import { importMatch, LoadError, loadMatch, loadReport } from './load';
import type { Match, Report } from './types';

export type MatchState =
  | { step: 'reading' }
  | { step: 'importing'; progress: number }
  | { step: 'ready'; match: Match; report: Report | null }
  /** The file is there, but it can't be used. */
  | { step: 'damaged' }
  /** The file is not there, and nobody can import it. */
  | { step: 'missing' }
  | { step: 'failed'; problem: string };

/** Opens a match. If it was never imported, that happens first. */
export function useMatch(id: string, canImport: boolean, onImported: () => void): { state: MatchState; importAgain: () => void } {
  const [state, setState] = useState<MatchState>({ step: 'reading' });
  const [again, setAgain] = useState(0);

  useEffect(() => {
    const stop = new AbortController();
    const show = (next: MatchState) => {
      if (!stop.signal.aborted) setState(next);
    };

    const open = async () => {
      const match = await loadMatch(id);
      const report = await loadReport(id).catch(() => null);
      show({ step: 'ready', match, report });
    };

    const run = async () => {
      show({ step: 'reading' });
      try {
        if (again) throw new LoadError('missing');
        await open();
        return;
      } catch (error) {
        const failure = error instanceof LoadError ? error.failure : 'damaged';
        if (failure === 'damaged') return show({ step: 'damaged' });
        if (failure === 'offline') return show({ step: 'failed', problem: 'The match file could not be loaded. Check that CloudVision is still running.' });
        if (!canImport) return show({ step: 'missing' });
      }
      show({ step: 'importing', progress: 0 });
      const job = await importMatch(id, (progress) => show({ step: 'importing', progress }), stop.signal);
      if (stop.signal.aborted) return;
      if (job.state !== 'done') return show({ step: 'failed', problem: job.problem ?? 'The import failed.' });
      await open().catch(() => show({ step: 'damaged' }));
      onImported();
    };

    void run();
    return () => stop.abort();
    // `onImported` only refreshes the list, so a new one must not start over.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [id, canImport, again]);

  // A retry belongs to one match only.
  useEffect(() => setAgain(0), [id]);

  return { state, importAgain: useCallback(() => setAgain((n) => n + 1), []) };
}
