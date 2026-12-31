import { type AiStatus, type AiTest, type Catalog, FORMAT, type Job, MAP_FORMAT, type MapFile, type Match, type Places, type Report, type Status } from './types';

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

export const loadMatch = (id: string) =>
  readJson<Match>(`data/games/${encodeURIComponent(id)}.json`, (m) => m.format === FORMAT && m.id === id && Array.isArray(m.rounds) && m.rounds.length > 0);

export const loadReport = (id: string) => readJson<Report>(`data/reports/${encodeURIComponent(id)}.json`, (r) => Array.isArray(r.gaps));

const perSquare = (values: unknown, map: MapFile) => Array.isArray(values) && values.length === map.size[0] * map.size[1];

export const loadMap = (name: string) =>
  readJson<MapFile>(`data/maps/${encodeURIComponent(name)}.json`, (m) => m.format === MAP_FORMAT && m.map === name && Array.isArray(m.size) && perSquare(m.floor, m) && !!m.check);

/** Fails with `missing` if the list of names was never downloaded. The map works without it. */
export const loadPlaces = (map: MapFile) =>
  readJson<Places>(`data/places/${encodeURIComponent(map.map)}.json`, (p) => p.map === map.map && Array.isArray(p.names) && perSquare(p.squares, map));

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

const GONE = 'CloudVision on this computer stopped answering. Start it again, then reload this page.';

export type TestRun = { test: AiTest } | { problem: string };

/** Run the AI test. A local model may need minutes, so the page sets no time limit. */
export async function testAi(): Promise<TestRun> {
  try {
    const answer = await fetch('api/ai/test', { method: 'POST' });
    if (!answer.ok) return { problem: 'CloudVision could not run the test. Restart it, then reload this page.' };
    const test = (await answer.json()) as AiTest;
    if (!Array.isArray(test.text?.lines)) return { problem: 'The answer to the test could not be read. Reload this page, then try again.' };
    return { test };
  } catch {
    return { problem: GONE };
  }
}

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
