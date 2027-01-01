import { nameOf } from '../data/words';

/** Item IDs are GRID's. */
const NAMES: Record<string, string> = { heavyshield: 'Heavy Shield', lightshield: 'Light Shield', regenshield: 'Regen Shield' };
/** From the best to the cheapest. */
const SIDEARMS = ['sheriff', 'bandit', 'ghost', 'frenzy', 'shorty', 'classic'];

export const itemName = (id: string) => NAMES[id] ?? nameOf(id);

/** The weapon a player would fight with: a main weapon if they have one, otherwise the best sidearm. */
export const weapon = (items: string[]) =>
  items.find((i) => !SIDEARMS.includes(i) && !i.endsWith('shield') && i !== 'spike') ?? SIDEARMS.find((s) => items.includes(s));
