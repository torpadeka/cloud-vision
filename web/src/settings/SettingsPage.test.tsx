// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, beforeEach, expect, it, vi } from 'vitest';
import { App } from '../App';
import { aiOff, aiOn, aiTest, catalog, series, serve, status } from '../testing';

beforeEach(() => {
  window.scrollTo = vi.fn() as unknown as typeof window.scrollTo;
});
afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

const SERVER = { 'data/catalog.json': catalog(series('s1')), 'api/status': status(), 'api/ai': aiOn };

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
  expect(screen.getByText('OpenRouter')).toBeTruthy();
  expect(screen.getByText('https://openrouter.ai/api/v1')).toBeTruthy();
  expect(screen.getByText('maker/writer')).toBeTruthy();
  cleanup();
  open({ ...SERVER, 'api/ai': aiOff });
  expect(await screen.findByText(/AI text is off\. Everything else works/)).toBeTruthy();
  expect(screen.getByText('CLOUDVISION_AI_URL')).toBeTruthy();
  expect(screen.queryByRole('button')).toBeNull();
  cleanup();
  open({ ...SERVER, 'api/ai': { ...aiOff, problem: 'CLOUDVISION_AI_MODEL is missing.' } });
  expect(await screen.findByText('CLOUDVISION_AI_MODEL is missing.')).toBeTruthy();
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
