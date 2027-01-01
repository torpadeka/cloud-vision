import type { Match, Player, Round } from '../data/types';
import type { Moment } from './moments';

/** Who the replay is narrowed to. A player and a team can have the same ID, so the kind always goes with it. */
export type Selection = { kind: 'player' | 'team'; id: string };

/** "p123" or "t123" in the address. The letter "c" is kept for casts. */
export const writeSelection = ({ kind, id }: Selection) => `${kind === 'player' ? 'p' : 't'}${encodeURIComponent(id)}`;

export function readSelection(text: string | null): Selection | null {
  const [, letter, id] = /^([pt])(.+)$/.exec(text ?? '') ?? [];
  return id ? { kind: letter === 'p' ? 'player' : 'team', id } : null;
}

/** The same choice a second time clears it. */
export const toggle = (now: Selection | null, next: Selection) => (now?.kind === next.kind && now.id === next.id ? null : next);

export const exists = ({ kind, id }: Selection, match: Match) => (kind === 'player' ? match.players : match.teams).some((e) => e.id === id);

export const covers = (selection: Selection | null, player: Player) => !selection || (selection.kind === 'player' ? player.id : player.team) === selection.id;

export const showsPlayer = (selection: Selection | null, id: string, match: Match) =>
  !selection || match.players.some((player) => player.id === id && covers(selection, player));

/** Whether an event belongs to what is shown. The end of the round belongs to everyone. */
export function involves(selection: Selection | null, moment: Moment, match: Match, round: Round): boolean {
  if (!selection) return true;
  const has = (id: string) => showsPlayer(selection, id, match);
  switch (moment.kind) {
    case 'kill':
      return has(moment.kill.killer) || has(moment.kill.victim);
    case 'revive':
      return has(moment.player) || has(moment.by);
    case 'plant':
    case 'defuse':
      if (moment.player !== null) return has(moment.player);
      return selection.kind === 'team' && round.teams[selection.id]?.side === (moment.kind === 'plant' ? 'attack' : 'defense');
    case 'end':
      return true;
  }
}
