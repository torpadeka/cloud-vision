import { useEffect, useState } from 'react';
import { loadSiteChances } from '../data/load';
import type { SiteChances } from '../data/types';

/** The values for one match: undefined while they load, and null where there is no meter. */
export function useSiteChances(id: string): SiteChances | null | undefined {
  const [found, setFound] = useState<{ id: string; chances: SiteChances | null }>();
  useEffect(() => {
    let wanted = true;
    // A missing or damaged file only means that there is no meter.
    void loadSiteChances(id).then(
      (chances) => wanted && setFound({ id, chances }),
      () => wanted && setFound({ id, chances: null }),
    );
    return () => {
      wanted = false;
    };
  }, [id]);
  return found?.id === id ? found.chances : undefined;
}
