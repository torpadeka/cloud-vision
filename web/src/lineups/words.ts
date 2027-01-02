import type { LineupSpot, RepeatedAbility } from '../data/types';

/** One ability of one player on one side. */
export const keyOf = ({ player, agent, ability }: Pick<RepeatedAbility, 'player' | 'agent' | 'ability'>) => `${player} ${agent} ${ability}`;

export const placeOf = ({ place }: Pick<LineupSpot, 'place'>) => (place ? place.charAt(0).toUpperCase() + place.slice(1) : 'A place without a name');

/** "16 s before the barriers drop". */
export function whenOf(t: number): string {
  const seconds = Math.round(Math.abs(t));
  if (!seconds) return 'As the barriers drop';
  return `${seconds} s ${t < 0 ? 'before the barriers drop' : 'into the round'}`;
}

export const GROUPS = [
  { label: 'prepare', title: 'Prepare for these spots' },
  { label: 'know', title: 'Know the common spots' },
  { label: 'mixed', title: 'They mix it up' },
  { label: null, title: 'Used in fewer than 15 rounds' },
] as const;
