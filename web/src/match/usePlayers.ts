import { useEffect, useState } from 'react';
import { loadPlayers } from '../data/load';
import type { PlayerCounts, WinChances } from '../data/types';

/** What each player did: undefined while it loads, and null if it is not there. Swing needs the win chance, so this waits for that answer and asks again when the chance arrives later. */
export function usePlayers(id: string, chances: WinChances | null | undefined): PlayerCounts | null | undefined {
  const [found, setFound] = useState<{ id: string; counts: PlayerCounts | null }>();
  const asked = chances !== undefined;
  const arrived = !!chances;
  useEffect(() => {
    if (!asked) return;
    let wanted = true;
    const show = (counts: PlayerCounts | null) => {
      if (wanted) setFound({ id, counts });
    };
    void loadPlayers(id).then(show, () => show(null));
    return () => {
      wanted = false;
    };
  }, [id, asked, arrived]);
  return found?.id === id ? found.counts : undefined;
}
