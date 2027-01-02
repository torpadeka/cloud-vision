import { type KeyboardEvent, type MouseEvent, type PointerEvent, useMemo, useRef } from 'react';
import { abilityOf } from '../data/abilities';
import type { LineupSpot, RepeatedAbility, Spot } from '../data/types';
import { count, mapName } from '../data/words';
import { ConfirmedMark } from '../replay/ConfirmedMark';
import { MapBack } from '../replay/MapBack';
import { SLACK, useCamera } from '../replay/useCamera';
import type { FlatMap } from '../replay/useFlatMap';
import { useStageBox } from '../replay/useStageBox';
import { boundsOf, type View, visible } from '../replay/view';
import { ZoomButtons } from '../replay/ZoomButtons';
import { placeOf } from './words';

/** Pixels at any zoom, so the end of the line can't look like a landing. */
const AIM = 64;
/** Centimeters that an arrow key moves a mark, without and with Shift. */
const NUDGE = 50;
const LEAP = 500;
/** On screen, GRID's x points up and y points right. */
const WAYS: Record<string, Spot> = { ArrowUp: [1, 0], ArrowDown: [-1, 0], ArrowLeft: [0, -1], ArrowRight: [0, 1] };

interface Props {
  map: string;
  flat: FlatMap;
  ability: RepeatedAbility | undefined;
  /** The number of the chosen spot, from 1. */
  chosen: number;
  shape: 'one' | 'two';
  onChoose: (spot: number) => void;
  /** Set while the landing of the chosen spot is being marked. Then a click marks and chooses nothing. */
  marking: { at: Spot | null; onMark: (at: Spot) => void } | null;
}

/** Where the player stood for each spot of one ability, numbered like in the list. */
export function LineupMap({ map, flat, ability, chosen, shape, onChoose, marking }: Props) {
  const { box, size } = useStageBox();
  const bounds = useMemo(() => boundsOf(flat.drawing, flat.minimap?.place ?? null, { bounds: null }), [flat]);
  const { view, dragging, handlers, reveal, zoomIn, zoomOut, whole } = useCamera(box, bounds, size);
  const pressed = useRef<[number, number]>([0, 0]);
  const picked = ability?.spots[chosen - 1];
  const exact = marking ? marking.at : picked?.confirmed?.at;
  const spots = ability?.spots.map((spot, i) => ({ spot, n: i + 1 })) ?? [];
  // The chosen one comes last, so it lies on top.
  const inOrder = [...spots].sort((a, b) => Number(a.n === chosen) - Number(b.n === chosen) || b.n - a.n);
  const aims = ability && abilityOf(ability.ability).landing !== 'not_possible';
  return (
    <div
      ref={box}
      className={`stage${view.zoom > 1 ? ' close' : ''}${dragging ? ' dragging' : ''}${marking ? ' marking' : ''}`}
      role="group"
      aria-label={`Map of ${mapName(map)}`}
      aria-description={marking ? 'Click where it landed, or move the mark with the arrow keys' : undefined}
      tabIndex={0}
      {...handlers}
      onPointerDown={(e: PointerEvent) => {
        pressed.current = [e.clientX, e.clientY];
        handlers.onPointerDown(e);
      }}
      onClick={mark}
      onKeyDown={nudge}
    >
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
              role="button" tabIndex={marking ? -1 : 0} aria-label={text} aria-pressed={n === chosen} aria-disabled={marking ? true : undefined} onClick={marking ? undefined : () => onChoose(n)}
              onKeyDown={(e) => {
                if (marking || (e.key !== 'Enter' && e.key !== ' ')) return;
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
        {exact && <ConfirmedMark at={exact} team={shape} view={view} label={marking ? 'Your mark' : undefined} />}
      </svg>
      <ZoomButtons zoomIn={zoomIn} zoomOut={zoomOut} whole={whole} />
    </div>
  );

  function mark(e: MouseEvent<HTMLDivElement>) {
    if (!marking || (e.target instanceof Element && e.target.closest('.zoom'))) return;
    // The camera only counts a drag on a closer look. On the whole map, a hand that moved didn't click either.
    if (e.detail > 0 && Math.hypot(e.clientX - pressed.current[0], e.clientY - pressed.current[1]) > SLACK) return;
    const { left, top } = e.currentTarget.getBoundingClientRect();
    const [x, y] = view.spot([e.clientX - left, e.clientY - top]);
    marking.onMark([Math.round(x), Math.round(y)]);
  }

  /** The arrow keys move the mark, from where the player stood, and not the map. */
  function nudge(e: KeyboardEvent<HTMLDivElement>) {
    const way = WAYS[e.key];
    if (!marking || !picked || !way || e.target !== e.currentTarget || e.ctrlKey || e.metaKey || e.altKey) return handlers.onKeyDown(e);
    e.preventDefault();
    const [x, y] = marking.at ?? [picked.pos[0], picked.pos[1]];
    const step = e.shiftKey ? LEAP : NUDGE;
    const at: Spot = [Math.round(x) + way[0] * step, Math.round(y) + way[1] * step];
    marking.onMark(at);
    reveal([at]);
  }
}

/** Straight up or down has no direction on a flat map, so the line gets shorter with it. */
function aimLine(view: View, { pos, view: aim }: LineupSpot): string {
  const length = Math.hypot(...aim) || 1;
  const [x, y] = view.at([pos[0], pos[1]]);
  // On screen, GRID's x points up and y points right.
  return `M${x.toFixed(1)} ${y.toFixed(1)}L${(x + (aim[1] / length) * AIM).toFixed(1)} ${(y - (aim[0] / length) * AIM).toFixed(1)}`;
}
