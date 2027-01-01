import { useEffect, useState } from 'react';

/** A file of counts for one match: undefined while it loads, and null if it is not there. `load` must stay the same function. */
export function useCounts<T>(id: string, load: (id: string) => Promise<T>): T | null | undefined {
  const [found, setFound] = useState<{ id: string; counts: T | null }>();
  useEffect(() => {
    let wanted = true;
    const show = (counts: T | null) => {
      if (wanted) setFound({ id, counts });
    };
    void load(id).then(show, () => show(null));
    return () => {
      wanted = false;
    };
  }, [id, load]);
  return found?.id === id ? found.counts : undefined;
}
