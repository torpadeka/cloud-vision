import { useEffect, useState } from 'react';
import { loadWinChances } from '../data/load';
import type { WinChances } from '../data/types';

const AGAIN = 5000;

/** The key rounds of one match: undefined while they load, and null where there are none. With `wait`, it keeps asking. */
export function useWinChances(id: string, wait: boolean): WinChances | null | undefined {
  const [found, setFound] = useState<{ id: string; chances: WinChances | null }>();
  useEffect(() => {
    let wanted = true;
    let later: ReturnType<typeof setTimeout>;
    const show = (chances: WinChances | null) => {
      if (!wanted) return;
      setFound({ id, chances });
      if (!chances && wait) later = setTimeout(ask, AGAIN);
    };
    const ask = () => void loadWinChances(id).then(show, () => show(null));
    ask();
    return () => {
      wanted = false;
      clearTimeout(later);
    };
  }, [id, wait]);
  return found?.id === id ? found.chances : undefined;
}
