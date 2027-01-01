// @vitest-environment node
import { describe, expect, it } from 'vitest';
import cases from '../../../tests/where_cases.json';
import type { Round, Spot } from '../data/types';
import { match, played, players, round } from '../testing';
import { useClock } from './clock';
import { letters } from './letters';
import { metersApart, moments, nextStop, previousStop, tell } from './moments';
import { fromHex, type MapColors, recolor } from './recolor';
import { describe as say } from './say';
import { stateAt, timerAt } from './state';
import { boundsOf, fit } from './view';
import { where } from './where';

const game = match({ players, rounds: [played()] });

describe('where a player was', () => {
  // The importer's tests read the same file, so both sides follow the same rule.
  it.each(cases as unknown as { what: string; samples: [number, number, number][]; deaths?: number[]; revives?: number[]; t: number; gives: { kind: string; pos?: Spot; age?: number } }[])(
    '$what',
    ({ samples, deaths = [], revives = [], t, gives }) => {
      const lived = { positions: { p: samples }, kills: deaths.map((d) => ({ t: d, victim: 'p' })), revives: revives.map((r) => ({ t: r, player: 'p' })) };
      const found = where(lived as unknown as Round, 'p', t);
      expect(found.kind).toBe(gives.kind);
      if (found.kind === 'none') return;
      expect(found.pos[0]).toBeCloseTo(gives.pos?.[0] ?? Number.NaN, 5);
      expect(found.pos[1]).toBeCloseTo(gives.pos?.[1] ?? Number.NaN, 5);
      expect(found.age).toBeCloseTo(gives.age ?? Number.NaN, 5);
    },
  );
});

describe('the picture at a moment', () => {
  const at = (t: number, change: Partial<Round> = {}) => stateAt(game, played(1, change), t);
  const of = (t: number, id: string) => at(t).players.find((p) => p.player.id === id);

  it('is the same however the clock got there', () => {
    const clock = useClock.getState();
    const one = played();
    const wanted = JSON.stringify(stateAt(game, one, 41));
    clock.open('s1-1', one);
    clock.play();
    while (useClock.getState().time < 41) clock.tick(0.125);
    expect(useClock.getState().time).toBe(41);
    expect(JSON.stringify(stateAt(game, one, useClock.getState().time))).toBe(wanted);
    for (let t = 82; t >= 41; t -= 0.5) clock.seek(t);
    expect(JSON.stringify(stateAt(game, one, useClock.getState().time))).toBe(wanted);
    clock.seek(-20);
    clock.seek(41);
    expect(JSON.stringify(stateAt(game, one, useClock.getState().time))).toBe(wanted);
  });

  it('fades a position after 5 seconds, and says how old it is', () => {
    expect(of(25, 'cat')).toMatchObject({ faded: false, where: { kind: 'last', age: 5 } });
    expect(of(25.1, 'cat')?.faded).toBe(true);
    const cat = of(27.4, 'cat');
    expect(cat && say(cat, game, played())).toEqual({ title: 'cat, Omen', state: 'Alive, last seen 7 s ago' });
    expect(of(22, 'ann')?.faded, 'between two close samples the position is known').toBe(false);
  });

  it('leaves a cross where a player died, until they are revived', () => {
    expect(of(39.9, 'bob')?.died).toBeNull();
    const bob = of(60, 'bob');
    expect(bob).toMatchObject({ died: 40, faded: false, where: { kind: 'dead', pos: [500, 4000] } });
    expect(bob && say(bob, game, played()).state).toBe('Died at 0:35. ann killed bob: Phantom, 49 m');
    expect(at(60).alive).toEqual({ '1': 2, '2': 1 });
    expect(at(60, { revives: [{ t: 50, player: 'bob', by: 'cat' }] }).alive).toEqual({ '1': 2, '2': 2 });
  });

  it('shows a kill and the last event for a moment', () => {
    expect(at(39.9).kills).toEqual([]);
    expect(at(40)).toMatchObject({ kills: [{ victim: 'bob' }], latest: { kind: 'kill' } });
    expect(at(44)).toMatchObject({ kills: [], latest: null });
  });

  it('shows the spike from the plant on', () => {
    expect(at(29.9).spike).toBeNull();
    expect(at(30).spike).toEqual({ state: 'planted', pos: [3400, 0] });
    expect(at(75).spike?.state).toBe('exploded');
    const defused = { defuse: { t: 60, player: 'cat', pos: [3400, 0] as Spot }, endReason: 'bombDefused' as const, decided: 60 };
    expect(at(59, defused).spike?.state).toBe('planted');
    expect(at(60, defused).spike?.state).toBe('defused');
    const unknown = { plant: { t: 30, player: null, pos: null }, defuse: null };
    expect(at(31, unknown).spike, 'without a position it only shows in the text and the timer').toEqual({ state: 'planted', pos: null });
  });
});

describe('the timer', () => {
  it('counts down to the barriers, the end of the round, and the explosion', () => {
    const one = played();
    expect(timerAt(one, -12.5)).toEqual({ phase: 'before', seconds: 12.5 });
    expect(timerAt(one, 0)).toEqual({ phase: 'round', seconds: 100 });
    expect(timerAt(one, 29)).toEqual({ phase: 'round', seconds: 71 });
    expect(timerAt(one, 30)).toEqual({ phase: 'planted', seconds: 45 });
    expect(timerAt(one, 75)).toEqual({ phase: 'over', seconds: 0 });
  });

  it('stops when the round is decided, and never goes below zero', () => {
    const early = round(1, { plant: null, decided: 61.4, endReason: 'opponentEliminated' });
    expect(timerAt(early, 65).seconds).toBeCloseTo(38.6);
    expect(timerAt(round(1, { plant: null, decided: 100.4, endReason: 'timeExpired' }), 104).seconds).toBe(0);
  });
});

describe('events', () => {
  const one = played(1, { revives: [{ t: 50, player: 'bob', by: 'cat' }] });

  it('come in order, with the explosion', () => {
    expect(moments(one).map((m) => [m.kind, m.t])).toEqual([['plant', 30], ['kill', 40], ['revive', 50], ['end', 75]]);
    expect(moments(round(1, { plant: null, endReason: 'opponentEliminated' })), 'the last kill already ended it').toEqual([]);
  });

  it('are stops for the next and previous buttons', () => {
    const events = moments(one);
    expect([nextStop(events, -5), nextStop(events, 0), nextStop(events, 30), nextStop(events, 75)]).toEqual([0, 30, 40, null]);
    expect([previousStop(events, 82), previousStop(events, 40), previousStop(events, 30), previousStop(events, 0)]).toEqual([75, 30, 0, null]);
    expect(previousStop(events, 40.5, 0.8), 'a second press while it plays goes further back').toBe(30);
  });

  it('are told in words that say only what is known', () => {
    const sites = [{ name: 'A', pos: [3000, 0] as Spot }, { name: 'B', pos: [0, 4000] as Spot }];
    const kill = one.kills[0];
    if (!kill) throw new Error('no kill');
    const told = (change: Partial<typeof kill>) => tell({ kind: 'kill', t: 40, kill: { ...kill, ...change } }, game, one);
    expect(told({})).toEqual({ text: 'ann killed bob', more: 'Phantom, 49 m' });
    expect(told({ with: null, killerPos: null })).toEqual({ text: 'ann killed bob', more: '' });
    expect(told({ killer: 'cat', kind: 'team' }).text).toBe('cat killed their teammate bob');
    expect(told({ killer: 'bob', kind: 'self', killerPos: null, with: null })).toEqual({ text: 'bob died without an enemy', more: '' });
    expect(moments(one).map((m) => tell(m, game, one, sites).text)).toEqual(['Spike planted on A', 'ann killed bob', 'cat revived bob', 'Spike exploded']);
    expect(metersApart(null, [0, 0])).toBeNull();
  });
});

describe('the clock', () => {
  const clock = useClock.getState();

  it('opens paused when the barriers drop or where it is told to, and keeps only the speed', () => {
    clock.open('s1-1', played(1, { start: -80 }));
    expect(useClock.getState()).toMatchObject({ time: 0, from: -30, to: 82, playing: false });
    clock.setSpeed(2);
    clock.select({ kind: 'player', id: 'ann' });
    clock.seek(50);
    clock.open('s1-1', played(2));
    expect(useClock.getState()).toMatchObject({ round: 2, time: 0, speed: 2, selected: null, playing: false });
    clock.open('s1-1', played(2), { t: 500, selected: { kind: 'team', id: '1' } });
    expect(useClock.getState()).toMatchObject({ time: 82, selected: { kind: 'team', id: '1' } });
    clock.setSpeed(1);
  });

  it('plays at its speed, stops at the end, and then starts over', () => {
    clock.open('s1-1', played());
    clock.tick(0.1);
    expect(useClock.getState().time, 'paused').toBe(0);
    clock.setSpeed(4);
    clock.play();
    clock.tick(0.1);
    expect(useClock.getState().time).toBeCloseTo(0.4);
    clock.tick(60);
    expect(useClock.getState().time, 'a tab that was hidden for a minute does not jump').toBeCloseTo(1.4);
    clock.seek(500);
    expect(useClock.getState().time).toBe(82);
    clock.tick(0.1);
    expect(useClock.getState().playing).toBe(false);
    clock.play();
    expect(useClock.getState()).toMatchObject({ time: 0, playing: true });
    clock.pause();
    clock.setSpeed(1);
  });
});

it('tells agents with the same first letter apart', () => {
  const team = (...agents: string[]) => agents.map((agent) => ({ id: agent, name: agent, team: '1', agent }));
  expect(letters(team('sova', 'sage', 'jett'))).toEqual({ sova: 'So', sage: 'Sa', jett: 'J' });
  expect(letters(team('breach', 'brimstone'))).toEqual({ breach: 'Be', brimstone: 'Bi' });
  expect(letters(team('kay/o', 'killjoy'))).toEqual({ 'kay/o': 'Ka', killjoy: 'Ki' });
  expect(letters([...team('sova'), { id: 'x', name: 'x', team: '2', agent: 'sage' }]), 'the other team has its own shape').toEqual({ sova: 'S', x: 'S' });
});

describe('the map on the screen', () => {
  const bounds = { minX: 0, minY: 0, maxX: 1000, maxY: 2000 };

  it('points GRID x up and y right, in one scale', () => {
    const view = fit(bounds, 836, 636);
    expect(view.scale).toBeCloseTo(0.4);
    expect(view.at([1000, 0])).toEqual([18, 118]);
    expect(view.at([0, 2000])).toEqual([818, 518]);
  });

  it('uses the image, and then the positions, where no map was built', () => {
    const image = { left: -100, top: 900, width: 2000, height: 1500 };
    expect(boundsOf(null, image, game)).toEqual({ minX: -600, minY: -100, maxX: 900, maxY: 1900 });
    expect(boundsOf(null, null, match({ bounds: [1, 2, 3, 4] }))).toEqual({ minX: 1, minY: 2, maxX: 3, maxY: 4 });
  });
});

it('paints a minimap without blue or orange', () => {
  const colors: MapColors = { floor: fromHex('#ffffff'), raised: fromHex('#eeeef2'), site: fromHex('#e6e6eb'), line: fromHex('#92929b') };
  const riot = [118, 118, 118, 255, 150, 150, 150, 255, 255, 255, 255, 255, 154, 150, 118, 255, 60, 200, 170, 255, 9, 9, 9, 0];
  const pixels = new Uint8ClampedArray(riot);
  recolor(pixels, colors);
  const made = Array.from({ length: 6 }, (_, i) => [...pixels.slice(i * 4, i * 4 + 4)]);
  expect(made).toEqual([[...colors.floor, 255], [...colors.raised, 255], [...colors.line, 255], [...colors.site, 255], [...colors.line, 255], [9, 9, 9, 0]]);
});
