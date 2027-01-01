import { describe, expect, it } from 'vitest';
import { catalog, match, played, players, series } from '../testing';
import { parse, toRound, toRounds } from '../ui/route';
import { readList, writeList } from './roundList';
import { stateAt } from './state';
import { type Entry, groupsOf, pick, sharedTeams, togetherAt } from './together';

describe('a list of rounds in the address', () => {
  it('comes back the same, in order and without repeats', () => {
    const ids = ['s1-2:9', 's1-1:12', 's1-1:2', 's1-2:9'];
    expect(writeList(ids)).toBe('s1-2:9;s1-1:2,12');
    expect(readList(writeList(ids))).toEqual(['s1-2:9', 's1-1:2', 's1-1:12']);
  });

  it('survives any match ID', () => {
    const ids = ['a/b;c,d:e?%f:3'];
    const route = parse(toRounds([...ids, 'x:1'], { t: 10 }));
    expect(route).toMatchObject({ page: 'rounds', t: 10, selected: null });
    expect(route.page === 'rounds' && readList(route.list)).toEqual([...ids, 'x:1']);
  });

  it.each(['', 'nonsense', ':3', 's1-1:', 's1-1:x', '%E0%A4%A'])('has no rounds in "%s"', (text) => expect(readList(text)).toEqual([]));

  it('keeps what can be read of a damaged list', () => expect(readList('s1-1:1,2;s1-2')).toEqual(['s1-1:1', 's1-1:2']));

  it('opens one round alone, and goes along with a round that was opened from a list', () => {
    expect(toRounds(['s1-1:7'], { t: 10 })).toBe('#/match/s1-1/round/7?t=10');
    const address = toRound('s1-1', 2, { t: 10, selected: { kind: 'team', id: '1' }, list: 's1-1:2,3' });
    expect(address).toBe('#/match/s1-1/round/2/of/s1-1:2,3?t=10&sel=t1');
    expect(parse(address)).toEqual({ page: 'match', id: 's1-1', round: 2, t: 10, selected: { kind: 'team', id: '1' }, list: 's1-1:2,3' });
    expect(parse('#/match/s1-1/round/2')).toMatchObject({ list: null });
  });
});

const entries = (...all: { n: number; change?: object }[]): Entry[] => {
  const game = match({ players, rounds: all.map(({ n, change }) => played(n, change)) });
  return game.rounds.map((round) => ({ match: game, round }));
};

describe('many rounds at one moment', () => {
  it('shows every player of every round at that time, whatever was shown before', () => {
    const two = entries({ n: 1 }, { n: 2, change: { kills: [] } });
    const at = (t: number) => togetherAt(two, t);
    const before = at(10);
    expect(before.dots).toHaveLength(8);
    expect(before.dots.filter((d) => d.player.id === 'ann').map((d) => 'pos' in d.where && d.where.pos)).toEqual([[0, 0], [0, 0]]);
    at(60);
    expect(at(10)).toEqual(before);
    expect(at(41).dots.filter((d) => d.player.id === 'bob').map((d) => d.died)).toEqual([40, null]);
  });

  it('puts everyone exactly where the replay of their round does', () => {
    const [entry] = entries({ n: 1 });
    if (!entry) throw new Error();
    for (const t of [-5, 0, 2.5, 21, 22, 39, 40, 74]) {
      const alone = stateAt(entry.match, entry.round, t).players.map(({ where, died, faded }) => ({ where, died, faded }));
      expect(togetherAt([entry], t).dots.map(({ where, died, faded }) => ({ where, died, faded }))).toEqual(alone);
    }
  });

  it('takes a round away once it is decided', () => {
    const two = entries({ n: 1, change: { decided: 20 } }, { n: 2 });
    expect(togetherAt(two, 20).going).toHaveLength(2);
    const later = togetherAt(two, 21);
    expect(later.going.map((e) => e.round.n)).toEqual([2]);
    expect(new Set(later.dots.map((d) => d.entry.round.n))).toEqual(new Set([2]));
  });

  it('narrows to one player or team', () => {
    const two = entries({ n: 1 }, { n: 2 });
    expect(togetherAt(two, 10, { kind: 'player', id: 'cat' }).dots.map((d) => d.player.id)).toEqual(['cat', 'cat']);
    expect(new Set(togetherAt(two, 10, { kind: 'team', id: '1' }).dots.map((d) => d.player.id))).toEqual(new Set(['ann', 'dan']));
  });
});

describe('which rounds fit together', () => {
  const game = (id: string, mapFile = 'haven', whyNot: string | null = null) => ({ id, n: 1, map: 'haven', mapFile, score: null, ready: true, whyNot });
  const teams = (...ids: string[]) => ids.map((id) => ({ id, name: `Team ${id}` }));
  const all = catalog(
    series('s1', { games: [game('s1-1')], teams: teams('1', '2') }),
    series('s2', { games: [game('s2-1')], teams: teams('3', '1') }),
    series('s3', { games: [game('s3-1', 'haven-old')] }),
    series('s4', { games: [game('s4-1', 'haven', 'No positions')] }),
    series('s5', { games: [game('s5-1')], teams: teams('3', '4') }),
  );

  it('leaves out rounds on another map or version, and matches that cannot be opened', () => {
    const found = pick(['s1-1:1', 's2-1:4', 's3-1:1', 's3-1:2', 's4-1:1', 'gone:1'], all);
    expect(found.games.map((g) => g.game.id)).toEqual(['s1-1', 's2-1']);
    expect(found).toMatchObject({ otherMap: 2, closed: 2 });
  });

  it('puts the team that is in every match first', () => {
    const pair = (...ids: string[]) => ids.flatMap((id) => all.series.filter((s) => s.id === id));
    expect(sharedTeams(pair('s1', 's1')).map((t) => t.id)).toEqual(['1', '2']);
    expect(sharedTeams(pair('s1', 's2')).map((t) => t.id)).toEqual(['1']);
    expect(sharedTeams(pair('s1', 's5'))).toEqual([]);
  });

  it('colors by team, by the shared team, or by side', () => {
    const [entry] = entries({ n: 1 });
    if (!entry) throw new Error();
    const both = groupsOf(teams('1', '2'));
    expect(both.groups.map((g) => g.name)).toEqual(['Team 1', 'Team 2']);
    expect([both.shape(entry, '1'), both.shape(entry, '2')]).toEqual(['one', 'two']);
    const one = groupsOf(teams('2'));
    expect(one.groups).toEqual([{ team: '2', name: 'Team 2' }, { team: null, name: 'Opponents' }]);
    expect([one.shape(entry, '1'), one.shape(entry, '2')]).toEqual(['two', 'one']);
    const none = groupsOf([]);
    expect(none.groups.map((g) => g.name)).toEqual(['Attackers', 'Defenders']);
    expect([none.shape(entry, '1'), none.shape(entry, '2')]).toEqual(['one', 'two']);
  });
});
