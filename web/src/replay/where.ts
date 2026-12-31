import type { Round, Spot } from '../data/types';

/**
 * Where was a player at time T? The same fixed rule as `src/cloudvision/timeline.py`. Change both
 * together. Their tests read the same cases, from `tests/where_cases.json`.
 */
export type Where = { kind: 'none' } | { kind: 'moving' | 'last' | 'dead'; pos: Spot; age: number };

/** Seconds. Samples further apart than this are not joined, because the way between is unknown. */
const LONGEST_LINE = 6;
/** Centimeters from zero. No map reaches this far. Iso's ultimate takes two players to an arena at about -50,000. */
const FAR_AWAY = 30_000;

export const onMap = ([x, y]: Spot) => Math.abs(x) < FAR_AWAY && Math.abs(y) < FAR_AWAY;

type Lived = Pick<Round, 'positions'> & { kills: Pick<Round['kills'][number], 't' | 'victim'>[]; revives: Pick<Round['revives'][number], 't' | 'player'>[] };

/** When this player died, if they are dead at time T. Revived players are alive again. */
export function death(round: Lived, player: string, t: number): number | null {
  const died = round.kills.reduce<number | null>((last, k) => (k.victim === player && k.t <= t && (last === null || k.t > last) ? k.t : last), null);
  if (died === null || round.revives.some((r) => r.player === player && died <= r.t && r.t <= t)) return null;
  return died;
}

/** A straight line between two samples up to 6 seconds apart, otherwise the last known position on the map. */
export function where(round: Lived, player: string, t: number): Where {
  const samples = round.positions[player] ?? [];
  const died = death(round, player, t);
  const now = died ?? t;
  const before = samples.findLastIndex((s) => s[0] <= now);
  const known = samples.findLastIndex((s, n) => n <= before && onMap([s[1], s[2]]));
  const from = samples[known];
  if (!from) return { kind: 'none' };
  const [t0, x0, y0] = from;
  if (died !== null) return { kind: 'dead', pos: [x0, y0], age: t - died };
  const to = samples[before + 1];
  if (to && known === before && onMap([to[1], to[2]])) {
    const [t1, x1, y1] = to;
    const diedBetween = round.kills.some((k) => k.victim === player && t0 <= k.t && k.t < t1);
    if (t1 - t0 <= LONGEST_LINE && !diedBetween) {
      const part = (now - t0) / (t1 - t0);
      return { kind: 'moving', pos: [x0 + (x1 - x0) * part, y0 + (y1 - y0) * part], age: Math.min(now - t0, t1 - now) };
    }
  }
  return { kind: 'last', pos: [x0, y0], age: now - t0 };
}
