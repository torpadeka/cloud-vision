import list from '../../../src/cloudvision/abilities.json';
import { agentName, nameOf } from './words';

export type AbilityType = 'smoke' | 'damage' | 'flash' | 'stun' | 'recon' | 'trap' | 'wall' | 'move' | 'heal' | 'ultimate' | 'other';

export interface Ability {
  name: string;
  /** Null for an ability that is newer than the list. */
  agent: string | null;
  type: AbilityType;
  landing: OwnLanding;
}

/** What the ability alone says about a landing. With `not_possible`, it is placed on a map screen or from far away, so the aim says nothing about where it went. */
export type OwnLanding = 'estimated_line' | 'near_player' | 'unknown' | 'not_possible' | 'not_tracked';

const known = new Map(Object.entries(list as Record<string, Ability>));

/** An ability by GRID's ID. One that isn't in the list gets a name made from its ID. */
export const abilityOf = (id: string | null): Ability => (id && known.get(id)) || { name: id ? nameOf(id) : 'Unknown ability', agent: null, type: 'other', landing: 'unknown' };

/** What someone was killed with: "Vandal", or "Blade Storm (Jett)". */
export function toolName(id: string): string {
  const { name, agent } = abilityOf(id);
  return agent ? `${name} (${agentName(agent)})` : name;
}
