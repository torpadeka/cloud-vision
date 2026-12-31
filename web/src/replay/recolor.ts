export type Color = [red: number, green: number, blue: number];

/** The app's colors for a flat map. See `replay.css`. */
export interface MapColors {
  floor: Color;
  raised: Color;
  site: Color;
  line: Color;
}

/** Riot's gray for normal floor, raised floor and lines. */
const FLOOR = 118;
const RAISED = 150;
const LINE = 255;
/** Riot's sites are yellow: their blue is this much lower than their red. */
const YELLOW = 34;

const mix = (a: Color, b: Color, share: number): Color => [a[0] + (b[0] - a[0]) * share, a[1] + (b[1] - a[1]) * share, a[2] + (b[2] - a[2]) * share];
const share = (value: number, from: number, to: number) => Math.min(1, Math.max(0, (value - from) / (to - from)));

/**
 * Paint Riot's minimap in the app's colors, in place. Only the two teams may be blue and orange, so
 * nothing on the map keeps a color of its own. Clear pixels stay clear.
 */
export function recolor(pixels: Uint8ClampedArray, colors: MapColors): void {
  for (let i = 0; i < pixels.length; i += 4) {
    if (!pixels[i + 3]) continue;
    const red = pixels[i] ?? 0;
    const green = pixels[i + 1] ?? 0;
    const blue = pixels[i + 2] ?? 0;
    let made: Color;
    if (green - red > 30) made = colors.line; // the teleporters on Bind
    else {
      const gray = (red + green) / 2;
      made = gray <= RAISED ? mix(colors.floor, colors.raised, share(gray, FLOOR, RAISED)) : mix(colors.raised, colors.line, share(gray, RAISED, LINE));
      // A site's own gray is as high as raised floor, so its tint replaces that color.
      if (gray <= RAISED + 10) made = mix(made, colors.site, share(red - blue, 0, YELLOW));
    }
    pixels[i] = made[0];
    pixels[i + 1] = made[1];
    pixels[i + 2] = made[2];
  }
}

/** "#e4e4ea" as numbers. Always six digits. */
export function fromHex(text: string): Color {
  const n = Number.parseInt(text.slice(1), 16);
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
}
