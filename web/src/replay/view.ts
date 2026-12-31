import type { Drawing, Match, MinimapPlace, Spot } from '../data/types';

/** On GRID's axes. On screen, x points up and y points right, like on the minimap in the game. */
export interface Bounds {
  minX: number;
  minY: number;
  maxX: number;
  maxY: number;
}

/** How the map lies on the screen. Everything that shows a position goes through `at`. */
export interface View {
  width: number;
  height: number;
  /** Pixels per centimeter. */
  scale: number;
  at: (spot: Spot) => [left: number, top: number];
  /** The same for paths that were written with `path`. */
  transform: string;
}

/** Room for marks at the edge of the map, in pixels. */
const MARGIN = 18;

/** Show these bounds as large as possible, in the middle. */
export function fit(bounds: Bounds, width: number, height: number): View {
  const across = Math.max(1, bounds.maxY - bounds.minY);
  const up = Math.max(1, bounds.maxX - bounds.minX);
  const scale = Math.max(1e-4, Math.min((width - 2 * MARGIN) / across, (height - 2 * MARGIN) / up));
  const left = (width - across * scale) / 2 - bounds.minY * scale;
  const top = (height - up * scale) / 2 + bounds.maxX * scale;
  return { width, height, scale, at: ([x, y]) => [left + y * scale, top - x * scale], transform: `translate(${left} ${top}) scale(${scale})` };
}

/** The part of the world to show: the drawn map, or whatever else is known. */
export function boundsOf(drawing: Drawing | null, place: MinimapPlace | null, match: Match): Bounds {
  const spots = drawing?.outline.flat() ?? [];
  if (spots.length) {
    const xs = spots.map((s) => s[0]);
    const ys = spots.map((s) => s[1]);
    return { minX: Math.min(...xs), minY: Math.min(...ys), maxX: Math.max(...xs), maxY: Math.max(...ys) };
  }
  if (place) return { minX: place.top - place.height, minY: place.left, maxX: place.top, maxY: place.left + place.width };
  const [minX, minY, maxX, maxY] = match.bounds ?? [-5000, -5000, 5000, 5000];
  return { minX, minY, maxX, maxY };
}

const point = ([x, y]: Spot) => `${y} ${-x}`;
export const line = (spots: Spot[]) => `M${spots.map(point).join('L')}`;
export const path = (rings: Spot[][]) => rings.map((ring) => `${line(ring)}Z`).join('');
