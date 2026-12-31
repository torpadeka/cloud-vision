import { describe, expect, it } from 'vitest';
import { catalog, series } from '../testing';
import { choices, find, NO_FILTER } from './filter';

const lotus = { id: 'b-1', n: 1, map: 'lotus', mapFile: 'lotus', score: null, ready: false, whyNot: null };
const all = catalog(
  series('a', { date: '2026-03-01' }),
  series('b', { date: '2026-02-01', games: [lotus], teams: [{ id: '1', name: 'Old Red' }, { id: '3', name: 'Twin' }] }),
  series('c', { date: '2025-12-01', teams: [{ id: '4', name: 'Twin' }, { id: '2', name: 'Blüe' }] }),
  series('x', { madeUp: true }),
);
const ids = (change: Partial<typeof NO_FILTER>) => find(all, { ...NO_FILTER, ...change }).map((s) => s.id);

describe('finding matches', () => {
  it('keeps made-up matches apart', () => {
    expect(ids({})).toEqual(['a', 'b', 'c']);
    expect(ids({ madeUp: true })).toEqual(['x']);
  });
  it('filters by team and map together', () => {
    expect(ids({ team: '1' })).toEqual(['a', 'b']);
    expect(ids({ team: '1', map: 'haven' })).toEqual(['a']);
  });
  it('filters by date, first and last day included', () => {
    expect(ids({ from: '2026-02-01' })).toEqual(['a', 'b']);
    expect(ids({ from: '2025-12-01', to: '2026-02-01' })).toEqual(['b', 'c']);
  });
  it('finds teams by older names, part of a name, and without accents', () => {
    expect(ids({ text: 'old red' })).toEqual(['a', 'b']);
    expect(ids({ text: ' blue ' })).toEqual(['a', 'c']);
    expect(ids({ text: 'twin red' })).toEqual(['b']);
    expect(ids({ text: 'nobody' })).toEqual([]);
  });
  it('lists two teams with one name apart', () => {
    const { teams, maps } = choices(all, false);
    expect(teams.map((t) => t.label)).toEqual(['Blue', 'Red', 'Twin (4 matches, 2025)', 'Twin (9 matches, 2026)']);
    expect(maps).toEqual(['haven', 'lotus']);
  });
});
