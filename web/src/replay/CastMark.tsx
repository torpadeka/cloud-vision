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

/** Our own shapes, one per type. Each has room for the letter, and only just shows around the dot of a player who still stands there. */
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

/** Where the badge goes: behind the player, so it is never taken for a landing. */
export function behind(view: Vec3 | null): [number, number] {
  const [x, y] = onScreen(view) ?? [0, 1];
  const far = 27 / Math.hypot(x, y);
  return [-x * far, -y * far];
}

/** Which way the player looked. It has one short length, because nobody recorded how far the ability went. */
export function Aim({ view }: { view: Vec3 | null }) {
  const aim = onScreen(view);
  if (!aim) return null;
  const turn = (Math.atan2(aim[1], aim[0]) * 180) / Math.PI;
  return <path className="aim" d="M20 0H32M27.5-4 32 0 27.5 4" transform={`rotate(${turn.toFixed(1)})`} />;
}
