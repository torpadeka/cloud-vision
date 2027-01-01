import type { AbilityType } from '../data/abilities';
import type { Vec3 } from '../data/types';

/** Points on two circles in turn, for stars. */
function star(points: number, outer: number, inner: number): string {
  const spots = Array.from({ length: points * 2 }, (_, i) => {
    const angle = (i * Math.PI) / points - Math.PI / 2;
    const far = i % 2 ? inner : outer;
    return `${(far * Math.cos(angle)).toFixed(1)} ${(far * Math.sin(angle)).toFixed(1)}`;
  });
  return `M${spots.join('L')}Z`;
}

/** Our own shapes, one per type. Each has room for the letter, and shows around the dot of a player who still stands there. */
export const SHAPES: Record<AbilityType, string> = {
  smoke: 'M-7-12A8 8 0 0 1 7-12 8 8 0 0 1 14 0 8 8 0 0 1 7 12 8 8 0 0 1-7 12 8 8 0 0 1-14 0 8 8 0 0 1-7-12Z',
  damage: star(12, 20, 14),
  flash: star(4, 24, 11.5),
  stun: 'M-9-16H9L18 0 9 16H-9L-18 0Z',
  recon: 'M-25 0Q0-28 25 0 0 28-25 0Z',
  trap: 'M0-25 22 13H-22Z',
  wall: 'M-23-13H23V13H-23Z',
  move: 'M-13 15V-9L0-22 13-9V15Z',
  heal: 'M-8-20H8V-8H20V8H8V20H-8V8H-20V-8H-8Z',
  ultimate: star(5, 25, 13.5),
  other: 'M-16 0A16 16 0 0 1 16 0 16 16 0 0 1-16 0Z',
};

/** The type as a shape, with the team's own shape inside. Not filled, so it never looks like a player. */
export function CastShape({ type, team, letter }: { type: AbilityType; team: 'one' | 'two'; letter?: string }) {
  return (
    <>
      <path className="type" d={SHAPES[type]} />
      {team === 'one' ? <circle className="grave" r="9.5" /> : <rect className="grave" x="-9" y="-9" width="18" height="18" rx="3.5" />}
      {letter && <text className={letter.length > 1 ? 'two-letters' : undefined}>{letter}</text>}
    </>
  );
}

/** On screen, GRID's x points up and y points right. Null if nobody recorded the aim. */
const onScreen = (view: Vec3 | null): [number, number] | null => (view && (view[0] || view[1]) ? [view[1], -view[0]] : null);

/** Where the badge goes: behind the player, so it is never taken for a landing. */
export function behind(view: Vec3 | null): [number, number] {
  const [x, y] = onScreen(view) ?? [0, 1];
  const far = 35 / Math.hypot(x, y);
  return [-x * far, -y * far];
}

/** Which way the player looked. It has one short length, because nobody recorded how far the ability went. */
export function Aim({ view }: { view: Vec3 | null }) {
  const aim = onScreen(view);
  if (!aim) return null;
  const turn = (Math.atan2(aim[1], aim[0]) * 180) / Math.PI;
  return <path className="aim" d="M27 0H44M38-5 44 0 38 5" transform={`rotate(${turn.toFixed(1)})`} />;
}
