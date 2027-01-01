import { useMemo } from 'react';
import { abilityOf } from '../data/abilities';
import type { LineupSpot, RepeatedAbility } from '../data/types';
import { count, mapName } from '../data/words';
import { MapBack } from '../replay/MapBack';
import { useCamera } from '../replay/useCamera';
import type { FlatMap } from '../replay/useFlatMap';
import { useStageBox } from '../replay/useStageBox';
import { boundsOf, type View, visible } from '../replay/view';
import { ZoomButtons } from '../replay/ZoomButtons';
import { placeOf } from './words';

/** Pixels at any zoom, so the end of the line can't look like a landing. */
const AIM = 64;

interface Props {
  map: string;
  flat: FlatMap;
  ability: RepeatedAbility | undefined;
  /** The number of the chosen spot, from 1. */
  chosen: number;
  shape: 'one' | 'two';
  onChoose: (spot: number) => void;
}

/** Where the player stood for each spot of one ability, numbered like in the list. */
export function LineupMap({ map, flat, ability, chosen, shape, onChoose }: Props) {
  const { box, size } = useStageBox();
  const bounds = useMemo(() => boundsOf(flat.drawing, flat.minimap?.place ?? null, { bounds: null }), [flat]);
  const { view, dragging, handlers, zoomIn, zoomOut, whole } = useCamera(box, bounds, size);
  const spots = ability?.spots.map((spot, i) => ({ spot, n: i + 1 })) ?? [];
  // The chosen one comes last, so it lies on top.
  const inOrder = [...spots].sort((a, b) => Number(a.n === chosen) - Number(b.n === chosen) || b.n - a.n);
  const aims = ability && abilityOf(ability.ability).landing !== 'not_possible';
  return (
    <div ref={box} className={`stage${view.zoom > 1 ? ' close' : ''}${dragging ? ' dragging' : ''}`} role="group" aria-label={`Map of ${mapName(map)}`} tabIndex={0} {...handlers}>
      <MapBack flat={flat} view={view} />
      <svg className="marks" width={view.width} height={view.height}>
        {/* Several spots can be in one place and differ only in the aim, so each has its line. */}
        {aims && inOrder.map(({ spot, n }) => <path key={n} className={`lineup-aim${n === chosen ? ' chosen' : ''}`} d={aimLine(view, spot)} />)}
        {inOrder.map(({ spot, n }) => {
          const at = view.at([spot.pos[0], spot.pos[1]]);
          if (!visible(view, at)) return null;
          const text = `Spot ${n}: ${placeOf(spot)}, ${count(spot.rounds, 'round')}`;
          return (
            <g
              key={n} className={`spot ${shape}${n === chosen ? ' chosen' : ''}`} transform={`translate(${at[0].toFixed(1)} ${at[1].toFixed(1)})`}
              role="button" tabIndex={0} aria-label={text} aria-pressed={n === chosen} onClick={() => onChoose(n)}
              onKeyDown={(e) => {
                if (e.key !== 'Enter' && e.key !== ' ') return;
                e.preventDefault();
                onChoose(n);
              }}
            >
              <title>{text}</title>
              {ability?.side === 'attack' ? <circle r="12" /> : <rect x="-11" y="-11" width="22" height="22" rx="4" />}
              <text>{n}</text>
            </g>
          );
        })}
      </svg>
      <ZoomButtons zoomIn={zoomIn} zoomOut={zoomOut} whole={whole} />
    </div>
  );
}

/** Straight up or down has no direction on a flat map, so the line gets shorter with it. */
function aimLine(view: View, { pos, view: aim }: LineupSpot): string {
  const length = Math.hypot(...aim) || 1;
  const [x, y] = view.at([pos[0], pos[1]]);
  // On screen, GRID's x points up and y points right.
  return `M${x.toFixed(1)} ${y.toFixed(1)}L${(x + (aim[1] / length) * AIM).toFixed(1)} ${(y - (aim[0] / length) * AIM).toFixed(1)}`;
}
