import {
  type AiModels, type AiStatus, type AiTest, type Cast, type Catalog, type Drawing, DRAWING_FORMAT, type Job, MAP_FORMAT, type MapFile, type Match, type Places, type Round, type Series, type Status,
} from './data/types';

/** Small made-up data for tests. */

export const series = (id: string, change: Partial<Series> = {}): Series => ({
  id,
  date: '2026-01-02',
  event: 'Cup',
  stage: 'Final',
  madeUp: false,
  teams: [
    { id: '1', name: 'Red' },
    { id: '2', name: 'Blue' },
  ],
  games: [{ id: `${id}-1`, n: 1, map: 'haven', mapFile: 'haven', score: [13, 9], ready: false, whyNot: null }],
  ...change,
});

export const catalog = (...all: Series[]): Catalog => ({
  format: 1,
  teams: {
    '1': { name: 'Red', older: ['Old Red'], hint: '' },
    '2': { name: 'Blue', older: [], hint: '' },
    '3': { name: 'Twin', older: [], hint: '4 matches, 2025' },
    '4': { name: 'Twin', older: [], hint: '9 matches, 2026' },
  },
  series: all,
});

export const round = (n: number, change: Partial<Round> = {}): Round => ({
  id: `s1-1:${n}`,
  n,
  start: -30,
  decided: 61.4,
  end: 68.6,
  winner: '1',
  endReason: 'bombExploded',
  teams: { '1': { side: 'attack', buy: 'gun', loadout: 21_000, money: 4000 }, '2': { side: 'defense', buy: 'low', loadout: 3000, money: 900 } },
  gear: {},
  positions: {},
  casts: [],
  kills: [],
  revives: [],
  damage: [],
  plant: { t: 16.2, player: 'p1', pos: [0, 0] },
  defuse: null,
  ...change,
});

export const match = (change: Partial<Match> = {}): Match => ({
  format: 1,
  id: 's1-1',
  seriesId: 's1',
  number: 1,
  map: 'haven',
  date: '2026-01-02',
  event: 'Cup',
  madeUp: false,
  bounds: null,
  teams: [
    { id: '2', name: 'Blue', score: 9 },
    { id: '1', name: 'Red', score: 13 },
  ],
  players: [],
  rounds: [round(1), round(2, { winner: '2', endReason: 'opponentEliminated', plant: null })],
  ...change,
});

/** Two squares of floor and one without. */
export const mapFile = (change: Partial<MapFile> = {}): MapFile => ({
  format: MAP_FORMAT,
  map: 'foundry',
  madeUp: true,
  games: 8,
  cell: 50,
  origin: [0, 0],
  size: [1, 3],
  floor: [0, 20, null],
  guessed: [0, 1, 0],
  upper: [],
  boxes: [],
  outline: [[[0, 0], [50, 0], [50, 100], [0, 100]]],
  ledges: [],
  sites: [{ name: 'A', pos: [25, 25] }],
  areaNames: ['between', 'A'],
  areas: [1, 0, null],
  walk: [[0, 1, null]],
  check: {
    heldBack: 10, onFloor: 1, onOwnSquare: 1, within30cm: 0.97, guessedFloor: 0.5, guessedSeen: 0, changedArea: 0, movedArea: 0, use3d: true, why2d: null,
    areaRounds: 40, areaHit: 0.8, areaBase: 0.5, areaLearned: 0.8, usePlans: true,
  },
  ...change,
});

export const places = (change: Partial<Places> = {}): Places => ({ format: 1, map: 'foundry', names: ['A Lobby'], squares: [0, 0, -1], ...change });

/** Two players on each side. ann kills bob after the plant, and cat was last seen at 20 seconds. */
export const played = (n = 1, change: Partial<Round> = {}): Round =>
  round(n, {
    positions: {
      ann: [[-10, 0, 0], [20, 3000, 0], [24, 3400, 0], [40, 3400, 0]],
      dan: [[0, 100, 100]],
      bob: [[0, 0, 4000], [4, 400, 4000], [30, 500, 4000]],
      cat: [[0, 0, 3000], [20, 0, 3500]],
    },
    kills: [{ t: 40, killer: 'ann', victim: 'bob', with: 'phantom', kind: 'enemy', assists: [], first: true, pos: [500, 4000], killerPos: [3400, 0] }],
    plant: { t: 30, player: 'ann', pos: [3400, 0] },
    decided: 75,
    end: 82,
    ...change,
  });

export const cast = (id: string, t: number, player: string, ability: string | null, change: Partial<Cast> = {}): Cast => ({
  id, t, player, ability, slot: 'ABILITY_1', pos: [1000, 1000, 0], view: [1, 0, 0], velocity: [0, 0, 0], precision: 'good', ...change,
});

const player = (id: string, team: string, agent: string) => ({ id, name: id, team, agent });
export const players = [player('ann', '1', 'sova'), player('dan', '1', 'sage'), player('bob', '2', 'jett'), player('cat', '2', 'omen')];

/** A square of floor with a ramp, a block and a ledge. */
export const drawing = (change: Partial<Drawing> = {}): Drawing => ({
  format: DRAWING_FORMAT,
  map: 'haven',
  madeUp: false,
  outline: [[[-500, -500], [4500, -500], [4500, 4500], [-500, 4500]]],
  surfaces: [
    { kind: 'floor', height: 0, rings: [[[0, 0], [1000, 0], [1000, 1000]]] },
    { kind: 'floor', height: 1, rings: [[[2000, 0], [3000, 0], [3000, 1000]]] },
    { kind: 'ramp', low: 0, high: 1, foot: [1000, 0], top: [2000, 0], rings: [[[1000, 0], [2000, 0], [2000, 1000]]] },
    { kind: 'block', rings: [[[100, 100], [200, 100], [200, 200]]] },
  ],
  ledges: [[[3000, 0], [3000, 1000]]],
  sites: [{ name: 'A', pos: [3500, 0] }, { name: 'B', pos: [0, 4000] }],
  names: [{ name: 'A Lobby', pos: [500, 500] }],
  ...change,
});

const DONE: Job = { state: 'done', progress: 1, problem: null };
export const status = (change: Partial<Status> = {}): Status => ({ app: 'cloudvision', version: '0.1.0', hasGrid: true, howToGetGrid: null, samples: DONE, ...change });

export const aiOn: AiStatus = { on: true, kind: 'openrouter', service: 'OpenRouter', url: 'https://openrouter.ai/api/v1', model: 'maker/writer', hasKey: true, keyEnd: '1234', problem: null, source: 'env', inEnv: true };
export const aiOff: AiStatus = { on: false, kind: 'off', service: null, url: null, model: null, hasKey: false, keyEnd: null, problem: null, source: null, inEnv: false };

export const aiModels: AiModels = {
  suggested: 'maker/writer',
  fallback: 'maker/keeper',
  models: [
    { id: 'maker/keeper', name: 'Keeper', input: 0.05, output: 0.4, mayKeep: true },
    { id: 'maker/writer', name: 'Writer', input: 2, output: 10, mayKeep: false },
  ],
};

export const aiTest = (change: Partial<AiTest> = {}): AiTest => ({
  text: {
    lines: [
      { text: 'Red went to A in 3 rounds.', facts: ['f1'], rounds: ['test-1:7', 'test-1:2', 'test-1:5', 'test-2:5'], model: 'maker/writer' },
      { text: 'Blue lost round 9.', facts: ['f2'], rounds: ['test-1:9'], model: 'maker/writer' },
    ],
    problem: null,
  },
  passed: 5,
  removed: 1,
  seconds: 3.24,
  cost: 0.05,
  ...change,
});

/** Answers requests from a list of paths. Anything else is a 404. */
export function serve(files: Record<string, unknown>) {
  const asked: string[] = [];
  const answer = async (path: RequestInfo | URL, options?: RequestInit) => {
    const method = options?.method ?? 'GET';
    const key = `${method === 'GET' ? '' : `${method} `}${path}`;
    asked.push(key);
    let found = files[key];
    if (typeof found === 'function') found = await found(options);
    if (found instanceof Response) return found;
    if (found === undefined) return new Response('not found', { status: 404 });
    return new Response(typeof found === 'string' ? found : JSON.stringify(found), { headers: { 'content-type': 'application/json' } });
  };
  return { answer, asked };
}
