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
  /** The other way around: what lies under this pixel. */
  spot: (at: [left: number, top: number]) => Spot;
  /** 1 is the whole map. */
  zoom: number;
  /** What lies in the middle of the picture. */
  center: Spot;
  /** The same for paths that were written with `path`. */
  transform: string;
}

/** Room for marks at the edge of the map, in pixels. */
const MARGIN = 18;

/** The whole map is 1. More than this only makes the minimap blurry. */
export const MAX_ZOOM = 6;

/** A closer look at one part of the map. */
export interface Camera {
  zoom: number;
  center: Spot;
}

/** Show these bounds as large as possible, in the middle, or the part that the camera looks at. */
export function fit(bounds: Bounds, width: number, height: number, camera: Camera | null = null): View {
  const across = Math.max(1, bounds.maxY - bounds.minY);
  const up = Math.max(1, bounds.maxX - bounds.minX);
  const zoom = camera?.zoom ?? 1;
  const scale = zoom * Math.max(1e-4, Math.min((width - 2 * MARGIN) / across, (height - 2 * MARGIN) / up));
  // The closer the look, the further the edge of the map can come in, so nothing stays stuck under the buttons.
  const room = scale * zoom;
  const center: Spot = [
    inside(camera?.center[0], bounds.minX, bounds.maxX, (height / 2 - MARGIN) / room),
    inside(camera?.center[1], bounds.minY, bounds.maxY, (width / 2 - MARGIN) / room),
  ];
  const left = width / 2 - center[1] * scale;
  const top = height / 2 + center[0] * scale;
  return {
    width,
    height,
    scale,
    zoom,
    center,
    at: ([x, y]) => [left + y * scale, top - x * scale],
    spot: ([x, y]) => [(top - y) / scale, (x - left) / scale],
    transform: `translate(${left} ${top}) scale(${scale})`,
  };
}

/** The middle of the picture on one axis, at least `half` away from both edges of the map. */
function inside(wanted: number | undefined, min: number, max: number, half: number): number {
  if (wanted === undefined || min + half >= max - half) return (min + max) / 2;
  return Math.min(max - half, Math.max(min + half, wanted));
}

/** Closer or further away. What lies under `at` stays there: the pointer, or the middle of the picture. */
export function zoomed(view: View, by: number, at: [number, number] = [view.width / 2, view.height / 2]): Camera | null {
  const zoom = Math.min(MAX_ZOOM, view.zoom * by);
  // Close to the whole map is the whole map, so small steps always arrive there.
  if (zoom < 1.01) return null;
  const [x, y] = view.spot(at);
  const less = view.zoom / zoom;
  return { zoom, center: [x + (view.center[0] - x) * less, y + (view.center[1] - y) * less] };
}

/** The map follows a hand that moves this many pixels. */
export function moved(view: View, right: number, down: number): Camera | null {
  if (view.zoom === 1) return null;
  return { zoom: view.zoom, center: view.spot([view.width / 2 - right, view.height / 2 - down]) };
}

/** Room around what a click in the list brings into the picture, in pixels. */
const ROOM = 48;

/** Show all of these spots. Nothing moves if they are in the picture already, and it only zooms out if they don't fit. */
export function showing(view: View, spots: Spot[]): Camera | null {
  const same = view.zoom === 1 ? null : { zoom: view.zoom, center: view.center };
  if (!same || !spots.length || spots.every((s) => visible(view, view.at(s)))) return same;
  const xs = spots.map((s) => s[0]);
  const ys = spots.map((s) => s[1]);
  const [minX, maxX, minY, maxY] = [Math.min(...xs), Math.max(...xs), Math.min(...ys), Math.max(...ys)];
  const fits = Math.min((view.width - 2 * ROOM) / ((maxY - minY) * view.scale), (view.height - 2 * ROOM) / ((maxX - minX) * view.scale));
  const zoom = Math.min(view.zoom, view.zoom * fits);
  return zoom < 1.01 ? null : { zoom, center: [(minX + maxX) / 2, (minY + maxY) / 2] };
}

export const visible = (view: View, [x, y]: [number, number]) => x >= 0 && y >= 0 && x <= view.width && y <= view.height;

/** The part of the world to show: the drawn map, or whatever else is known. */
export function boundsOf(drawing: Drawing | null, place: MinimapPlace | null, match: Pick<Match, 'bounds'>): Bounds {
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
