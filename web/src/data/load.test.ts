import { afterEach, expect, it, vi } from 'vitest';
import { mapFile, places, serve } from '../testing';
import { loadMap, loadPlaces, removeLanding, saveLanding } from './load';

const MAP = 'data/maps/foundry.json';
const NAMES = 'data/places/foundry.json';

afterEach(() => void vi.unstubAllGlobals());

function files(all: Record<string, unknown>) {
  const { answer, asked } = serve(all);
  vi.stubGlobal('fetch', vi.fn(answer));
  return asked;
}

it('reads a map and its place names by relative path, without asking the server for anything else', async () => {
  const asked = files({ [MAP]: mapFile(), [NAMES]: places() });
  const map = await loadMap('foundry');
  expect(map.check.use3d).toBe(true);
  expect((await loadPlaces(map)).names).toEqual(['A Lobby']);
  expect(asked).toEqual([MAP, NAMES]);
});

it('tells a missing map from a damaged one', async () => {
  files({});
  await expect(loadMap('foundry')).rejects.toMatchObject({ failure: 'missing' });
  await expect(loadPlaces(mapFile())).rejects.toMatchObject({ failure: 'missing' });
  for (const wrong of [mapFile({ format: 0 }), mapFile({ map: 'haven' }), mapFile({ floor: [0] }), '{"format":1,']) {
    files({ [MAP]: wrong });
    await expect(loadMap('foundry')).rejects.toMatchObject({ failure: 'damaged' });
  }
});

it('loads an older version of a map under its own name', async () => {
  const asked = files({ 'data/maps/abyss-old.json': mapFile({ map: 'abyss-old' }), 'data/places/abyss-old.json': places({ map: 'abyss-old' }) });
  await loadPlaces(await loadMap('abyss-old'));
  expect(asked).toEqual(['data/maps/abyss-old.json', 'data/places/abyss-old.json']);
});

it('refuses place names that belong to another build of the map', async () => {
  files({ [NAMES]: places({ squares: [0] }) });
  await expect(loadPlaces(mapFile())).rejects.toMatchObject({ failure: 'damaged' });
});

it('saves and removes a confirmed landing, and says why not', async () => {
  const entry = { map: 'haven', ability: 'toxic-screen', pos: [1, 2, 3] as [number, number, number], view: [1, 0, 0] as [number, number, number], at: [4, 5] as [number, number], note: '', date: '2027-01-02' };
  let body = '';
  const asked = files({
    'PUT api/confirmed-landings': (options: RequestInit) => {
      body = options.body as string;
      return { id: 'l1' };
    },
    'DELETE api/confirmed-landings/l1': { id: 'l1' },
    'DELETE api/confirmed-landings/l2': () => new Response('{"problem":"The file is damaged."}', { status: 500 }),
  });
  expect(await saveLanding(entry)).toBeNull();
  expect(JSON.parse(body)).toEqual(entry);
  expect(await removeLanding('l1')).toBeNull();
  expect(await removeLanding('l2')).toBe('The file is damaged.');
  expect(await removeLanding('l3')).toBe('CloudVision could not remove this. Restart it, then try again.');
  expect(asked).toHaveLength(4);
  vi.stubGlobal('fetch', vi.fn(() => Promise.reject(new TypeError())));
  expect(await saveLanding(entry)).toBe('CloudVision on this computer stopped answering. Start it again, then reload this page.');
});
