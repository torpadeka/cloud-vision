import { useMemo } from 'react';
import type { Match, Spot } from '../data/types';
import { count, mapName } from '../data/words';
import { placeOf } from '../lineups/words';
import { aimOf } from '../replay/events';
import { LandingMark } from '../replay/LandingMark';
import { MapBack } from '../replay/MapBack';
import { useCamera } from '../replay/useCamera';
import type { FlatMap } from '../replay/useFlatMap';
import { useStageBox } from '../replay/useStageBox';
import { boundsOf, type View, visible } from '../replay/view';
import { ZoomButtons } from '../replay/ZoomButtons';
import { nameOfThrow, watchOf } from './rows';
import { type Picture, type Square, SQUARE, stepOf, STEPS, type Throw } from './throws';

/** Pixels at any zoom, so the end of the line can't look like a landing. */
const AIM = 36;

/** The place most of these throws came from. */
export const placeOfSquare = ({ throws }: Square) => placeOf({ place: byCount(throws.map((one) => one.place))[0] ?? null });

/** Each value once, the most frequent first. */
export function byCount<T>(all: T[]): T[] {
  const times = new Map<T, number>();
  for (const one of all) times.set(one, (times.get(one) ?? 0) + 1);
  return [...times].sort((a, b) => b[1] - a[1]).map(([one]) => one);
}

interface Props {
  match: Match;
  flat: FlatMap;
  picture: Picture;
  /** The ID of a clicked square. Throws are links, and landings can't be clicked. */
  onPick?: (id: string) => void;
}

export function FlatHeat({ match, flat, picture, onPick }: Props) {
  const { box, size } = useStageBox();
  const bounds = useMemo(() => boundsOf(flat.drawing, flat.minimap?.place ?? null, match), [flat, match]);
  const { view, dragging, handlers, zoomIn, zoomOut, whole } = useCamera(box, bounds, size);
  return (
    <div ref={box} className={`stage${view.zoom > 1 ? ' close' : ''}${dragging ? ' dragging' : ''}`} role="group" aria-label={`Map of ${mapName(match.map)}`} tabIndex={0} {...handlers}>
      <MapBack flat={flat} view={view} />
      <svg className="marks" width={view.width} height={view.height}>
        {picture.kind === 'squares' && <Squares squares={picture.squares} chosen={picture.chosen} view={view} onPick={onPick} />}
        {picture.kind === 'landings' && picture.landed.map(({ one, estimate }) => <LandingMark key={one.id} estimate={estimate} team="ink" view={view} />)}
        {picture.kind === 'throws' && <Dots match={match} throws={picture.throws} team={picture.team} view={view} />}
      </svg>
      <ZoomButtons zoomIn={zoomIn} zoomOut={zoomOut} whole={whole} />
    </div>
  );
}

function Squares({ squares, chosen, view, onPick }: { squares: Square[]; chosen: string | undefined; view: View; onPick: Props['onPick'] }) {
  const side = SQUARE * view.scale;
  // The chosen one comes last, so its ring lies on top.
  return [...squares].sort((a, b) => Number(a.id === chosen) - Number(b.id === chosen)).map((square) => {
    const at = view.at(square.middle);
    if (!visible(view, at)) return null;
    const many = square.throws.length;
    const text = `${placeOfSquare(square)}, ${count(many, 'throw')}`;
    return (
      <g
        key={square.id} className={`heat step-${stepOf(many)}`} transform={`translate(${at[0].toFixed(1)} ${at[1].toFixed(1)})`}
        role="button" tabIndex={0} aria-label={text} aria-pressed={square.id === chosen} onClick={() => onPick?.(square.id)}
        onKeyDown={(e) => {
          if (e.key !== 'Enter' && e.key !== ' ') return;
          e.preventDefault();
          onPick?.(square.id);
        }}
      >
        <title>{text}</title>
        <rect x={(1 - side) / 2} y={(1 - side) / 2} width={Math.max(1, side - 1)} height={Math.max(1, side - 1)} />
        <rect className="ring" x={-side / 2 - 2} y={-side / 2 - 2} width={side + 4} height={side + 4} />
        {/* Small squares get small numbers, so two digits still fit. */}
        {many >= STEPS[1] && <text style={{ fontSize: Math.min(13, side * 0.7) }}>{many}</text>}
      </g>
    );
  });
}

function Dots({ match, throws, team, view }: { match: Match; throws: Throw[]; team: 'one' | 'two'; view: View }) {
  return (
    <>
      {throws.map((one) => {
        const aim = aimLine(view, one);
        return aim && <path key={one.id} className="aim" d={aim} />;
      })}
      {throws.map((one) => {
        const [x, y] = view.at(one.spot);
        if (!visible(view, [x, y])) return null;
        const text = nameOfThrow(match, one);
        return (
          <a key={one.id} className={`thrown ${team}`} href={watchOf(match, one)} aria-label={text}>
            <g transform={`translate(${x.toFixed(1)} ${y.toFixed(1)})`}>
              <title>{text}</title>
              {team === 'one' ? <circle r="6" /> : <rect x="-5.5" y="-5.5" width="11" height="11" rx="2" />}
            </g>
          </a>
        );
      })}
    </>
  );
}

/** Straight up or down has no direction on a flat map, so the line gets shorter with it. */
function aimLine(view: View, { spot, cast }: { spot: Spot } & Pick<Throw, 'cast'>): string | null {
  const aim = aimOf(cast);
  if (!aim) return null;
  const length = Math.hypot(...aim) || 1;
  const [x, y] = view.at(spot);
  // On screen, GRID's x points up and y points right.
  return `M${x.toFixed(1)} ${y.toFixed(1)}L${(x + (aim[1] / length) * AIM).toFixed(1)} ${(y - (aim[0] / length) * AIM).toFixed(1)}`;
}
