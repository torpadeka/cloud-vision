import { gamesOf } from '../lineups/asked';
import type { Catalog, Side } from '../data/types';
import { mapName } from '../data/words';

/** What is chosen on the page. It lives in the address, so a report can be sent to somebody, and going back shows the same. */
export interface Asked {
  team?: string;
  /** The map file, because a map that was rebuilt never shares a report with its older version. */
  map?: string;
  side?: Side;
  plan?: string;
  /** The page for the players instead of the report. */
  view?: 'plan';
  /** Open how the plan was beaten right away. */
  tip?: boolean;
  /** IDs of the chosen games. Without them, the six latest ones. */
  games?: string[];
}

export function readAsked(query: string): Asked {
  const from = new URLSearchParams(query);
  const text = (name: string) => from.get(name) || undefined;
  const side = text('side');
  const games = from.getAll('g');
  return { team: text('team'), map: text('map'), side: side === 'attack' || side === 'defense' ? side : undefined, plan: text('plan'), view: text('view') === 'plan' ? 'plan' : undefined, tip: from.has('tip') || undefined, games: games.length ? games : undefined };
}

export function writeAsked({ games = [], ...rest }: Asked): string {
  const to = new URLSearchParams();
  for (const [name, value] of Object.entries(rest)) if (value) to.set(name, String(value));
  for (const id of games) to.append('g', id);
  return to.toString();
}

/** "Haven", or "Abyss, older version" for a map that was rebuilt since. */
export const mapLabel = (mapFile: string, map: string) => mapName(map) + (mapFile === map ? '' : ', older version');

/** The maps of this team, the one with the most games first. */
export function mapsOf(catalog: Catalog, team: string, canImport: boolean): { mapFile: string; map: string; games: number }[] {
  const all = catalog.series.filter((s) => s.teams.some((t) => t.id === team)).flatMap((s) => s.games);
  const names = new Map(all.filter((g) => g.map).map((g) => [g.mapFile, g.map]));
  return [...names]
    .map(([mapFile, map]) => ({ mapFile, map, games: gamesOf(catalog, team, mapFile, canImport).length }))
    .filter((m) => m.games)
    .sort((a, b) => b.games - a.games || a.mapFile.localeCompare(b.mapFile));
}
