// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, beforeEach, expect, it, vi } from 'vitest';
import { App } from '../App';
import { aiModels, aiOff, aiOn, aiTest, catalog, series, serve, status } from '../testing';

beforeEach(() => {
  window.scrollTo = vi.fn() as unknown as typeof window.scrollTo;
});
afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

const SERVER = { 'data/catalog.json': catalog(series('s1')), 'api/status': status(), 'api/ai': aiOn, 'api/ai/models': aiModels };

function open(files: Record<string, unknown>, hash = '#/settings') {
  window.location.hash = hash;
  const { answer, asked } = serve(files);
  vi.stubGlobal('fetch', vi.fn(answer));
  render(<App />);
  return asked;
}

const test = () => screen.findByRole('button', { name: 'Test the connection' });

it('links to the settings only when a server answers', async () => {
  open({ 'data/catalog.json': catalog(series('s1')) }, '');
  await screen.findByRole('heading', { name: 'Matches' });
  expect(screen.queryByRole('link', { name: 'Settings' })).toBeNull();
  cleanup();
  open(SERVER, '');
  fireEvent.click(await screen.findByRole('link', { name: 'Settings' }));
  expect(await screen.findByRole('heading', { name: 'AI text' })).toBeTruthy();
});

it('has no test button without a server', async () => {
  const asked = open({ 'data/catalog.json': catalog(series('s1')), 'api/ai': aiOn });
  expect(await screen.findByText('Settings need the app on this computer')).toBeTruthy();
  expect(screen.queryByRole('button')).toBeNull();
  expect(asked).not.toContain('api/ai');
});

it('shows the service in use, or how to turn AI text on', async () => {
  open(SERVER);
  expect(await screen.findByText('ends in 1234')).toBeTruthy();
  expect(screen.getByText('OpenRouter', { selector: 'dd' })).toBeTruthy();
  expect(screen.getByText('https://openrouter.ai/api/v1')).toBeTruthy();
  expect(screen.getByText('maker/writer', { selector: 'dd' })).toBeTruthy();
  expect(screen.getByText('From .env')).toBeTruthy();
  cleanup();
  open({ ...SERVER, 'api/ai': aiOff });
  expect(await screen.findByText(/AI text is off\. Everything else works/)).toBeTruthy();
  expect(screen.queryByRole('button', { name: 'Test the connection' })).toBeNull();
  cleanup();
  open({ ...SERVER, 'api/ai': { ...aiOff, problem: 'CLOUDVISION_AI_MODEL is missing.' } });
  expect(await screen.findByText('CLOUDVISION_AI_MODEL is missing.')).toBeTruthy();
});

const pick = async (name: string) => fireEvent.click(await screen.findByRole('button', { name }));
const type = (label: string, value: string) => fireEvent.change(screen.getByLabelText(label), { target: { value } });
const field = (label: string) => screen.getByLabelText<HTMLInputElement>(label);

/** Remembers what the page sent, and answers with `answer`. */
function catches(answer: unknown) {
  const sent: unknown[] = [];
  return { sent, answer: (options?: RequestInit) => (sent.push(options?.body && JSON.parse(String(options.body))), answer) };
}

it('sets up OpenRouter with a key and a model from the list', async () => {
  const put = catches({ ...aiOn, source: 'app' });
  open({ ...SERVER, 'api/ai': aiOff, 'PUT api/ai': put.answer });
  await pick('OpenRouter');
  expect(screen.queryByLabelText('Address')).toBeNull();
  const writer = await screen.findByRole('button', { name: /maker\/writer/ });
  expect(writer.textContent).toContain('$2.00 in · $10.00 out');
  expect(screen.getByRole('button', { name: /maker\/keeper/ }).textContent).toContain('may be kept');
  type('Model', 'writ');
  expect(screen.queryByRole('button', { name: /maker\/keeper/ })).toBeNull();
  fireEvent.click(screen.getByRole('button', { name: /maker\/writer/ }));
  type('Key', 'test-key-1234');
  await pick('Save');
  expect(await screen.findByText('Saved. AI text now uses this model.')).toBeTruthy();
  expect(put.sent).toEqual([{ kind: 'openrouter', url: 'https://openrouter.ai/api/v1', model: 'maker/writer', key: 'test-key-1234' }]);
  expect(screen.getByText('Saved in the app')).toBeTruthy();
  expect(field('Key').value).toBe('');
});

it('puts the suggested model first and names its fallback', async () => {
  open({ ...SERVER, 'api/ai': aiOff });
  await pick('OpenRouter');
  const first = (await screen.findAllByRole('button', { name: /maker\// }))[0]!;
  expect(first.textContent).toContain('Suggested');
  expect(screen.queryByText(/writes it instead/)).toBeNull();
  fireEvent.click(first);
  expect(field('Model').value).toBe('maker/writer');
  expect(screen.getByText(/Keeper writes it instead/)).toBeTruthy();
});

it('fills in the address of a local model and asks for no key', async () => {
  const put = catches({ ...aiOn, kind: 'local', service: 'This PC', url: 'http://127.0.0.1:1234/v1', model: 'small', hasKey: false, keyEnd: null, source: 'app' });
  open({ ...SERVER, 'api/ai': aiOff, 'PUT api/ai': put.answer });
  await pick('A model on this PC');
  expect(field('Address').value).toBe('http://127.0.0.1:11434/v1');
  expect(screen.getByText(/Nothing leaves this PC/)).toBeTruthy();
  expect(screen.queryByLabelText('Key')).toBeNull();
  await pick('LM Studio');
  type('Model', 'small');
  await pick('Save');
  await screen.findByText('Saved in the app');
  expect(put.sent).toEqual([{ kind: 'local', url: 'http://127.0.0.1:1234/v1', model: 'small', key: null }]);
});

it('reminds of storage and training only for an unknown service', async () => {
  open({ ...SERVER, 'api/ai': aiOff });
  await pick('Another service');
  expect(screen.getByText(/neither stores nor trains on requests/)).toBeTruthy();
  await pick('OpenRouter');
  expect(screen.queryByText(/doesn’t know this service/)).toBeNull();
});

it('keeps what was typed when saving is refused, and says why', async () => {
  const refuse = () => new Response(JSON.stringify({ problem: 'OpenRouter only offers this model with storage.' }), { status: 400 });
  open({ ...SERVER, 'PUT api/ai': refuse });
  await test();
  type('Model', 'maker/stored');
  await pick('Save');
  expect(await screen.findByText('OpenRouter only offers this model with storage.')).toBeTruthy();
  expect(field('Model').value).toBe('maker/stored');
  expect(screen.getByText('maker/writer', { selector: 'dd' })).toBeTruthy();
});

it('goes back to .env only when something was saved over it', async () => {
  open(SERVER);
  await test();
  expect(screen.queryByRole('button', { name: 'Use .env instead' })).toBeNull();
  cleanup();
  const asked = open({ ...SERVER, 'api/ai': { ...aiOff, source: 'app', inEnv: true }, 'DELETE api/ai': aiOn });
  await pick('Use .env instead');
  expect(await screen.findByText('From .env')).toBeTruthy();
  expect(asked).toContain('DELETE api/ai');
});

it('tests what was typed, and drops an answer that is out of date', async () => {
  let answer = (_: Response) => {};
  const post = catches(new Response());
  open({ ...SERVER, 'POST api/ai/test': (o?: RequestInit) => (post.answer(o), new Promise<Response>((done) => (answer = done))) });
  await test();
  type('Model', 'maker/keeper');
  await pick('Test the connection');
  type('Model', 'maker/writer');
  answer(new Response(JSON.stringify(aiTest())));
  await new Promise((done) => setTimeout(done, 20));
  expect(post.sent).toEqual([{ kind: 'openrouter', url: 'https://openrouter.ai/api/v1', model: 'maker/keeper', key: null }]);
  expect(screen.queryByText(/passed the checks/)).toBeNull();
  expect(screen.getByRole('button', { name: 'Test the connection' })).toBeTruthy();
});

it('says when the models cannot be loaded, and loads them again', async () => {
  const files: Record<string, unknown> = { ...SERVER, 'api/ai/models': () => new Response('{"problem":"The model list could not be loaded."}', { status: 502 }) };
  open(files);
  expect(await screen.findByText('The model list could not be loaded.')).toBeTruthy();
  files['api/ai/models'] = SERVER['api/ai/models'];
  await pick('Load the models again');
  expect(await screen.findByRole('button', { name: /maker\/writer/ })).toBeTruthy();
});

it('says when the settings cannot be loaded, and tries again', async () => {
  const files: Record<string, unknown> = { ...SERVER, 'api/ai': undefined };
  open(files);
  const again = await screen.findByRole('button', { name: 'Try again' });
  files['api/ai'] = aiOn;
  fireEvent.click(again);
  expect(await test()).toBeTruthy();
});

it('shows the result of a test, and writes again on request', async () => {
  const asked = open({ ...SERVER, 'POST api/ai/test': aiTest() });
  fireEvent.click(await test());
  expect(await screen.findByText('5 of 6 lines passed the checks. It took 3.2 seconds. It cost $0.05.')).toBeTruthy();
  expect(screen.getByText('Rounds 2, 5, 7 · Written by AI (maker/writer)')).toBeTruthy();
  expect(screen.getByText('Round 9 · Written by AI (maker/writer)')).toBeTruthy();
  fireEvent.click(screen.getByRole('button', { name: 'Write again' }));
  await screen.findByRole('button', { name: 'Write again' });
  expect(asked.filter((a) => a === 'POST api/ai/test')).toHaveLength(2);
});

it('does not mark fact sentences as AI when the key is wrong', async () => {
  const text = { lines: [{ text: 'Blue lost round 9.', facts: ['f2'], rounds: ['test-1:9'], model: null }], problem: 'The service did not accept the key.' };
  open({ ...SERVER, 'POST api/ai/test': aiTest({ text, passed: 0, removed: 0, cost: null }) });
  fireEvent.click(await test());
  expect(await screen.findByText('The service did not accept the key.')).toBeTruthy();
  expect(screen.getByText('It took 3.2 seconds. The service did not report a cost.')).toBeTruthy();
  expect(screen.getByText('Round 9')).toBeTruthy();
  expect(screen.queryByText(/Written by AI/)).toBeNull();
});

it('keeps the digits of a tiny cost', async () => {
  open({ ...SERVER, 'POST api/ai/test': aiTest({ cost: 0.0000123 }) });
  fireEvent.click(await test());
  expect(await screen.findByText(/It cost \$0\.000012\./)).toBeTruthy();
});

it('says so when the server is gone during the test', async () => {
  open({
    ...SERVER,
    'POST api/ai/test': () => {
      throw new TypeError('Failed to fetch');
    },
  });
  fireEvent.click(await test());
  expect(await screen.findByText(/stopped answering/)).toBeTruthy();
  expect(screen.getByRole('button', { name: 'Test the connection' }).getAttribute('aria-disabled')).toBe('false');
});
