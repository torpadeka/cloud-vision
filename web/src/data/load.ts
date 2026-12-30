import { type Catalog, FORMAT, type Job, type Match, type Report, type Status } from './types';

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

/** The server's status, or null if only plain files are there. Then the page is read-only. */
export async function loadStatus(): Promise<Status | null> {
  try {
    const status = await readJson<Status>('api/status', (s) => s.app === 'cloudvision');
    return status;
  } catch {
    return null;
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
  return { state: 'failed', progress: 0, problem: 'CloudVision on this computer stopped answering. Start it again, then reload this page.' };
}
