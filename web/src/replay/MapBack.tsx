import { memo, useEffect, useId, useMemo, useRef, useSyncExternalStore } from 'react';
import type { Drawing, MinimapPlace, Spot, Surface } from '../data/types';
import { fromHex, recolor } from './recolor';
import type { FlatMap } from './useFlatMap';
import { line, path, type View } from './view';

/** Riot's own words, with our name in them. */
export const RIOT_NOTICE =
  "CloudVision isn't endorsed by Riot Games and doesn't reflect the views or opinions of Riot Games or anyone officially involved in producing or managing Riot Games properties. " +
  'Riot Games, and all associated properties are trademarks or registered trademarks of Riot Games, Inc.';

/** The map behind the players: Riot's minimap, or our own drawing where there is none. */
export const MapBack = memo(function MapBack({ flat, view }: { flat: FlatMap; view: View }) {
  const { drawing, minimap } = flat;
  return (
    <>
      {minimap ? <Minimap place={minimap.place} image={minimap.image} view={view} /> : drawing && <OwnDrawing drawing={drawing} view={view} />}
      {drawing && <Labels drawing={drawing} view={view} />}
    </>
  );
});

const DARK = '(prefers-color-scheme: dark)';
const onTheme = (changed: () => void) => {
  const dark = window.matchMedia?.(DARK);
  dark?.addEventListener('change', changed);
  return () => dark?.removeEventListener('change', changed);
};

function Minimap({ place, image, view }: { place: MinimapPlace; image: ImageBitmap; view: View }) {
  const canvas = useRef<HTMLCanvasElement>(null);
  const dark = useSyncExternalStore(onTheme, () => !!window.matchMedia?.(DARK).matches);
  // `dark` is not used inside, but the colors that are read there change with it.
  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(() => {
    const pen = canvas.current?.getContext('2d', { willReadFrequently: true });
    if (!canvas.current || !pen) return;
    const style = getComputedStyle(canvas.current);
    const color = (name: string) => {
      // The build may shorten a color, such as #ffffff to #fff. The canvas always gives back six digits.
      pen.fillStyle = style.getPropertyValue(`--map-${name}`);
      return fromHex(String(pen.fillStyle));
    };
    pen.clearRect(0, 0, image.width, image.height);
    pen.drawImage(image, 0, 0);
    const all = pen.getImageData(0, 0, image.width, image.height);
    recolor(all.data, { floor: color('floor'), raised: color('raised'), site: color('site'), line: color('line') });
    pen.putImageData(all, 0, 0);
  }, [image, dark]);
  const [left, top] = view.at([place.top, place.left]);
  return (
    <canvas
      ref={canvas}
      className="minimap"
      width={image.width}
      height={image.height}
      style={{ left, top, width: place.width * view.scale, height: place.height * view.scale }}
      aria-hidden="true"
    />
  );
}

/** Between the color of the lowest and the highest floor. */
const tone = (height: number) => `color-mix(in srgb, var(--map-top) ${Math.round(height * 100)}%, var(--map-floor))`;

function OwnDrawing({ drawing, view }: { drawing: Drawing; view: View }) {
  const id = useId();
  const shape = useMemo(() => {
    const outline = path(drawing.outline);
    return (
      <>
        <path className="floor" d={outline} />
        {drawing.surfaces.map((s, n) => (
          <Part key={n} surface={s} id={`${id}${n}`} />
        ))}
        <path className="ledge" d={drawing.ledges.map(line).join('')} />
        <path className="wall" d={outline} />
      </>
    );
  }, [drawing, id]);
  return (
    <svg className="own" width={view.width} height={view.height} aria-hidden="true">
      <g transform={view.transform}>{shape}</g>
    </svg>
  );
}

function Part({ surface, id }: { surface: Surface; id: string }) {
  const d = path(surface.rings);
  if (surface.kind === 'floor') return <path className="level" d={d} style={{ fill: tone(surface.height), stroke: tone(surface.height) }} />;
  if (surface.kind !== 'ramp') return <path className={surface.kind} d={d} />;
  const [y1, x1] = surface.foot;
  const [y2, x2] = surface.top;
  return (
    <>
      <linearGradient id={id} gradientUnits="userSpaceOnUse" x1={x1} y1={-y1} x2={x2} y2={-y2}>
        <stop offset="0" style={{ stopColor: tone(surface.low) }} />
        <stop offset="1" style={{ stopColor: tone(surface.high) }} />
      </linearGradient>
      <path className="level" d={d} style={{ fill: `url(#${id})`, stroke: `url(#${id})` }} />
    </>
  );
}

/** Sizes in pixels: the width of a letter, and how much room a line needs. */
const LETTER = 6.8;
const LINE = 17;
const SITE = 15;

/** The letters of the sites, and every place name that has room. Names never cover each other. */
export function placeLabels(drawing: Pick<Drawing, 'sites' | 'names'>, view: Pick<View, 'at'>): { name: string; left: number; top: number }[] {
  const taken = drawing.sites.map((s) => ({ at: view.at(s.pos), half: SITE, line: 2 * SITE }));
  const placed: { name: string; left: number; top: number }[] = [];
  for (const { name, pos } of drawing.names) {
    const at = view.at(pos);
    const half = (name.length * LETTER) / 2;
    if (taken.some((t) => Math.abs(t.at[0] - at[0]) < t.half + half && Math.abs(t.at[1] - at[1]) < Math.max(LINE, t.line / 2 + LINE / 2))) continue;
    taken.push({ at, half, line: LINE });
    placed.push({ name, left: at[0], top: at[1] });
  }
  return placed;
}

function Labels({ drawing, view }: { drawing: Drawing; view: View }) {
  const letter = (name: string, pos: Spot) => {
    const [x, y] = view.at(pos);
    return (
      <text key={`site ${name}`} className="site" x={x} y={y}>
        {name}
      </text>
    );
  };
  return (
    <svg className="labels" width={view.width} height={view.height} aria-hidden="true">
      {drawing.sites.map((s) => letter(s.name, s.pos))}
      {placeLabels(drawing, view).map((l) => (
        <text key={l.name} x={l.left} y={l.top}>
          {l.name}
        </text>
      ))}
    </svg>
  );
}
