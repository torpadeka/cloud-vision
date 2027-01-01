import type { Catalog, Game, Match, Player, Round, Series } from '../data/types';
import { splitId } from './roundList';
import { covers, type Selection } from './selection';
import { OLD } from './state';
import { death, type Where, where } from './where';

/** One round of the list, with the match it is from. */
export interface Entry {
  match: Match;
  round: Round;
}

export interface Dot {
  entry: Entry;
  player: Player;
  where: Where;
  /** When they died, if they are dead. */
  died: number | null;
  faded: boolean;
}

/**
 * Everyone from all rounds at time T. Like `stateAt`, it depends on nothing else. A round leaves the
 * picture when it is decided, because where people run after that says nothing about their habits.
 */
export function togetherAt(entries: Entry[], t: number, selected: Selection | null = null): { dots: Dot[]; /** Rounds that are not decided yet. */ going: Entry[] } {
  const going = entries.filter((e) => t <= e.round.decided);
  const dots = going.flatMap((entry) =>
    entry.match.players
      .filter((player) => covers(selected, player))
      .map((player) => {
        const found = where(entry.round, player.id, t);
        return { entry, player, where: found, died: death(entry.round, player.id, t), faded: found.kind === 'last' && found.age > OLD };
      }),
  );
  return { dots, going };
}

export interface Picked {
  /** The games to load, in the order of the list. */
  games: { series: Series; game: Game }[];
  /** Rounds on another map, or on another version of it. Their spots would be in the wrong place. */
  otherMap: number;
  /** Rounds of matches that are not in the list of matches or can't be opened. */
  closed: number;
}

/** Which rounds of a list fit on one map. The first match that can be opened decides which map that is. */
export function pick(ids: string[], catalog: Catalog): Picked {
  const known = new Map(catalog.series.flatMap((series) => series.games.map((game) => [game.id, { series, game }] as const)));
  const picked: Picked = { games: [], otherMap: 0, closed: 0 };
  for (const id of ids) {
    const found = known.get(splitId(id).match);
    const first = picked.games[0];
    if (!found || found.game.whyNot) picked.closed += 1;
    else if (first && first.game.mapFile !== found.game.mapFile) picked.otherMap += 1;
    else if (!picked.games.some((g) => g.game.id === found.game.id)) picked.games.push(found);
  }
  return picked;
}

type Team = { id: string; name: string };

/** The teams that play in all of these matches, in the order of the first one. */
export const sharedTeams = ([first, ...others]: Series[]): Team[] => (first?.teams ?? []).filter((t) => others.every((s) => s.teams.some((o) => o.id === t.id)));

export type Shape = 'one' | 'two';

export interface Groups {
  /** Who is blue and round, and who is orange and square. */
  groups: [Group, Group];
  shape: (entry: Entry, team: string) => Shape;
}
type Group = { /** Null if it isn't one team. */ team: string | null; name: string };

/** Two unrelated teams must not look like one. Without a team in every match, the colors stand for the sides. */
export function groupsOf([one, two]: Team[]): Groups {
  if (!one)
    return {
      groups: [{ team: null, name: 'Attackers' }, { team: null, name: 'Defenders' }],
      shape: ({ round }, team) => (round.teams[team]?.side === 'attack' ? 'one' : 'two'),
    };
  return {
    groups: [{ team: one.id, name: one.name }, two ? { team: two.id, name: two.name } : { team: null, name: 'Opponents' }],
    shape: (_, team) => (team === one.id ? 'one' : 'two'),
  };
}
