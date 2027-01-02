import { useEffect, useState } from 'react';
import { importMatch, LoadError, loadLineups } from '../data/load';
import type { Lineups } from '../data/types';
import type { Played } from './asked';

type Ready = { step: 'ready'; lineups: Lineups; /** Games that could not be read, with the reason. */ failed: { id: string; why: string }[] };
export type LineupsState =
  | { step: 'counting' }
  | { step: 'importing'; /** Of all games that are read for the first time. */ progress: number; games: number }
  | Ready
  | { step: 'failed'; problem: string };

/** What the team repeats over these games. Games that were never opened are imported first. */
export function useLineups(team: string, games: Played[], canImport: boolean, onImported: () => void): { state: LineupsState; /** The last counts of this team, to show until new ones are there. */ last: Ready | null; tryAgain: () => void; /** Count the games on screen again, and show nothing until that is done. */ recount: () => void } {
  const ids = games.map(({ game }) => game.id).sort();
  const key = [team, ...ids].join(' ');
  const [found, setFound] = useState<{ key: string; state: LineupsState } | null>(null);
  const [last, setLast] = useState<Ready | null>(null);
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    if (ids.length < 2) return;
    const stop = new AbortController();
    const show = (state: LineupsState) => {
      if (stop.signal.aborted) return;
      setFound({ key, state });
      if (state.step === 'ready') setLast(state);
    };

    const run = async () => {
      show({ step: 'counting' });
      try {
        return show({ step: 'ready', lineups: await loadLineups(team, ids), failed: [] });
      } catch (error) {
        const missing = error instanceof LoadError && error.failure === 'missing';
        if (!missing) return show({ step: 'failed', problem: 'The lineups could not be loaded. Check that CloudVision is still running.' });
        if (!canImport) return show({ step: 'failed', problem: 'The lineups of these games were not saved with this page.' });
      }

      const waiting = games.filter(({ game }) => !game.ready).map(({ game }) => game.id);
      const shares = new Map(waiting.map((id) => [id, 0]));
      const tell = (id: string, share: number) => {
        shares.set(id, share);
        show({ step: 'importing', progress: [...shares.values()].reduce((sum, s) => sum + s, 0) / shares.size, games: shares.size });
      };
      const failed: { id: string; why: string }[] = [];
      await Promise.all(waiting.map(async (id) => {
        tell(id, 0);
        const job = await importMatch(id, (share) => tell(id, share), stop.signal);
        tell(id, 1);
        if (job.state !== 'done') failed.push({ id, why: job.problem ?? 'The import failed.' });
      }));
      if (stop.signal.aborted) return;
      const read = ids.filter((id) => !failed.some((f) => f.id === id));
      if (read.length < 2) return show({ step: 'failed', problem: `Lineups need at least 2 games, and only ${read.length} could be read. ${failed[0]?.why ?? ''}` });
      show({ step: 'counting' });
      await loadLineups(team, read).then(
        (lineups) => show({ step: 'ready', lineups, failed }),
        () => show({ step: 'failed', problem: 'The lineups could not be counted. Import the games again, then try once more.' }),
      );
      if (waiting.length && !stop.signal.aborted) onImported();
    };

    void run();
    return () => stop.abort();
    // `key` stands for the team and the games. A fresh match list has the same ones, and must not start over.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key, canImport, attempt]);

  const recount = () => {
    if (!last) return setAttempt((n) => n + 1);
    loadLineups(team, last.lineups.games).then(
      (lineups) => {
        const next = { ...last, lineups };
        setFound((now) => (now?.key === key ? { key, state: next } : now));
        setLast((now) => (now === last ? next : now));
      },
      () => setAttempt((n) => n + 1),
    );
  };

  return { state: found?.key === key ? found.state : { step: 'counting' }, last: last?.lineups.team === team ? last : null, tryAgain: () => setAttempt((n) => n + 1), recount };
}
