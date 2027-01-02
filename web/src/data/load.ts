import type { CounterBrief } from './types';
import {
  START_FORMAT, type Start,
  type AiDraft, type AiModels, type AiStatus, type AiTest, type Beaten, BEATEN_FORMAT, type Catalog, type Drawing, DRAWING_FORMAT, FORMAT, type Job, type Landings, LANDINGS_FORMAT, type Lineups, LINEUPS_FORMAT, MAP_FORMAT, type MapFile, type Match, type MinimapPlace, OPERATOR_FORMAT, type OperatorProfile, type Places, type PlanDraft, type PlanDrafts, type PlanLine, type Playbook, PLAYBOOK_FORMAT, PLAYER_PLAN_FORMAT, type PlayerPlanFile, type PlayerCounts, PLANS_FORMAT, PLAYERS_FORMAT, type TeamPlans, type Utility, UTILITY_FORMAT,
  type Report, type Side, type Spot, type Vec3, SITE_CHANCES_FORMAT, type SiteChances, type Status, WIN_CHANCES_FORMAT, type WinChances,
  type MatchSimilar, type PlanSimilar, SIMILAR_FORMAT, type Similar,
} from './types';

/** The page reads files by relative path, so it also works without the Python server. */

export type Failure = 'missing' | 'damaged' | 'offline';

export class LoadError extends Error {
  constructor(readonly failure: Failure) {
    super(failure);
  }
}

async function readJson<T>(path: string, looksRight: (value: T) => boolean): Promise<T> {
  let answer: Response;
  try {
    answer = await fetch(path, { cache: 'no-cache' });
  } catch {
    throw new LoadError('offline');
  }
  if (!answer.ok) throw new LoadError(answer.status === 404 ? 'missing' : 'offline');
  let value: T;
  try {
    value = (await answer.json()) as T;
  } catch {
    // Some web servers answer an unknown path with their start page.
    throw new LoadError(answer.headers.get('content-type')?.includes('html') ? 'missing' : 'damaged');
  }
  if (!value || !looksRight(value)) throw new LoadError('damaged');
  return value;
}

export const loadCatalog = () => readJson<Catalog>('data/catalog.json', (c) => Array.isArray(c.series) && !!c.teams);

/** The public demo's first screen. Only saved pages have it. */
export const loadStart = () => readJson<Start>('data/start.json', (s) => s.format === START_FORMAT);

export const loadMatch = (id: string) =>
  readJson<Match>(`data/games/${encodeURIComponent(id)}.json`, (m) => m.format === FORMAT && m.id === id && Array.isArray(m.rounds) && m.rounds.length > 0);

export const loadReport = (id: string) => readJson<Report>(`data/reports/${encodeURIComponent(id)}.json`, (r) => Array.isArray(r.gaps));

/** Fails with `missing` on a map that did not pass its test. */
export const loadSiteChances = (id: string) =>
  readJson<SiteChances>(`data/site-chances/${encodeURIComponent(id)}.json`, (c) => {
    const { rounds, right, counting, sure, sureRight, weak } = c.test ?? {};
    const numbers = (values: unknown[]) => values.every(Number.isFinite);
    return (
      c.format === SITE_CHANCES_FORMAT && c.id === id && Array.isArray(c.sites) && c.sites.length > 0 &&
      typeof weak?.site === 'string' && numbers([c.learned, rounds, right, counting, sure, sureRight, weak.found, weak.planted]) &&
      !!c.planted && !!c.rounds && Object.values(c.rounds).every((values) => Array.isArray(values) && values.every((v) => Array.isArray(v) && v.length === c.sites.length && numbers(v)))
    );
  });

/** Fails with `missing` for a match whose key rounds were never worked out. */
export const loadWinChances = (id: string) =>
  readJson<WinChances>(`data/win-chances/${encodeURIComponent(id)}.json`, (c) =>
    c.format === WIN_CHANCES_FORMAT && c.id === id && typeof c.on === 'boolean' && Number.isFinite(c.learned) && Array.isArray(c.steps) &&
    Array.isArray(c.keyRounds) && c.keyRounds.every((k) => [k.n, k.t].every(Number.isFinite) && typeof k.text === 'string'));

export const loadPlayers = (id: string) =>
  readJson<PlayerCounts>(`data/players/${encodeURIComponent(id)}.json`, (c) =>
    c.format === PLAYERS_FORMAT && c.id === id && Array.isArray(c.players) &&
    c.players.every((p) => [p.rounds, p.openingWon, p.openingLost, p.trades, p.clutches].every(Array.isArray)));

export const loadPlans = (id: string) =>
  readJson<TeamPlans>(`data/plans/${encodeURIComponent(id)}.json`, (p) =>
    p.format === PLANS_FORMAT && p.id === id && Array.isArray(p.sites) && Array.isArray(p.groups) && p.groups.every((g) => Array.isArray(g.plans)));

export const loadUtility = (id: string) =>
  readJson<Utility>(`data/utility/${encodeURIComponent(id)}.json`, (u) =>
    u.format === UTILITY_FORMAT && u.id === id && Array.isArray(u.rows) && Array.isArray(u.damage) && u.rows.every((r) => Array.isArray(r.throws)));

export const loadLandings = (id: string) =>
  readJson<Landings>(`data/landings/${encodeURIComponent(id)}.json`, (l) => l.format === LANDINGS_FORMAT && l.id === id && !!l.rounds);

export const loadOperator = (id: string) =>
  readJson<OperatorProfile>(`data/operator/${encodeURIComponent(id)}.json`, (o) =>
    o.format === OPERATOR_FORMAT && o.id === id && Array.isArray(o.sides) && o.sides.every((s) => [s.holders, s.early, s.kills, s.won, s.lost].every(Array.isArray)));

export const loadBeaten = (id: string) =>
  readJson<Beaten>(`data/beaten/${encodeURIComponent(id)}.json`, (b) =>
    b.format === BEATEN_FORMAT && b.id === id && Array.isArray(b.tips) && b.tips.every((t) => [t.here, t.elsewhere, t.did, t.ended, t.rules, t.watch].every(Array.isArray)));

export const nameOfChoice = (team: string, games: readonly string[]) => [team, ...[...games].sort()].map(encodeURIComponent).join('_');

/** One team over at least two games. Fails with `missing` if one of them is not imported yet. The server and the demo use the same name. */
export const loadLineups = (team: string, games: readonly string[]) =>
  readJson<Lineups>(`data/lineups/${nameOfChoice(team, games)}.json`, (l) =>
    l.format === LINEUPS_FORMAT && l.team === team && Array.isArray(l.games) && l.games.length === games.length && !!l.players &&
    Array.isArray(l.rounds?.attack) && Array.isArray(l.rounds.defense) && Array.isArray(l.abilities) &&
    l.abilities.every((a) => [a.used, a.repeated, a.spots].every(Array.isArray) && a.spots.every((s) => Array.isArray(s.throws) && s.throws.length > 0)) &&
    Array.isArray(l.plans?.groups) && l.plans.groups.every((g) => g.plans.every((p) => Array.isArray(p.signs))));

/** The scouting report of one team, over the same games as its lineups. */
export const loadPlaybook = (team: string, games: readonly string[]) =>
  readJson<Playbook>(`data/playbooks/${nameOfChoice(team, games)}.json`, (p) =>
    p.format === PLAYBOOK_FORMAT && p.team === team && Array.isArray(p.games) && p.games.length === games.length &&
    [p.sides?.attack, p.sides?.defense].every((s) => Array.isArray(s?.rounds) && Array.isArray(s.lost) && Array.isArray(s.utility) && Array.isArray(s.operator?.holders) && !!s.buys) &&
    (p.changes === null || [p.changes?.attack, p.changes?.defense].every((some) => Array.isArray(some) && some.every((h) => [h.games, h.played, h.close].every(Array.isArray)))) &&
    Array.isArray(p.plans?.groups) && p.plans.groups.every((g) => g.plans.every((one) => [one.rounds, one.plants, one.spots, one.lost, one.siteUnknown, one.faced?.siteUnknown].every(Array.isArray))));

const areLines = (lines: PlanLine[]) =>
  Array.isArray(lines) && lines.every((l) => typeof l.label === 'string' && typeof l.text === 'string' && Array.isArray(l.rounds) && Number.isFinite(l.t));

const isDraft = (d: PlanDraft | null) => d === null || (typeof d?.key === 'string' && typeof d.accepted === 'boolean' && areLines(d.lines));

/** The lines made by code for one team, over the same games as its playbook. */
export const loadPlayerPlan = (team: string, games: readonly string[]) =>
  readJson<PlayerPlanFile>(`data/player-plans/${nameOfChoice(team, games)}.json`, (p) =>
    p.format === PLAYER_PLAN_FORMAT && p.team === team && typeof p.name === 'string' && Array.isArray(p.games) && p.games.length === games.length &&
    areLines(p.sides?.attack) && areLines(p.sides.defense));

const draftsPath = (name: string) => `api/ai/player-plans/${name}`;

/** Never sends anything to the AI. `name` is from `nameOfChoice`. */
export const loadPlanDrafts = (name: string) =>
  readJson<PlanDrafts>(draftsPath(name), (p) => typeof p.on === 'boolean' && isDraft(p.drafts?.attack) && isDraft(p.drafts.defense));

const ourPlanPath = (team: string, mapFile: string, side: Side) => `api/our-plans/${encodeURIComponent(team)}/${encodeURIComponent(mapFile)}/${side}`;

/** The coach's own text. Empty if nothing was saved. */
export const loadOurPlan = (team: string, mapFile: string, side: Side) =>
  readJson<{ text: string }>(ourPlanPath(team, mapFile, side), (p) => typeof p.text === 'string');

/** Null if it was saved, otherwise why not. It finishes even if the page is closed. */
export async function saveOurPlan(team: string, mapFile: string, side: Side, text: string): Promise<string | null> {
  try {
    const answer = await fetch(ourPlanPath(team, mapFile, side), { method: 'PUT', keepalive: true, headers: { 'content-type': 'application/json' }, body: JSON.stringify({ text }) });
    const value = await answer.json().catch(() => null);
    if (answer.ok && typeof value?.text === 'string') return null;
    return typeof value?.problem === 'string' ? value.problem : 'CloudVision could not save this. Restart it, then try again.';
  } catch {
    return GONE;
  }
}

export interface NewLanding {
  /** The map's file name. */
  map: string;
  ability: string;
  pos: Vec3;
  view: Vec3;
  at: Spot;
  note: string;
  date: string;
}

/** Null if it was done, otherwise why not. It finishes even if the page is closed. */
async function changeLandings(path: string, options: RequestInit, failed: string): Promise<string | null> {
  try {
    const answer = await fetch(path, { keepalive: true, ...options });
    const value = await answer.json().catch(() => null);
    if (answer.ok && typeof value?.id === 'string') return null;
    return typeof value?.problem === 'string' ? value.problem : failed;
  } catch {
    return GONE;
  }
}

const LANDINGS = 'api/confirmed-landings';

export const saveLanding = (landing: NewLanding) =>
  changeLandings(LANDINGS, { method: 'PUT', headers: { 'content-type': 'application/json' }, body: JSON.stringify(landing) }, 'CloudVision could not save this. Restart it, then try again.');

export const removeLanding = (id: string) =>
  changeLandings(`${LANDINGS}/${encodeURIComponent(id)}`, { method: 'DELETE' }, 'CloudVision could not remove this. Restart it, then try again.');

const perSquare = (values: unknown, map: MapFile) => Array.isArray(values) && values.length === map.size[0] * map.size[1];

export const loadMap = (name: string) =>
  readJson<MapFile>(`data/maps/${encodeURIComponent(name)}.json`, (m) => m.format === MAP_FORMAT && m.map === name && Array.isArray(m.size) && perSquare(m.floor, m) && !!m.check);

/** Fails with `missing` if the list of names was never downloaded. The map works without it. */
export const loadPlaces = (map: MapFile) =>
  readJson<Places>(`data/places/${encodeURIComponent(map.map)}.json`, (p) => p.map === map.map && Array.isArray(p.names) && perSquare(p.squares, map));

export const loadDrawing = (name: string) =>
  readJson<Drawing>(`data/drawings/${encodeURIComponent(name)}.json`, (d) => d.format === DRAWING_FORMAT && Array.isArray(d.outline) && Array.isArray(d.surfaces) && Array.isArray(d.sites) && Array.isArray(d.names));

/** Riot's minimap from this computer. Fails with `missing` where there is none, such as on the public demo. */
export async function loadMinimap(name: string): Promise<{ place: MinimapPlace; image: Blob }> {
  const path = `data/minimaps/${encodeURIComponent(name)}`;
  const place = await readJson<MinimapPlace>(`${path}.json`, (p) => [p.left, p.top, p.width, p.height].every(Number.isFinite));
  const answer = await fetch(`${path}.png`, { cache: 'no-cache' }).catch(() => null);
  if (!answer?.ok) throw new LoadError('missing');
  return { place, image: await answer.blob() };
}

const ICONS = 'data/ability-icons';

/** IDs of the abilities whose icon is on this computer. Fails with `missing` on the public demo. */
export const loadIconNames = () => readJson<string[]>(`${ICONS}.json`, Array.isArray);

/** Some IDs have an apostrophe, which the file name leaves out. */
export const iconPath = (ability: string) => `${ICONS}/${ability.replaceAll("'", '')}.png`;

/** The server's status, or null if only plain files are there. Then the page is read-only. */
export async function loadStatus(): Promise<Status | null> {
  try {
    const status = await readJson<Status>('api/status', (s) => s.app === 'cloudvision');
    return status;
  } catch {
    return null;
  }
}

export const loadAi = () => readJson<AiStatus>('api/ai', (a) => typeof a.on === 'boolean');

export const writeTip = (game: string, key: string) =>
  askAi<CounterBrief>(`api/ai/tips/${encodeURIComponent(game)}/${encodeURIComponent(key)}`, 'POST',
    (value) => value.key === key && Array.isArray(value.lines) && value.lines.every((line) => Array.isArray(line.rounds)));

const GONE = 'CloudVision on this computer stopped answering. Start it again, then reload this page.';

type Problem = { problem: string };
export type TestRun = { test: AiTest } | Problem;

/** Send something to the AI settings. The server explains in `problem` why it refused. */
async function askAi<T>(path: string, method: string, looksRight: (value: T) => boolean, draft?: AiDraft): Promise<T | Problem> {
  try {
    const body = draft && { headers: { 'content-type': 'application/json' }, body: JSON.stringify(draft) };
    const answer = await fetch(path, { method, ...body });
    const value = await answer.json().catch(() => null);
    if (answer.ok && value && looksRight(value)) return value;
    return { problem: typeof value?.problem === 'string' ? value.problem : 'CloudVision could not do this. Restart it, then reload this page.' };
  } catch {
    return { problem: GONE };
  }
}

const isStatus = (a: AiStatus) => typeof a.on === 'boolean';

export const saveAi = (draft: AiDraft) => askAi<AiStatus>('api/ai', 'PUT', isStatus, draft);

/** Drop what was saved in the app and use `.env` again. */
export const dropSavedAi = () => askAi<AiStatus>('api/ai', 'DELETE', isStatus);

export const loadAiModels = () => askAi<AiModels>('api/ai/models', 'GET', (m) => Array.isArray(m.models));

/** Test what was entered, before it is saved. A local model may need minutes, so the page sets no time limit. */
export async function testAi(draft: AiDraft): Promise<TestRun> {
  const test = await askAi<AiTest>('api/ai/test', 'POST', (t) => Array.isArray(t.text?.lines), draft);
  return 'text' in test ? { test } : test;
}

/** Ask the AI for a draft. */
export const writePlanDraft = (name: string, side: Side) =>
  askAi<{ draft: PlanDraft | null; problem: string | null }>(`${draftsPath(name)}/${side}`, 'POST', (a) => isDraft(a.draft));

export const acceptPlanDraft = (name: string, side: Side, key: string) =>
  askAi<{ draft: PlanDraft }>(`${draftsPath(name)}/${side}/${encodeURIComponent(key)}`, 'PUT', (a) => !!a.draft && isDraft(a.draft));

/** Back to the lines made by code. */
export const dropPlanDraft = (name: string, side: Side) => askAi<{ draft: null }>(`${draftsPath(name)}/${side}`, 'DELETE', (a) => a.draft === null);

const importPath = (id: string) => `api/games/${encodeURIComponent(id)}/import`;

/** Import a match on the server and report progress until it ends. */
export async function importMatch(id: string, onProgress: (share: number) => void, signal: AbortSignal): Promise<Job> {
  let job = await ask(importPath(id), 'POST');
  while ((job.state === 'waiting' || job.state === 'running') && !signal.aborted) {
    onProgress(job.progress);
    await new Promise((done) => setTimeout(done, 150));
    job = await ask(importPath(id), 'GET');
  }
  return job;
}

async function ask(path: string, method: 'GET' | 'POST'): Promise<Job> {
  try {
    const answer = await fetch(path, { method });
    if (answer.ok) return (await answer.json()) as Job;
  } catch {
    // Same as a bad answer.
  }
  return { state: 'failed', progress: 0, problem: GONE };
}

const hasRounds = (all: Similar[]) => Array.isArray(all) && all.every((s) => [s.lost, s.won].every(Array.isArray));

export const loadSimilar = (id: string) =>
  readJson<MatchSimilar>(`data/similar/${encodeURIComponent(id)}.json`, (s) => s.format === SIMILAR_FORMAT && s.id === id && hasRounds(s.rounds));

/** Over the same games as the lineups and the scouting report. */
export const loadSimilarPlans = (team: string, games: readonly string[]) =>
  readJson<PlanSimilar>(`data/similar-plans/${nameOfChoice(team, games)}.json`, (s) =>
    s.format === SIMILAR_FORMAT && s.team === team && Array.isArray(s.games) && s.games.length === games.length && hasRounds(s.plans));
