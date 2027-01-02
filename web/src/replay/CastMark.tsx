import type { AbilityType } from '../data/abilities';
import type { Cast, Vec3 } from '../data/types';
import { aimOf } from './events';

/** Points on two circles in turn, for stars. */
function star(points: number, outer: number, inner: number): string {
  const spots = Array.from({ length: points * 2 }, (_, i) => {
    const angle = (i * Math.PI) / points - Math.PI / 2;
    const far = i % 2 ? inner : outer;
    return `${(far * Math.cos(angle)).toFixed(1)} ${(far * Math.sin(angle)).toFixed(1)}`;
  });
  return `M${spots.join('L')}Z`;
}

/** Our own shapes, one per type. Each has room for the letter. */
export const SHAPES: Record<AbilityType, string> = {
  smoke: 'M-6.5-11A7.2 7.2 0 0 1 6.5-11 7.2 7.2 0 0 1 13 0 7.2 7.2 0 0 1 6.5 11 7.2 7.2 0 0 1-6.5 11 7.2 7.2 0 0 1-13 0 7.2 7.2 0 0 1-6.5-11Z',
  damage: star(12, 15.5, 11.5),
  flash: star(4, 18, 9.5),
  stun: 'M-7.5-13H7.5L15 0 7.5 13H-7.5L-15 0Z',
  recon: 'M-17 0Q0-23 17 0 0 23-17 0Z',
  trap: 'M0-20 18 11H-18Z',
  wall: 'M-17-11H17V11H-17Z',
  move: 'M-11 12.5V-8L0-18 11-8V12.5Z',
  heal: 'M-7-16H7V-7H16V7H7V16H-7V7H-16V-7H-7Z',
  ultimate: star(5, 19, 11),
  other: 'M-13 0A13 13 0 0 1 13 0 13 13 0 0 1-13 0Z',
};

/** The type as a shape, with the team's own shape inside. Not filled, so it never looks like a player. */
export function CastShape({ type, team, letter }: { type: AbilityType; team: 'one' | 'two'; letter?: string }) {
  return (
    <>
      <path className="type" d={SHAPES[type]} />
      {team === 'one' ? <circle className="grave" r="8.5" /> : <rect className="grave" x="-8" y="-8" width="16" height="16" rx="3" />}
      {letter && <text className={letter.length > 1 ? 'two-letters' : undefined}>{letter}</text>}
    </>
  );
}

/** On screen, GRID's x points up and y points right. Null if nobody recorded the aim. */
const onScreen = (view: Vec3 | null): [number, number] | null => (view && (view[0] || view[1]) ? [view[1], -view[0]] : null);

/** Pixels: half a player's dot and the smallest gap next to it. */
const DOT = 11;
/** Degrees away from straight behind, the best first. Never in front, where it could be taken for a landing. */
const TURNS = [0, 35, -35, 70, -70, 90, -90];
const ROWS = 4;

/**
 * Where the sign of each cast goes, seen from the player: behind them, next to the signs that are there already
 * and, where there is room, next to the `players` of that moment. It does not depend on anything later,
 * so a sign stays in its place from the first to the last moment.
 */
export function placeSigns(casts: Cast[], at: (cast: Cast) => [number, number], half: (cast: Cast) => number, seconds: number, players: (cast: Cast) => [number, number][] = () => []): Map<string, [number, number]> {
  const placed: { cast: Cast; x: number; y: number; half: number }[] = [];
  const found = new Map<string, [number, number]>();
  for (const cast of [...casts].sort((a, b) => a.t - b.t)) {
    const [x, y] = at(cast);
    const size = half(cast);
    const [ax, ay] = onScreen(aimOf(cast)) ?? [0, 1];
    const back = Math.atan2(-ay, -ax);
    const near = placed.filter((p) => cast.t - p.cast.t < seconds);
    const spots = Array.from({ length: ROWS }, (_, row) => TURNS.map((turn): [number, number] => {
      const far = DOT + size + row * (2 * size + 1);
      const angle = back + (turn * Math.PI) / 180;
      return [far * Math.cos(angle), far * Math.sin(angle)];
    })).flat();
    const beside = spots.filter(([dx, dy]) => near.every((p) => Math.hypot(x + dx - p.x, y + dy - p.y) > size + p.half));
    const stood = players(cast);
    const free = beside.find(([dx, dy]) => stood.every(([px, py]) => Math.hypot(x + dx - px, y + dy - py) > size + DOT - 2)) ?? beside[0] ?? spots[0]!;
    placed.push({ cast, x: x + free[0], y: y + free[1], half: size });
    found.set(cast.id, free);
  }
  return found;
}

/** Which way the player looked. It has one short length, because nobody recorded how far the ability went. */
export function Aim({ view }: { view: Vec3 | null }) {
  const aim = onScreen(view);
  if (!aim) return null;
  const turn = (Math.atan2(aim[1], aim[0]) * 180) / Math.PI;
  return <path className="aim" d="M13 0H22M18-3.5 22 0 18 3.5" transform={`rotate(${turn.toFixed(1)})`} />;
}
