// @vitest-environment jsdom
import { act, cleanup, fireEvent, render, screen, within } from '@testing-library/react';
import { afterEach, beforeEach, expect, it, vi } from 'vitest';
import { App } from './App';
import { catalog, match, series, serve, status } from './testing';

const LIST = 'data/catalog.json';
const FILE = 'data/games/s1-1.json';
const IMPORT = 'api/games/s1-1/import';

beforeEach(() => {
  // Newer browsers return a promise here. That once broke every page change.
  window.scrollTo = vi.fn(() => Promise.resolve()) as unknown as typeof window.scrollTo;
  window.location.hash = '';
});
afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

function open(files: Record<string, unknown>, hash = '') {
  window.location.hash = hash;
  const { answer, asked } = serve(files);
  vi.stubGlobal('fetch', vi.fn(answer));
  render(<App />);
  return asked;
}

const go = (hash: string) =>
  act(async () => {
    window.location.hash = hash;
    window.dispatchEvent(new HashChangeEvent('hashchange'));
  });

it('shows the real catalog dates and events even when a filter finds no matches', async () => {
  open({
    [LIST]: catalog(
      series('new', { date: '2026-09-03', event: 'Summer Cup' }),
      series('old', { date: '2025-01-16', event: 'Winter Cup' }),
      series('middle', { date: '2025-06-15', event: 'Summer Cup' }),
    ),
    'api/status': status(),
  });
  const coverage = await screen.findByRole('complementary', { name: 'Real match coverage' });
  expect(within(coverage).getByText('Real matches from January 2025 to September 2026. Newer matches are outside this dataset.')).toBeTruthy();
  fireEvent.click(within(coverage).getByText('2 events covered'));
  expect(within(coverage).getAllByRole('listitem').map((item) => item.textContent)).toEqual(['Summer Cup', 'Winter Cup']);
  fireEvent.change(screen.getByLabelText('From'), { target: { value: '2027-01-01' } });
  expect(screen.getByText('No match fits')).toBeTruthy();
  expect(coverage.isConnected).toBe(true);
});

it('keeps real coverage out of the made-up view when both kinds are installed', async () => {
  open({
    [LIST]: catalog(
      series('real', { date: '2026-05-12', event: 'Pro Final' }),
      series('sample', { date: '2027-11-01', event: 'Made-up Cup', madeUp: true }),
    ),
    'api/status': status(),
  });
  const coverage = await screen.findByRole('complementary', { name: 'Real match coverage' });
  expect(within(coverage).getByText('Real matches in May 2026. Newer matches are outside this dataset.')).toBeTruthy();
  expect(within(coverage).getByText('1 event covered')).toBeTruthy();
  expect(within(coverage).queryByText('Made-up Cup')).toBeNull();
  fireEvent.click(screen.getByRole('button', { name: 'Made-up matches' }));
  expect(screen.queryByRole('complementary', { name: 'Real match coverage' })).toBeNull();
  expect(screen.getByText('Made-up match')).toBeTruthy();
});

it('shows closed maps with the reason and without a link', async () => {
  const closed = { id: 's2-1', n: 1, map: 'lotus', mapFile: 'lotus', score: null, ready: false, whyNot: 'GRID marked this match as not valid.' };
  open({ [LIST]: catalog(series('s1'), series('s2', { games: [closed] })), 'api/status': status() });
  expect(await screen.findByText('GRID marked this match as not valid.')).toBeTruthy();
  expect(screen.getByRole('link', { name: /Haven/ })).toBeTruthy();
  expect(screen.queryByRole('link', { name: /Lotus/ })).toBeNull();
});

it('offers to clear the filters when nothing fits, and keeps them after a visit to a match', async () => {
  open({ [LIST]: catalog(series('s1')), 'api/status': status(), [FILE]: match() });
  const search = await screen.findByRole('searchbox');
  fireEvent.change(search, { target: { value: 'red' } });
  await go('#/match/s1-1');
  await screen.findByRole('heading', { name: 'Rounds' });
  await go('#/');
  expect((screen.getByRole('searchbox') as HTMLInputElement).value).toBe('red');
  fireEvent.change(screen.getByRole('searchbox'), { target: { value: 'nobody' } });
  expect(screen.getByText('No match fits')).toBeTruthy();
  fireEvent.click(screen.getByRole('button', { name: 'Clear filters' }));
  expect(screen.getByRole('link', { name: /Haven/ })).toBeTruthy();
});

it('imports a match that was never opened, then shows it', async () => {
  let answers = 0;
  let imported = false;
  const asked = open(
    {
      [LIST]: catalog(series('s1')),
      'api/status': status(),
      [FILE]: () => (imported ? match() : undefined),
      [`POST ${IMPORT}`]: { state: 'running', progress: 0.4, problem: null },
      [IMPORT]: () => {
        imported = ++answers > 1;
        return { state: imported ? 'done' : 'running', progress: 0.8, problem: null };
      },
    },
    '#/match/s1-1',
  );
  expect(await screen.findByRole('progressbar')).toBeTruthy();
  const [table] = await screen.findAllByRole('table');
  if (!table) throw new Error('no table');
  const rows = within(table).getAllByRole('row').map((r) => [...r.children].map((c) => c.textContent));
  // The columns follow the teams of the match list, not the order in the file.
  expect(rows[0]).toEqual(['Round', 'Won by', 'How', 'Attackers', 'Red', 'Blue', 'Spike planted', 'Decided at']);
  expect(rows[1]).toEqual(['1', 'Red', 'Spike exploded', 'Red', 'Gun round21,000, 4,000 left', 'Low buy3,000, 900 left', '0:16', '1:01']);
  expect(rows[2]).toEqual(['2', 'Blue', 'Everyone eliminated', 'Red', 'Gun round21,000, 4,000 left', 'Low buy3,000, 900 left', '', '1:01']);
  expect(asked.filter((a) => a.startsWith('POST'))).toHaveLength(1);
});

it('names a damaged match and repairs it', async () => {
  let repaired = false;
  open(
    {
      [LIST]: catalog(series('s1')),
      'api/status': status(),
      [FILE]: () => (repaired ? match() : '{"format":1,"id":"s1-1","rou'),
      [`POST ${IMPORT}`]: () => {
        repaired = true;
        return { state: 'done', progress: 1, problem: null };
      },
    },
    '#/match/s1-1',
  );
  expect(await screen.findByText('The file of Red vs Blue on Haven is damaged')).toBeTruthy();
  fireEvent.click(screen.getByRole('button', { name: 'Import again' }));
  expect(await screen.findByRole('heading', { name: 'Rounds' })).toBeTruthy();
});

it('links every round that misses something', async () => {
  const report = { gaps: [{ text: 'No positions.', rounds: [1, 2] }] };
  open({ [LIST]: catalog(series('s1')), 'api/status': status(), [FILE]: match(), 'data/reports/s1-1.json': report }, '#/match/s1-1');
  const gap = (await screen.findByText('No positions.')).closest('li') as HTMLElement;
  expect(gap.textContent).toBe('No positions. Rounds 1, 2.');
  expect(within(gap).getAllByRole('link').map((a) => a.getAttribute('href'))).toEqual(['#/match/s1-1/round/1', '#/match/s1-1/round/2']);
});

it('puts the sections in the order of the spec, and says why each missing one is empty', async () => {
  // A plain web server with only the match on it.
  open({ [LIST]: catalog(series('s1')), [FILE]: match(), 'data/reports/s1-1.json': { gaps: [] } }, '#/match/s1-1');
  await screen.findByText('The utility of this match could not be loaded.');
  await screen.findByText('The numbers of each player could not be loaded.');
  const sections = screen.getAllByRole('heading', { level: 2 }).map((h) => h.textContent);
  expect(sections).toEqual(['Rounds', 'Rounds to watch', 'Players', 'Operator', 'Economy', 'What each team kept doing', 'Most used utility', 'What the data is missing']);
  for (const why of ['They were not saved with this page.', 'The numbers of each player could not be loaded.', 'The Operator rounds of this match could not be loaded.', 'The plans of this match could not be loaded.'])
    expect(screen.getByText(why)).toBeTruthy();
});

it('says why an import failed', async () => {
  open(
    { [LIST]: catalog(series('s1')), 'api/status': status(), [`POST ${IMPORT}`]: { state: 'failed', progress: 0, problem: 'The match file is missing.' } },
    '#/match/s1-1',
  );
  expect(await screen.findByText('Red vs Blue on Haven could not be opened')).toBeTruthy();
  expect(screen.getByText('The match file is missing.')).toBeTruthy();
});

it('only reads when no server answers', async () => {
  const saved = { id: 'x-1', n: 1, map: 'foundry', mapFile: 'foundry', score: [13, 7] as [number, number], ready: true, whyNot: null };
  const files = { [LIST]: catalog(series('x', { madeUp: true, games: [saved, { ...saved, id: 'x-2', n: 2, map: 'bind', ready: false }] })), 'api/status': '<!doctype html>' };
  const asked = open(files);
  expect(await screen.findByRole('link', { name: /Foundry/ })).toBeTruthy();
  expect(screen.queryByRole('link', { name: /Bind/ })).toBeNull();
  expect(screen.getAllByText('Made-up match')).toHaveLength(1);
  expect(screen.queryByRole('complementary', { name: 'Real match coverage' })).toBeNull();
  await go('#/match/x-1');
  expect(await screen.findByText(/is not available here/)).toBeTruthy();
  expect(screen.getByText('Made-up match')).toBeTruthy();
  expect(screen.queryByRole('button', { name: /Import/ })).toBeNull();
  expect(asked.some((a) => a.startsWith('POST'))).toBe(false);
});

it('explains how to add real matches, and waits for the made-up ones', async () => {
  let ready = false;
  open({
    [LIST]: () => (ready ? catalog(series('x', { madeUp: true })) : catalog()),
    'api/status': () => {
      const now = status({ hasGrid: false, howToGetGrid: 'git clone here', samples: { state: ready ? 'done' : 'running', progress: 0.3, problem: null } });
      ready = true;
      return now;
    },
  });
  expect(await screen.findByText('git clone here')).toBeTruthy();
  expect(await screen.findByText('Red vs Blue')).toBeTruthy();
});

it('says so when the list cannot be loaded, or a link is wrong', async () => {
  const files: Record<string, unknown> = {};
  open(files, '#/match/nope');
  expect(await screen.findByText('The list of matches could not be loaded')).toBeTruthy();
  files[LIST] = catalog(series('s1'));
  fireEvent.click(screen.getByRole('button', { name: 'Try again' }));
  expect(await screen.findByText('This match is not in the list')).toBeTruthy();
});

it('has one bar on every page, with the pages of a match only while one is open', async () => {
  open({ [LIST]: catalog(series('s1')), 'api/status': status(), [FILE]: match() });
  await screen.findByRole('link', { name: 'Settings' });
  const bar = within(screen.getByRole('navigation', { name: 'Pages' }));
  const current = () => bar.getAllByText(/./).filter((e) => e.getAttribute('aria-current')).map((e) => e.textContent);
  expect(current()).toEqual(['Matches']);
  expect(bar.queryByText('Replay')).toBeNull();
  await go('#/match/s1-1');
  expect(await screen.findByRole('heading', { name: 'Red beat Blue' })).toBeTruthy();
  expect(current()).toEqual(['Summary']);
  await go(bar.getByRole('link', { name: 'Replay' }).getAttribute('href') ?? '');
  expect(current()).toEqual(['Replay']);
  expect(bar.queryByRole('link', { name: 'Replay' }), 'a click must not lose the moment').toBeNull();
  expect(bar.getByRole('link', { name: 'Summary' }).getAttribute('href')).toBe('#/match/s1-1');
});
