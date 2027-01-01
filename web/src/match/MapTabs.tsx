import type { Series } from '../data/types';
import { mapName } from '../data/words';

interface Props {
  series: Series;
  /** ID of the game on screen. */
  open: string;
  canImport: boolean;
  to: (id: string) => string;
}

/** The maps of a match. Opening one that was never read starts its import. */
export function MapTabs({ series, open, canImport, to }: Props) {
  return (
    <nav className="seg tabs" aria-label="Maps of this match">
      {series.games.map((g) => {
        const text = `${mapName(g.map)}${g.score ? ` ${g.score.join(':')}` : ''}`;
        return g.whyNot ? (
          <span key={g.id} aria-disabled="true" title={g.whyNot}>
            {text}
          </span>
        ) : (
          <a key={g.id} href={to(g.id)} aria-current={g.id === open ? 'page' : undefined}>
            {text}
            {canImport && !g.ready && <small> not imported yet</small>}
          </a>
        );
      })}
    </nav>
  );
}
