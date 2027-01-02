import type { AbilityType } from '../data/abilities';
import type { Side, UtilityRow } from '../data/types';

/** What is chosen on the page. It lives in the address, so going back from a round shows the same. Without a value, it is everything. */
export interface Asked {
  team?: string;
  side?: Side;
  player?: string;
  type?: AbilityType;
  ability?: string;
  part?: UtilityRow['part'];
  /** Landings instead of where throws came from. */
  show?: 'landings';
  view?: '3d';
  /** ID of the chosen square. */
  spot?: string;
  /** The player in "One player, every throw", with their own ability and view. */
  who?: string;
  used?: string;
  seen?: '3d';
}

export const PARTS: { value: UtilityRow['part']; label: string }[] = [
  { value: 'before', label: 'Before the round' },
  { value: 'early', label: 'First 20 seconds' },
  { value: 'later', label: 'After 20 seconds' },
  { value: 'planted', label: 'After the plant' },
];

export const TYPES: { value: AbilityType; label: string }[] = [
  { value: 'smoke', label: 'Smokes' }, { value: 'flash', label: 'Flashes' }, { value: 'damage', label: 'Damage' }, { value: 'recon', label: 'Recon' }, { value: 'stun', label: 'Stuns' },
  { value: 'trap', label: 'Traps' }, { value: 'wall', label: 'Walls' }, { value: 'move', label: 'Movement' }, { value: 'heal', label: 'Healing' }, { value: 'ultimate', label: 'Ultimates' }, { value: 'other', label: 'Other' },
];

const oneOf = <T extends string>(value: string | undefined, all: readonly T[]) => all.find((one) => one === value);

export function readAsked(query: string): Asked {
  const from = new URLSearchParams(query);
  const text = (name: string) => from.get(name) || undefined;
  return {
    team: text('team'), side: oneOf(text('side'), ['attack', 'defense']), player: text('player'), type: oneOf(text('type'), TYPES.map((t) => t.value)), ability: text('ability'),
    part: oneOf(text('part'), PARTS.map((p) => p.value)), show: oneOf(text('show'), ['landings']), view: oneOf(text('view'), ['3d']), spot: text('spot'),
    who: text('who'), used: text('used'), seen: oneOf(text('seen'), ['3d']),
  };
}

export function writeAsked(asked: Asked): string {
  const to = new URLSearchParams();
  for (const [name, value] of Object.entries(asked)) if (value) to.set(name, value);
  return to.toString();
}
