import type { At, Match } from '../data/types';
import { toRound, toRounds } from '../ui/route';

export const nameOf = (match: Match, id: string) => match.players.find((p) => p.id === id)?.name ?? 'Someone';

/** "from B Site", "near A" or that it is not known. */
export const fromPlace = (place: string | null) => (place === null ? 'from an unknown place' : place.startsWith('near ') ? place : `from ${place}`);

/** One round in the replay, or several together, with everyone in them. */
export const openAll = (match: Match, rounds: number[]) => (rounds.length === 1 ? toRound(match.id, rounds[0]!) : toRounds(rounds.map((n) => `${match.id}:${n}`)));

/** One round at its moment, or several together at the time of the first. Only this player is brought out. */
export function openRounds(match: Match, player: string, times: At[]) {
  const selected = { kind: 'player' as const, id: player };
  const rounds = [...new Set(times.map((t) => t.n))];
  const t = times[0]?.t ?? 0;
  return rounds.length === 1 ? toRound(match.id, rounds[0]!, { t, selected }) : toRounds(rounds.map((n) => `${match.id}:${n}`), t, selected);
}
