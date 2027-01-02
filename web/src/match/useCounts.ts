import { useEffect, useState } from 'react';

/** A file of counts for one match: undefined while it loads, and null if it is not there. `load` must stay the same function.
 * A new `version` loads it again, and the old counts stay until then. */
export function useCounts<T>(id: string, load: (id: string) => Promise<T>, version = 0): T | null | undefined {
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
  }, [id, load, version]);
  return found?.id === id ? found.counts : undefined;
}
