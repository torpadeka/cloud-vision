import type { Catalog, Game, Series, Side } from '../data/types';

/** What is chosen on the page. It lives in the address, so going back from a round shows the same. */
export interface Asked {
  team?: string;
  side?: Side;
  /** Only this player or this ability in the lists. */
  player?: string;
  ability?: string;
  /** The ability on the map, see `keyOf`, and the number of its spot. */
  open?: string;
  spot?: number;
  /** IDs of the chosen games. Without them, the usual ones. */
  games?: string[];
}

export function readAsked(query: string): Asked {
  const from = new URLSearchParams(query);
  const text = (name: string) => from.get(name) || undefined;
  const side = text('side');
  const spot = Number(text('spot'));
  const games = from.getAll('g');
  return {
    team: text('team'), side: side === 'attack' || side === 'defense' ? side : undefined, player: text('player'), ability: text('ability'), open: text('open'),
    spot: Number.isInteger(spot) && spot > 0 ? spot : undefined, games: games.length ? games : undefined,
  };
}

export function writeAsked({ games = [], ...rest }: Asked): string {
  const to = new URLSearchParams();
  for (const [name, value] of Object.entries(rest)) if (value) to.set(name, String(value));
  for (const id of games) to.append('g', id);
  return to.toString();
}

/** One game of the team, as the list of games shows it. */
export interface Played {
  game: Game;
  series: Series;
}

/** How many other games count unless the coach chooses. */
const OTHERS = 5;

/** Every game of this team on this version of the map that can be opened, newest first. */
export const gamesOf = (catalog: Catalog, team: string, mapFile: string, canImport: boolean): Played[] =>
  catalog.series
    .filter((series) => series.teams.some((t) => t.id === team))
    .flatMap((series) => series.games.map((game) => ({ game, series })))
    .filter(({ game }) => game.mapFile === mapFile && !game.whyNot && (game.ready || canImport))
    .sort((a, b) => b.series.date.localeCompare(a.series.date) || b.game.id.localeCompare(a.game.id));

/** The open game and the team's five latest others. Tips and the scouting report start from the same games. */
export function usualGames(all: Played[], open: string): string[] {
  const others = all.filter(({ game }) => game.id !== open).slice(0, OTHERS);
  return all.filter((played) => played.game.id === open || others.includes(played)).map(({ game }) => game.id);
}
