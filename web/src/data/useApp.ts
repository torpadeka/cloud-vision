import { useCallback, useEffect, useState } from 'react';
import { loadCatalog, loadStatus } from './load';
import type { Catalog, Status } from './types';

export type App =
  | { state: 'loading' }
  | { state: 'failed' }
  /** Without a status there is no server, so the page only reads. */
  | { state: 'ready'; catalog: Catalog; status: Status | null };

const busy = (status: Status | null) => status?.samples.state === 'waiting' || status?.samples.state === 'running';

/** The list of matches and what the server can do. */
export function useApp(): { app: App; reload: () => void } {
  const [app, setApp] = useState<App>({ state: 'loading' });

  const reload = useCallback(async () => {
    try {
      const [status, catalog] = await Promise.all([loadStatus(), loadCatalog()]);
      setApp({ state: 'ready', catalog, status });
    } catch {
      setApp({ state: 'failed' });
    }
  }, []);

  useEffect(() => void reload(), [reload]);

  // While the server creates the made-up matches, ask again until they are there.
  const status = app.state === 'ready' ? app.status : null;
  useEffect(() => {
    if (!busy(status)) return;
    const timer = setTimeout(async () => {
      const now = await loadStatus();
      if (busy(now)) setApp((old) => (old.state === 'ready' ? { ...old, status: now } : old));
      else void reload();
    }, 400);
    return () => clearTimeout(timer);
  }, [status, reload]);

  return { app, reload };
}
