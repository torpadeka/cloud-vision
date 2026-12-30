import type { Catalog, Series } from '../data/types';

export interface Filter {
  madeUp: boolean;
  text: string;
  team: string;
  map: string;
  from: string;
  to: string;
}

export const NO_FILTER: Filter = { madeUp: false, text: '', team: '', map: '', from: '', to: '' };

export const isFiltered = (f: Filter) => !!(f.text.trim() || f.team || f.map || f.from || f.to);

const plain = (text: string) => text.normalize('NFD').replace(/\p{M}/gu, '').toLowerCase();

/** All series that fit, still newest first. Searching also finds a team's older names. */
export function find(catalog: Catalog, f: Filter): Series[] {
  const words = plain(f.text).split(/\s+/).filter(Boolean);
  return catalog.series.filter((s) => {
    if (s.madeUp !== f.madeUp) return false;
    if (f.team && !s.teams.some((t) => t.id === f.team)) return false;
    if (f.map && !s.games.some((g) => g.map === f.map)) return false;
    if ((f.from && s.date < f.from) || (f.to && s.date > f.to)) return false;
    if (!words.length) return true;
    const names = plain(s.teams.flatMap((t) => [t.name, catalog.teams[t.id]?.name ?? '', ...(catalog.teams[t.id]?.older ?? [])]).join(' '));
    return words.every((w) => names.includes(w));
  });
}

/** What the two menus offer. */
export function choices(catalog: Catalog, madeUp: boolean): { teams: { id: string; label: string }[]; maps: string[] } {
  const teams = new Set<string>();
  const maps = new Set<string>();
  for (const s of catalog.series) {
    if (s.madeUp !== madeUp) continue;
    for (const t of s.teams) if (t.id) teams.add(t.id);
    for (const g of s.games) if (g.map) maps.add(g.map);
  }
  const label = (id: string) => {
    const team = catalog.teams[id];
    return team ? team.name + (team.hint ? ` (${team.hint})` : '') : id;
  };
  return {
    teams: [...teams].map((id) => ({ id, label: label(id) })).sort((a, b) => a.label.localeCompare(b.label, 'en', { sensitivity: 'base' })),
    maps: [...maps].sort(),
  };
}
