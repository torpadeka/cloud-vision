// @vitest-environment jsdom
import { act, cleanup, configure, fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { afterEach, beforeEach, expect, it, vi } from 'vitest';
import { App } from '../App';
import type { Lineups, PlanDraft, PlanDrafts, PlanLine, Playbook, PlaybookSide, PlayerPlanFile } from '../data/types';
import { catalog, drawing, mapFile, serve, series, status } from '../testing';
import { readAsked, writeAsked } from './asked';
import { forgetOurPlans } from './ourPlan';

// The printed page says the same as the screen. Its own tests read it.
configure({ defaultIgnore: 'script, style, .plan-sheet *' });

const played = (n: number) => series(`s${n}`, { date: `2026-01-0${n}`, games: [{ id: `s${n}-1`, n: 1, map: 'haven', mapFile: 'haven', score: [13, 9], ready: true, whyNot: null }] });
const ALL = ['s1-1', 's2-1', 's3-1'];
const TWO = ['s2-1', 's3-1'];
const side: PlaybookSide = { rounds: ['s1-1:1'], won: [], lost: [], buys: { gun: { rounds: [], won: [] }, low: { rounds: [], won: [] }, pistol: { rounds: [], won: [] } }, utility: [], operator: { holders: [], spots: [], won: [], lost: [] } };
const playbook = (games: string[]): Playbook => ({ format: 2, team: '1', hasPlaces: true, games: games.map((id) => ({ id, players: [] })), sides: { attack: side, defense: side }, changes: { attack: [], defense: [] }, plans: { why: 'Plans are off here.', groups: [] } });
const lineups = (games: string[]): Lineups => ({ format: 2, team: '1', games, hasPlaces: true, players: {}, rounds: { attack: [], defense: [] }, abilities: [], plans: { why: null, sites: [], groups: [] } });

const line = (label: string, text: string, change: Partial<PlanLine> = {}): PlanLine => ({ label, text, facts: ['f1'], rounds: ['s1-1:1', 's2-1:1'], model: null, t: 10, ...change });
const plan = (games: string[], change: Partial<PlayerPlanFile> = {}): PlayerPlanFile => ({
  format: 1, team: '1', name: 'Red', games: games.map((id) => ({ id })),
  sides: { attack: [line('Gun rounds', 'They grouped up toward C in 2 of 4 rounds.')], defense: [line('Operator', 'ann had it in 1 of 4 rounds.', { rounds: ['s3-1:13'], t: 5 })] },
  ...change,
});
const draft = (change: Partial<PlanDraft> = {}): PlanDraft => ({ key: 'k1', accepted: false, lines: [line('Gun rounds', 'Watch C, they went there in 2 of 4.', { model: 'maker/writer' })], ...change });
const drafts = (change: Partial<PlanDrafts> = {}): PlanDrafts => ({ on: true, problem: null, drafts: { attack: null, defense: null }, ...change });

const NAME = '1_s1-1_s2-1_s3-1';
const files = (change: Record<string, unknown> = {}) => ({
  'data/catalog.json': catalog(played(3), played(2), played(1)), 'data/drawings/haven.json': drawing(), 'data/maps/haven.json': mapFile({ map: 'haven' }),
  [`data/lineups/${NAME}.json`]: lineups(ALL), [`data/playbooks/${NAME}.json`]: playbook(ALL), [`data/player-plans/${NAME}.json`]: plan(ALL),
  'data/lineups/1_s2-1_s3-1.json': lineups(TWO), 'data/playbooks/1_s2-1_s3-1.json': playbook(TWO),
  'data/player-plans/1_s2-1_s3-1.json': plan(TWO, { sides: { attack: [line('Gun rounds', 'Two games only.')], defense: [] } }),
  ...change,
});
/** A server with AI on and nothing saved. */
const server = (change: Record<string, unknown> = {}) => files({
  'api/status': status(), [`api/ai/player-plans/${NAME}`]: drafts(), 'api/ai/player-plans/1_s2-1_s3-1': drafts(),
  'api/our-plans/1/haven/attack': { text: '' }, 'api/our-plans/1/haven/defense': { text: '' }, ...change,
});
const echo = (options: RequestInit) => JSON.parse(options.body as string) as unknown;

beforeEach(() => vi.stubGlobal('scrollTo', vi.fn()));
afterEach(() => {
  cleanup();
  forgetOurPlans();
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
  window.location.hash = '';
});

const HASH = '#/scouting?team=1&map=haven&view=plan';
async function open(some: Record<string, unknown> = files(), hash = HASH) {
  window.location.hash = hash;
  const fetched = vi.fn(serve(some).answer);
  vi.stubGlobal('fetch', fetched);
  await act(async () => void render(<App />));
  await screen.findByRole('heading', { name: 'When we defend' });
  return fetched;
}
const part = (name: 'When we defend' | 'When we attack') => within(screen.getByRole('region', { name }));
const field = (name: 'When we defend' | 'When we attack') => part(name).getByLabelText('Our plan') as HTMLTextAreaElement;
const type = (area: HTMLTextAreaElement, value: string) => act(async () => void fireEvent.change(area, { target: { value } }));
const click = (element: Element) => act(async () => void fireEvent.click(element));
const sheet = () => document.querySelector<HTMLElement>('body > .plan-sheet')!;

it('keeps the view in the address, also for another map or team', async () => {
  expect(readAsked(writeAsked({ team: '1', view: 'plan' }))).toMatchObject({ team: '1', view: 'plan' });
  expect(readAsked('view=all').view).toBeUndefined();
  await open();
  fireEvent.change(screen.getByLabelText('Team'), { target: { value: '2' } });
  expect(window.location.hash).toContain('view=plan');
  cleanup();
  await open();
  fireEvent.click(screen.getByRole('button', { name: 'Report' }));
  expect(window.location.hash).not.toContain('view=');
  expect(screen.queryByRole('heading', { name: 'When we defend' })).toBeNull();
  expect(sheet()).toBeNull();
});

it('shows their attack first, with a link to the rounds of each line', async () => {
  await open();
  await screen.findByText(/grouped up toward C/);
  expect(screen.getAllByRole('heading', { level: 2 }).map((h) => h.textContent)).toEqual(['Player plan', 'When we defend', 'When we attack']);
  expect(part('When we defend').getByRole('link', { name: 'Watch 2 rounds: Gun rounds' }).getAttribute('href')).toBe('#/rounds?r=s1-1%3A1&r=s2-1%3A1&t=10&sel=t1');
  expect(part('When we attack').getByRole('link', { name: 'Watch round: Operator' }).getAttribute('href')).toBe('#/match/s3-1/round/13?t=5&sel=t1');
});

it('is complete without a server, and has no AI controls', async () => {
  const fetched = await open();
  await screen.findByText(/grouped up toward C/);
  expect(screen.queryByRole('button', { name: /Write|Accept/ })).toBeNull();
  expect(screen.queryByText(/AI text is off/)).toBeNull();
  await type(field('When we defend'), 'Hold C');
  expect(screen.getAllByText("This copy of the page can't save. Your text is gone when you close the page.")).toHaveLength(2);
  fireEvent.click(screen.getByRole('button', { name: 'Report' }));
  fireEvent.click(screen.getByRole('button', { name: 'Player plan' }));
  expect(field('When we defend').value).toBe('Hold C');
  expect(fetched.mock.calls.map(([path]) => String(path)).filter((path) => path.startsWith('api/') && path !== 'api/status')).toEqual([]);
});

it('says once that AI text is off, and why if the server knows', async () => {
  await open(server({ [`api/ai/player-plans/${NAME}`]: drafts({ on: false, problem: 'The key does not work.' }) }));
  expect((await screen.findByText(/AI text is off/)).textContent).toBe('AI text is off. The plan is complete without it. Open the settings');
  expect(screen.getByRole('link', { name: 'Open the settings' }).getAttribute('href')).toBe('#/settings');
  expect(screen.getByText('The key does not work.')).toBeTruthy();
  expect(screen.queryByRole('button', { name: /Write/ })).toBeNull();
  expect(screen.getByText(/grouped up toward C/)).toBeTruthy();
});

it('marks a draft until the coach accepts it, and can go back to the lines of the app', async () => {
  await open(server({
    [`POST api/ai/player-plans/${NAME}/attack`]: { draft: draft(), problem: null },
    [`PUT api/ai/player-plans/${NAME}/attack/k1`]: { draft: draft({ accepted: true }) },
    [`DELETE api/ai/player-plans/${NAME}/attack`]: { draft: null },
  }));
  const defend = part('When we defend');
  await click(await defend.findByRole('button', { name: 'Write with AI' }));
  expect(defend.getByText('AI draft. Read it before the players do.')).toBeTruthy();
  expect(defend.getByText('Watch C, they went there in 2 of 4.')).toBeTruthy();
  expect(defend.getByText('Written by AI (maker/writer)')).toBeTruthy();
  expect(defend.queryByText(/grouped up toward C/)).toBeNull();
  expect(defend.getByRole('button', { name: 'Write again' })).toBeTruthy();
  expect(sheet().textContent).toContain('AI draft, not accepted by the coach yet');
  await click(defend.getByRole('button', { name: 'Accept' }));
  expect(defend.getByText('AI draft, accepted by the coach')).toBeTruthy();
  expect(defend.queryByRole('button', { name: 'Accept' })).toBeNull();
  expect(sheet().textContent).not.toContain('not accepted');
  expect(sheet().textContent).toContain('Includes text written by AI');
  await click(defend.getByRole('button', { name: "Use the app's lines" }));
  expect(defend.getByText(/grouped up toward C/)).toBeTruthy();
  expect(defend.queryByText(/AI draft/)).toBeNull();
  expect(sheet().textContent).not.toContain('written by AI');
});

it('says on paper and in the copied text which part has text by AI, also without a server', async () => {
  const writeText = vi.fn<(text: string) => Promise<void>>(async () => {});
  vi.stubGlobal('navigator', { ...navigator, clipboard: { writeText } });
  const some = plan(ALL);
  some.sides.attack.push(line('Plants', 'The team planted on C.', { model: 'Some Model' }));
  await open(files({ [`data/player-plans/${NAME}.json`]: some }));
  await screen.findByText('The team planted on C.');
  expect([...sheet().querySelectorAll('section')].map((s) => s.querySelector('.sheet-mark')?.textContent)).toEqual(['Includes text written by AI', undefined]);
  await click(screen.getByRole('button', { name: 'Copy' }));
  expect(writeText.mock.calls[0]![0]).toContain('When we defend\nIncludes text written by AI\nGun rounds:');
  expect(writeText.mock.calls[0]![0].match(/written by AI/g)).toHaveLength(1);
});

it('keeps the lines and says why when the AI gives nothing', async () => {
  await open(server({ [`POST api/ai/player-plans/${NAME}/attack`]: { draft: null, problem: 'The AI stopped too early.' } }));
  await click(await part('When we defend').findByRole('button', { name: 'Write with AI' }));
  expect(part('When we defend').getByText('The AI stopped too early.')).toBeTruthy();
  expect(part('When we defend').getByText(/grouped up toward C/)).toBeTruthy();
});

it('drops a draft that arrives for games that are no longer chosen', async () => {
  let answer = (_: unknown) => {};
  await open(server({ [`POST api/ai/player-plans/${NAME}/attack`]: () => new Promise((done) => (answer = done)) }));
  await click(await part('When we defend').findByRole('button', { name: 'Write with AI' }));
  expect(part('When we defend').getByRole('button', { name: 'Writing…' })).toBeTruthy();
  await click(screen.getByRole('checkbox', { name: /^1 Jan 2026/ }));
  await screen.findByText('Two games only.');
  await act(async () => void answer({ draft: draft(), problem: null }));
  expect(screen.getByText('Two games only.')).toBeTruthy();
  expect(screen.queryByText(/AI draft/)).toBeNull();
});

it('saves the text in order, and keeps it through a draft, other games and the report', async () => {
  const saved: string[] = [];
  let release = () => {};
  const slow = (options: RequestInit) => {
    const { text } = echo(options) as { text: string };
    saved.push(text);
    return saved.length > 1 ? { text } : new Promise((done) => (release = () => done({ text })));
  };
  const fetched = await open(server({
    'api/our-plans/1/haven/attack': { text: 'Old words' }, 'PUT api/our-plans/1/haven/attack': slow,
    [`POST api/ai/player-plans/${NAME}/attack`]: { draft: draft(), problem: null },
  }));
  await waitFor(() => expect(field('When we defend').value).toBe('Old words'));
  await type(field('When we defend'), 'A');
  await type(field('When we defend'), 'AB');
  await type(field('When we defend'), '  ABC\nsecond line  ');
  expect(saved).toEqual(['A']);
  expect(part('When we defend').getByText('Saving…')).toBeTruthy();
  await act(async () => release());
  await waitFor(() => expect(part('When we defend').getByText('Saved on this PC')).toBeTruthy());
  expect(saved).toEqual(['A', '  ABC\nsecond line  ']);

  await click(part('When we defend').getByRole('button', { name: 'Write with AI' }));
  await click(screen.getByRole('checkbox', { name: /^1 Jan 2026/ }));
  await screen.findByText('Two games only.');
  fireEvent.click(screen.getByRole('button', { name: 'Report' }));
  fireEvent.click(screen.getByRole('button', { name: 'Player plan' }));
  expect(field('When we defend').value).toBe('  ABC\nsecond line  ');
  expect(fetched.mock.calls.filter(([path, options]) => path === 'api/our-plans/1/haven/attack' && !options?.method)).toHaveLength(1);
  const toAi = fetched.mock.calls.filter(([path]) => String(path).startsWith('api/ai'));
  expect(toAi.map(([path, options]) => `${String(path)} ${String(options?.body ?? '')}`).join()).not.toMatch(/Old words|ABC|second line/);
});

it('says when the text was not saved, and tries again', async () => {
  let works = false;
  await open(server({ 'PUT api/our-plans/1/haven/defense': (options: RequestInit) => (works ? echo(options) : new Response('{"problem":"The disk is full."}', { status: 500 })) }));
  await waitFor(() => expect(field('When we attack').disabled).toBe(false));
  await type(field('When we attack'), 'Go B');
  const attack = part('When we attack');
  expect(attack.getByText(/^Not saved/).textContent).toBe('Not saved. The disk is full. Try again');
  works = true;
  await click(attack.getByRole('button', { name: 'Try again' }));
  expect(attack.getByText('Saved on this PC')).toBeTruthy();
  expect(field('When we attack').value).toBe('Go B');
});

it('locks the field if the saved text could not be loaded', async () => {
  await open(server({ 'api/our-plans/1/haven/attack': new Response('', { status: 500 }) }));
  expect(await part('When we defend').findByText('Your saved text could not be loaded, so the field is locked. Reload this page.')).toBeTruthy();
  expect(field('When we defend').disabled).toBe(true);
});

it('copies the whole plan as text', async () => {
  const writeText = vi.fn<(text: string) => Promise<void>>(async () => {});
  vi.stubGlobal('navigator', { ...navigator, clipboard: { writeText } });
  await open(server({ [`api/ai/player-plans/${NAME}`]: drafts({ drafts: { attack: draft(), defense: null } }), 'api/our-plans/1/haven/attack': { text: ' Hold C\n  then rotate ' } }));
  await waitFor(() => expect((screen.getByRole('button', { name: 'Copy' }) as HTMLButtonElement).disabled).toBe(false));
  await click(screen.getByRole('button', { name: 'Copy' }));
  expect(writeText.mock.calls[0]![0]).toBe(
    'Red on Haven\nPlayer plan\n3 games, played from 1 Jan 2026 to 3 Jan 2026\n\n' +
    'When we defend\nAI draft, not accepted by the coach yet\nGun rounds: Watch C, they went there in 2 of 4.\nOur plan:\n Hold C\n  then rotate \n\n' +
    'When we attack\nOperator: ann had it in 1 of 4 rounds.');
  expect(screen.getByText('Copied')).toBeTruthy();
  writeText.mockRejectedValueOnce(new Error('no'));
  await click(screen.getByRole('button', { name: 'Copy' }));
  expect(screen.getByText("Not copied. The browser didn't allow it.")).toBeTruthy();
});

it('prints a page with the plan and nothing to click', async () => {
  const print = vi.fn();
  vi.stubGlobal('print', print);
  await open(server({ 'api/our-plans/1/haven/attack': { text: 'Hold C\nthen rotate' } }));
  await waitFor(() => expect(sheet().querySelector('.sheet-ours p')?.textContent).toBe('Hold C\nthen rotate'));
  const page = sheet();
  expect(page.getAttribute('aria-hidden')).toBe('true');
  expect(page.querySelector('h1')!.textContent).toBe('Red on Haven');
  expect([...page.querySelectorAll('h2')].map((h) => h.textContent)).toEqual(['When we defend', 'When we attack']);
  expect([...page.querySelectorAll('li')].map((li) => li.textContent)).toEqual(['Gun rounds: They grouped up toward C in 2 of 4 rounds.', 'Operator: ann had it in 1 of 4 rounds.']);
  expect(page.querySelectorAll('.sheet-ours')).toHaveLength(1);
  expect(page.textContent).toContain('3 games, played from 1 Jan 2026 to 3 Jan 2026');
  expect(page.querySelector('footer')!.textContent).toMatch(/not a forecast\.Match data is provided by GRID\. CloudVision isn't endorsed by Riot Games/);
  expect(page.querySelector('a, button')).toBeNull();
  expect(page.textContent).not.toContain('s1-1');
  fireEvent.click(screen.getByRole('button', { name: 'Print' }));
  expect(print).toHaveBeenCalledOnce();
});

it('shrinks the text to fit one page, and says when even the smallest is too long', async () => {
  let tallest = 10;
  vi.spyOn(HTMLElement.prototype, 'clientHeight', 'get').mockReturnValue(1000);
  vi.spyOn(HTMLElement.prototype, 'scrollHeight', 'get').mockImplementation(function (this: HTMLElement) {
    return parseFloat(this.style.fontSize) > tallest ? 1100 : 900;
  });
  await open();
  await screen.findByText(/grouped up toward C/);
  expect(sheet().style.fontSize).toBe('10pt');
  tallest = 8;
  await type(field('When we defend'), 'Far too much');
  expect(screen.getByText('This is too long for one page. Shorten your plan.')).toBeTruthy();
  expect((screen.getByRole('button', { name: 'Print' }) as HTMLButtonElement).disabled).toBe(true);
  expect(sheet().hasAttribute('data-long')).toBe(true);
  tallest = 12;
  await type(field('When we defend'), 'Short');
  expect((screen.getByRole('button', { name: 'Print' }) as HTMLButtonElement).disabled).toBe(false);
  expect(sheet().hasAttribute('data-long')).toBe(false);
});
