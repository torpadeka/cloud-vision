import { abilityOf } from '../data/abilities';
import { agentName } from '../data/words';
import type { Cast, Kill, Landing, Landings, Match, Round, Vec3 } from '../data/types';
import { landingOf, tellLanding } from './landing';
import { type Moment, moments, type Site, tell } from './moments';
import { involves, type Selection, showsPlayer } from './selection';

/** A row of the event list. The ID is unique in its round: `c12` is a cast and `k3` the third kill. */
export type RoundEvent = { id: string; t: number } & ({ kind: 'cast'; cast: Cast } | { kind: 'moment'; moment: Moment });

export const killId = (round: Round, kill: Kill) => `k${round.kills.indexOf(kill) + 1}`;

export function idOf(moment: Moment, round: Round): string {
  if (moment.kind === 'kill') return killId(round, moment.kill);
  return moment.kind === 'revive' ? `r${moment.player} ${moment.t}` : moment.kind;
}

/** Everything that happened in a round and every use of utility, in order. */
export function eventsOf(round: Round, match: Match, selected: Selection | null): RoundEvent[] {
  return [
    ...moments(round).filter((moment) => involves(selected, moment, match, round)).map((moment) => ({ kind: 'moment' as const, id: idOf(moment, round), t: moment.t, moment })),
    ...round.casts.filter((cast) => showsPlayer(selected, cast.player, match)).map((cast) => ({ kind: 'cast' as const, id: cast.id, t: cast.t, cast })),
  ].sort((a, b) => a.t - b.t);
}

const typeName = (cast: Cast) => {
  const { type } = abilityOf(cast.ability);
  return type.charAt(0).toUpperCase() + type.slice(1);
};

/** One row in words, such as "ochre used Toxic Screen" with "Wall". */
export function tellEvent(event: RoundEvent, match: Match, round: Round, sites: Site[], landings?: Landings | null): { text: string; more: string } {
  if (event.kind === 'moment') return tell(event.moment, match, round, sites);
  const { cast } = event;
  const name = match.players.find((p) => p.id === cast.player)?.name ?? 'Someone';
  const { label } = tellLanding(landingOf(landings, round, cast));
  return { text: `${name} used ${abilityOf(cast.ability).name}`, more: `${typeName(cast)}. ${label}${cast.pos ? '' : '. No position recorded'}` };
}

/** Where the player aimed, or null if that says nothing about this ability. */
export const aimOf = (cast: Cast): Vec3 | null => (abilityOf(cast.ability).landing === 'not_possible' ? null : cast.view);

/** The card of a mark on the map: who used what from here, and what is known about where it landed. */
export function describeCast(cast: Cast, match: Match, landing: Landing): { title: string; state: string; landing: { label: string; why: string } } {
  const player = match.players.find((p) => p.id === cast.player);
  const who = player ? `${player.name}, ${agentName(player.agent)}. ` : '';
  const used = abilityOf(cast.ability).landing === 'not_possible' ? 'used' : 'thrown';
  const rough = cast.precision === 'rough' ? ' (rough position)' : '';
  return { title: abilityOf(cast.ability).name, state: `${who}${typeName(cast)}, ${used} from here${rough}`, landing: tellLanding(landing, match.players) };
}
