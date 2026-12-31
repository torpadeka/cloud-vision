import { useEffect, useState } from 'react';
import { loadSiteChances } from '../data/load';
import type { SiteChances } from '../data/types';

/** The values for one match. Null while it loads, and where there is no meter. */
export function useSiteChances(id: string): SiteChances | null {
  const [found, setFound] = useState<SiteChances | null>(null);
  useEffect(() => {
    let wanted = true;
    // A missing or damaged file only means that there is no meter.
    void loadSiteChances(id).then(
      (chances) => wanted && setFound(chances),
      () => wanted && setFound(null),
    );
    return () => {
      wanted = false;
    };
  }, [id]);
  return found?.id === id ? found : null;
}
