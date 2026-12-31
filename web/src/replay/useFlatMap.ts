import { useEffect, useState } from 'react';
import { loadDrawing, loadMinimap } from '../data/load';
import type { Drawing, MinimapPlace } from '../data/types';

export interface FlatMap {
  /** Our own drawing, or null if the map was never built. */
  drawing: Drawing | null;
  /** Riot's image, or null if it isn't on this computer. */
  minimap: { place: MinimapPlace; image: ImageBitmap } | null;
}

/** What to draw behind the players. Null while it loads. A made-up map has no minimap to ask for. */
export function useFlatMap(name: string, madeUp: boolean): FlatMap | null {
  const [found, setFound] = useState<{ name: string; flat: FlatMap } | null>(null);
  useEffect(() => {
    let wanted = true;
    const minimap = async () => {
      const { place, image } = await loadMinimap(name);
      return { place, image: await createImageBitmap(image) };
    };
    // Any problem with one of them only means that the other is used.
    void Promise.all([loadDrawing(name).catch(() => null), madeUp ? null : minimap().catch(() => null)]).then(([drawing, image]) => {
      if (wanted) setFound({ name, flat: { drawing, minimap: image } });
    });
    return () => {
      wanted = false;
    };
  }, [name, madeUp]);
  return found?.name === name ? found.flat : null;
}
