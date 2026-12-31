import { afterEach, expect, it, vi } from 'vitest';
import { mapFile, places, serve } from '../testing';
import { loadMap, loadPlaces } from './load';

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
