import { abilityOf } from '../data/abilities';
import { agentName } from '../data/words';
import type { Cast, Kill, Match, Round } from '../data/types';
import { type Moment, moments, type Site, tell } from './moments';

/** A row of the event list. The ID is unique in its round: `c12` is a cast and `k3` the third kill. */
export type RoundEvent = { id: string; t: number } & ({ kind: 'cast'; cast: Cast } | { kind: 'moment'; moment: Moment });

export const killId = (round: Round, kill: Kill) => `k${round.kills.indexOf(kill) + 1}`;

export function idOf(moment: Moment, round: Round): string {
  if (moment.kind === 'kill') return killId(round, moment.kill);
  return moment.kind === 'revive' ? `r${moment.player} ${moment.t}` : moment.kind;
}

/** Everything that happened in a round and every use of utility, in order. */
export function eventsOf(round: Round): RoundEvent[] {
  return [
    ...moments(round).map((moment) => ({ kind: 'moment' as const, id: idOf(moment, round), t: moment.t, moment })),
    ...round.casts.map((cast) => ({ kind: 'cast' as const, id: cast.id, t: cast.t, cast })),
  ].sort((a, b) => a.t - b.t);
}

const typeName = (cast: Cast) => {
  const { type } = abilityOf(cast.ability);
  return type.charAt(0).toUpperCase() + type.slice(1);
};

/** One row in words, such as "ochre used Toxic Screen" with "Wall". */
export function tellEvent(event: RoundEvent, match: Match, round: Round, sites: Site[]): { text: string; more: string } {
  if (event.kind === 'moment') return tell(event.moment, match, round, sites);
  const { cast } = event;
  const name = match.players.find((p) => p.id === cast.player)?.name ?? 'Someone';
  return { text: `${name} used ${abilityOf(cast.ability).name}`, more: `${typeName(cast)}${cast.pos ? '' : ', no position recorded'}` };
}

/** The card of a mark on the map. The data only knows where the player stood, never where the ability landed. */
export function describeCast(cast: Cast, match: Match): { title: string; state: string } {
  const player = match.players.find((p) => p.id === cast.player);
  const who = player ? `${player.name}, ${agentName(player.agent)}. ` : '';
  return { title: abilityOf(cast.ability).name, state: `${who}${typeName(cast)}, thrown from here${cast.precision === 'rough' ? ' (rough position)' : ''}` };
}
