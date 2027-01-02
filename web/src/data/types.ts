/** The files the importer writes. See src/cloudvision/importer/build.py and catalog.py. */

import type { OwnLanding } from './abilities';

export const FORMAT = 1;

export interface Catalog {
  format: number;
  /** By GRID's team ID, because names change between events. */
  teams: Record<string, TeamName>;
  series: Series[];
}

export interface TeamName {
  name: string;
  older: string[];
  /** Tells apart two teams that share a name. */
  hint: string;
}

export interface Series {
  id: string;
  date: string;
  event: string;
  stage: string;
  madeUp: boolean;
  teams: { id: string; name: string }[];
  games: Game[];
}

/** One map of a series. */
export interface Game {
  id: string;
  n: number;
  map: string;
  /** The name of the map file for `loadMap`. A map that was rebuilt has one file per version. */
  mapFile: string;
  /** In the order of the series' teams. */
  score: [number, number] | null;
  ready: boolean;
  whyNot: string | null;
}

export type Side = 'attack' | 'defense';
export type Buy = 'pistol' | 'gun' | 'low';
export type EndReason = 'opponentEliminated' | 'bombDefused' | 'bombExploded' | 'timeExpired';
export type Precision = 'good' | 'rough' | 'none';
/** Centimeters on GRID's axes. */
export type Spot = [x: number, y: number];
export type Vec3 = [x: number, y: number, z: number];

export interface Match {
  format: number;
  id: string;
  seriesId: string;
  number: number;
  map: string;
  date: string;
  event: string;
  madeUp: boolean;
  bounds: [minX: number, minY: number, maxX: number, maxY: number] | null;
  teams: { id: string; name: string; score: number }[];
  players: Player[];
  rounds: Round[];
}

export interface Player {
  id: string;
  name: string;
  team: string;
  agent: string;
}

/** All times are seconds after the barriers dropped. */
export interface Round {
  id: string;
  n: number;
  start: number;
  decided: number;
  end: number;
  winner: string;
  endReason: EndReason;
  teams: Record<string, { side: Side; buy: Buy; loadout: number; money: number }>;
  gear: Record<string, { items: string[]; abilities: Record<string, number>; loadout: number; money: number }>;
  positions: Record<string, [t: number, x: number, y: number][]>;
  casts: Cast[];
  kills: Kill[];
  revives: { t: number; player: string; by: string }[];
  damage: { t: number; from: string; to: string; with: string | null; amount: number; pos: Spot | null }[];
  plant: SpikeEvent | null;
  defuse: SpikeEvent | null;
}

export interface Cast {
  id: string;
  t: number;
  player: string;
  ability: string | null;
  slot: string | null;
  /** Where the player stood. Never where the ability landed. */
  pos: Vec3 | null;
  view: Vec3 | null;
  velocity: Vec3 | null;
  precision: Precision;
}

export interface Kill {
  t: number;
  kind: 'enemy' | 'team' | 'self';
  killer: string;
  victim: string;
  with: string | null;
  assists: string[];
  first: boolean;
  pos: Spot | null;
  killerPos: Spot | null;
}

export interface SpikeEvent {
  t: number;
  player: string | null;
  pos: Spot | null;
}

/** The shape of a map. See src/cloudvision/maps/file.py. */
export const MAP_FORMAT = 3;

/**
 * Lists with one value per square hold row after row: square (i, j) is at `i * size[1] + j`
 * and starts at `origin + (i, j) * cell`. Null means that there is no floor.
 */
export interface MapFile {
  format: number;
  map: string;
  madeUp: boolean;
  games: number;
  /** Side of a square in centimeters. */
  cell: number;
  origin: Spot;
  size: [rows: number, columns: number];
  /** Height of every square. */
  floor: (number | null)[];
  /** For every square, 0 if its height was measured, otherwise how many squares away it was copied from. */
  guessed: number[];
  /** Squares of a second floor. */
  upper: [i: number, j: number, height: number][];
  boxes: { corners: Spot[]; top: number; base: number }[];
  /** Each outline comes before its holes. */
  outline: Spot[][];
  ledges: [x0: number, y0: number, x1: number, y1: number, high: number, low: number][];
  sites: { name: string; pos: Spot }[];
  areaNames: string[];
  /** For every square, the attackers' area as a number in `areaNames`. */
  areas: (number | null)[];
  /** For every site, meters on foot from every square. */
  walk: (number | null)[][];
  check: MapCheck;
}

/** How the map did on games it was not built from. Shares go from 0 to 1. */
export interface MapCheck {
  heldBack: number;
  /** Unseen positions on measured floor, or right next to it. */
  onFloor: number;
  /** The same without the squares next to it. */
  onOwnSquare: number;
  within30cm: number;
  guessedFloor: number;
  guessedSeen: number;
  changedArea: number;
  /** Square meters that players used only in older or only in newer games. */
  movedArea: number;
  use3d: boolean;
  /** A sentence for the page when 3D is off. */
  why2d: string | null;
  areaRounds: number;
  areaHit: number;
  areaBase: number;
  areaLearned: number;
  usePlans: boolean;
}

export interface Places {
  format: number;
  map: string;
  names: string[];
  /** For every square, a number in `names`, or -1. */
  squares: number[];
}

/** How the win chance moved in one match. See src/cloudvision/analysis/win_chance.py. */
export const WIN_CHANCES_FORMAT = 1;

export interface WinChances {
  format: number;
  id: string;
  /** False where it failed its test. Then there are no rounds in here. */
  on: boolean;
  /** Rounds of other series that it learned from. */
  learned: number;
  /** For each 10 points, such as 70 to 80%: how often attackers won in unseen matches. */
  steps: { from: number; moments: number; said: number; won: number }[];
  /** By round number. All chances are the attackers', from 0 to 1. */
  rounds: Record<string, RoundSwing>;
  /** The largest swing first. */
  keyRounds: KeyRound[];
}

/** `start`, all steps and `notCredited` add up to `end`. */
export interface RoundSwing {
  start: number;
  end: number;
  steps: { t: number; kind: 'kill' | 'plant' | 'defuse'; player: string | null; victim: string | null; before: number; after: number }[];
  notCredited: number;
}

export interface KeyRound {
  id: string;
  n: number;
  t: number;
  why: 'swing' | 'comeback';
  /** Who won it. */
  team: string;
  swing: number;
  text: string;
}

/** What each player did in one match. See src/cloudvision/analysis/players.py. */
export const PLAYERS_FORMAT = 1;

export interface PlayerCounts {
  format: number;
  id: string;
  /** False where the win chance is off or was never worked out. */
  hasSwing: boolean;
  players: PlayerCount[];
}

/** One moment of one round. */
export type At = { n: number; t: number };

export interface PlayerCount {
  id: string;
  rounds: number[];
  /** Percentage points per round, for the player's own team. */
  swing: { points: number; rounds: number } | null;
  openingWon: At[];
  openingLost: At[];
  trades: At[];
  /** `t` is when they were alone, and `against` how many enemies were left then. */
  clutches: (At & { against: number; won: boolean })[];
}

/** What both teams did early in each round of one match. See src/cloudvision/analysis/plans.py. */
export const PLANS_FORMAT = 1;

export interface TeamPlans {
  format: number;
  id: string;
  /** Why there are no plans, in a sentence for the page. */
  why: string | null;
  /** In the order of a defense such as 3-2. */
  sites: string[];
  /** One per team, side and round type that came up. */
  groups: PlanGroup[];
}

export interface PlanGroup {
  mapFile: string;
  team: string;
  side: Side;
  buy: Buy;
  /** All rounds the plans below are counted out of. */
  rounds: number;
  /** The most used one first, with the IDs of its rounds. */
  plans: { name: string; rounds: string[]; won: string[] }[];
}

/** How plans were beaten. See src/cloudvision/analysis/beaten.py. */
export const BEATEN_FORMAT = 2;

export interface Beaten {
  format: number;
  id: string;
  /** Why there are no plans, in a sentence for the page. */
  why: string | null;
  /** One for every plan of both teams, over the open match and their five latest others on this map. */
  tips: PlanTip[];
}

export interface PlanTip {
  /** Older exports only have the evidence tables. */
  brief?: CounterBrief | null;
  sign?: (EarlySign & { place: string; times: Record<string, number> }) | null;
  replays?: Record<string, { date: string; teams: string[] }>;
  team: string;
  side: Side;
  buy: Buy;
  plan: string;
  /** How many of the team's games are not imported yet. */
  missing: number;
  /** IDs of this team's beaten rounds: in this match, and in its other games, newest first. */
  here: string[];
  elsewhere: string[];
  /** Where the facts come from, or null if there are too few rounds anywhere. The numbers below count these rounds. */
  source: 'team' | 'others' | null;
  beaten: number;
  games: number;
  worked: number;
  did: BeatenFact[];
  ended: BeatenFact[];
  /** What held up for all teams on this map, in sentences. */
  rules: string[];
  /** A sentence if it was tested and nothing held up. */
  noRule: string | null;
  /** Without a source, every round that was found. */
  watch: { round: string; date: string; teams: { id: string; name: string; agents: string[] }[] }[];
}

export interface BeatenFact {
  id: string;
  /** Up to two examples even if the full round list is too long. */
  examples?: string[];
  text: string;
  /** Rounds in which it happened when the plan was beaten, and when it worked. */
  beaten: number;
  worked: number;
  same: boolean;
  /** Empty if there are too many to open together. */
  rounds: string[];
}

export interface CounterBrief {
  key: string;
  canWrite: boolean;
  problem: string | null;
  lines: (AiLine & { kind: 'Spot it' | 'When it was beaten' | 'Watch' | 'Test in practice' })[];
}

/** Which utility each player used, from where and when. See src/cloudvision/analysis/utility.py. */
export const LANDINGS_FORMAT = 1;

/** What is known about where a throw landed. `hurtNobody` is there for abilities whose damage would have shown it. */
export type Landing = { label: OwnLanding; hurtNobody?: boolean } | { label: 'estimated_area'; at: Spot; radius: number } | ConfirmedLanding;

/** Where somebody saw it land in a custom game and marked it by hand. */
export interface ConfirmedLanding {
  label: 'confirmed';
  id: string;
  at: Spot;
  note: string;
  /** "2026-01-02". */
  date: string;
  /** What this throw did, in the order it hit. Only the labels of a match have it. */
  hurt?: { player: string; amount: number }[];
}

/** What is known about where each throw landed, by round and by the throw's ID. */
export interface Landings {
  format: number;
  id: string;
  rounds: Record<string, Record<string, Landing>>;
}

export const UTILITY_FORMAT = 1;

export interface Utility {
  format: number;
  id: string;
  /** False until the map is built. Then no place has a name. */
  hasPlaces: boolean;
  /** The one used in the most rounds first. */
  rows: UtilityRow[];
  /** One per player, the most damage first. Weapons are left out. */
  damage: { player: string; amount: number; hits: (At & { ability: string; amount: number })[] }[];
}

export interface UtilityRow {
  team: string;
  side: Side;
  player: string;
  ability: string | null;
  /** Where the player stood. Never where it landed. */
  place: string | null;
  part: 'before' | 'early' | 'later' | 'planted';
  rounds: number;
  /** All rounds the player was in on this side. */
  of: number;
  throws: At[];
}

export const LINEUPS_FORMAT = 2;

/** What one team repeats over several games on one version of a map, from `/data/lineups`. */
export interface Lineups {
  format: number;
  team: string;
  /** IDs of the games, oldest first. */
  games: string[];
  hasPlaces: boolean;
  /** Names by player ID. */
  players: Record<string, string>;
  /** IDs of every round the team played on each side, in order. */
  rounds: Record<Side, string[]>;
  /** What a coach can prepare for best comes first. */
  abilities: RepeatedAbility[];
  /** Plans in gun rounds only. `why` and `sites` are as in `TeamPlans`. */
  plans: { why: string | null; sites: string[]; groups: PlanWithSigns[] };
  /** Why no confirmed landing shows, if the saved file can't be read. */
  confirmedProblem?: string | null;
}

export type PlanWithSigns = Omit<PlanGroup, 'plans'> & { plans: (PlanGroup['plans'][number] & { /** Three at most. */ signs: EarlySign[] })[] };

export const PLAYBOOK_FORMAT = 2;

/** What one team did over several games on one version of a map, from `/data/playbooks`. Every list of text is round IDs. */
export interface Playbook {
  format: number;
  team: string;
  hasPlaces: boolean;
  /** Oldest first. */
  games: { id: string; /** Of this team. */ players: { id: string; name: string; agent: string }[] }[];
  sides: Record<Side, PlaybookSide>;
  /** The marked habits first. Null with fewer than 3 games. */
  changes: Record<Side, Habit[]> | null;
  /** Plans in gun rounds only. `why` says why there are none on this map. */
  plans: { why: string | null; groups: PlaybookPlans[] };
}

/** A lineup, or starting with the Operator, in each game of the report. See src/cloudvision/analysis/changes.py. */
export interface Habit {
  player: string;
  /** Null for the Operator. */
  agent: string | null;
  ability: string | null;
  /** The number of the spot in `RepeatedAbility`, from 1. Null for the Operator and for what is new. */
  spot: number | null;
  place: string | null;
  t: number;
  /** The rounds of each game, oldest game first. */
  games: string[][];
  /** Whether the player was in that game, on this agent. */
  played: boolean[];
  /** In the latest game. `close`: the player did not use it, but somebody on the team did almost the same. */
  mark: 'gone' | 'new' | 'close' | null;
  close: string[];
}

export interface PlaybookSide {
  rounds: string[];
  won: string[];
  buys: Record<Buy, { rounds: string[]; won: string[] }>;
  /** One row for each site, then `none` for no plant, then `unknown` if a plant has no site. `all` has the won rounds too. */
  lost: { plant: string; rounds: string[]; bothFull: string[]; all: string[] }[];
  /** The ten that were used in the most rounds. `of` is how many rounds the player was in, `t` the middle of all times. */
  utility: { player: string; ability: string | null; place: string | null; part: UtilityRow['part']; rounds: string[]; of: number; t: number }[];
  operator: {
    holders: { player: string; rounds: string[]; won: string[] }[];
    /** At 10 seconds. */
    spots: { player: string; place: string | null; rounds: string[] }[];
    /** Opening duels of the Operator player. */
    won: { round: string; t: number; player: string }[];
    lost: { round: string; t: number; player: string }[];
  };
}

export interface PlaybookPlans {
  side: Side;
  rounds: number;
  /** Gun rounds on this side of the teams they faced, in the same games. */
  facedRounds: number;
  /** The one used most comes first. */
  plans: (PlanRounds & {
    name: string;
    lost: { reason: EndReason; rounds: string[] }[];
    /** Where each player stood at 10 seconds, the spot with the most rounds first. */
    spots: PlaybookSpot[];
    /** The same plan of the teams they faced. */
    faced: PlanRounds;
  })[];
}

export interface PlanRounds {
  rounds: string[];
  won: string[];
  /** `t` is the middle of the times. */
  plants: { site: string; rounds: string[]; t: number }[];
  noPlant: string[];
  /** Planted, but the data doesn't say where. */
  siteUnknown: string[];
  /** Planted on another site than the one they grouped up toward. Null for a plan that names no site that clearly. */
  elsewhere: string[] | null;
}

export interface PlaybookSpot {
  player: string;
  pos: Spot;
  rounds: string[];
}

/** A lineup that the same plan often followed. See src/cloudvision/analysis/signs.py. */
export interface EarlySign {
  player: string;
  agent: string;
  ability: string;
  /** The number of the spot in `RepeatedAbility`, from 1. */
  spot: number;
  /** IDs of the gun rounds with this lineup, and of those with the plan. */
  rounds: string[];
  followed: string[];
  /** IDs of the rounds where it came after the 10 seconds at which the plan is read. */
  late: string[];
}

export interface RepeatedAbility {
  side: Side;
  player: string;
  agent: string;
  ability: string;
  /** IDs of the rounds it was used in, and of those where it came from one of the spots. */
  used: string[];
  repeated: string[];
  /** Null if it was used in too few rounds to tell. */
  label: 'prepare' | 'know' | 'mixed' | null;
  /** The one used in the most rounds comes first. */
  spots: LineupSpot[];
}

/** A lineup: the same ability from the same place with the same aim. */
export interface Stance {
  pos: Vec3;
  view: Vec3;
}

export interface LineupSpot {
  /** Where the player stood. Never where the ability landed. */
  pos: Vec3;
  view: Vec3;
  place: string | null;
  /** The middle of all its times. */
  t: number;
  rounds: number;
  games: number;
  /** Every throw was recorded roughly. */
  rough: boolean;
  /** `cast` is its ID in the round. */
  throws: { round: string; t: number; cast: string }[];
  /** What a landing of this spot is saved for. It is not always `pos` and `view`. */
  stance: Stance;
  /** `stance` is what it was saved for, which can be a lineup nearby. Then it may cover only some of the throws. */
  confirmed: (ConfirmedLanding & { stance: Stance; covers: number }) | null;
}

/** Who started a round with an Operator, and what came of it. See src/cloudvision/analysis/operator.py. */
export const OPERATOR_FORMAT = 1;

export interface OperatorProfile {
  format: number;
  id: string;
  /** False until the map is built. Then no place has a name. */
  hasPlaces: boolean;
  /** Both teams on both sides, also where nobody had one. */
  sides: OperatorSide[];
}

export interface OperatorSide {
  team: string;
  side: Side;
  /** All rounds of the team on this side. */
  rounds: number;
  holders: { player: string; rounds: number[]; won: number[] }[];
  /** Where the holders stood at 10 seconds. */
  early: HoldingSpot[];
  /** Where kills with an Operator came from, also with one that was picked up. */
  kills: HoldingSpot[];
  /** Opening duels of the holders. */
  won: Duel[];
  lost: Duel[];
}

export interface HoldingSpot {
  player: string;
  place: string | null;
  pos: Spot;
  rounds: number;
  times: At[];
}

export type Duel = At & { killer: string; victim: string; with: string | null; /** Where the killer stood. */ place: string | null };

/** Our own flat drawing of a map. See src/cloudvision/maps/flat.py. */
export const DRAWING_FORMAT = 1;

export interface Drawing {
  format: number;
  map: string;
  madeUp: boolean;
  /** Outlines and holes. Drawn with the even-odd rule. */
  outline: Spot[][];
  /** From the bottom to the top. Heights go from 0, the lowest floor, to 1. */
  surfaces: Surface[];
  ledges: Spot[][];
  sites: { name: string; pos: Spot }[];
  names: { name: string; pos: Spot }[];
}

export type Surface = { rings: Spot[][] } & (
  | { kind: 'floor'; height: number }
  | { kind: 'ramp'; low: number; high: number; foot: Spot; top: Spot }
  /** Something to stand on or hide behind. */
  | { kind: 'block' }
  /** Players can also walk underneath. */
  | { kind: 'below' }
);

/** Where Riot's minimap image lies: GRID's y at its left edge, x at its top edge, and its size in centimeters. */
export interface MinimapPlace {
  left: number;
  top: number;
  width: number;
  height: number;
}

/** How likely each site is, every 5 seconds of every round. Only maps that passed their test have this file. */
export const SITE_CHANCES_FORMAT = 1;

export interface SiteChances {
  format: number;
  id: string;
  map: string;
  sites: string[];
  /** All rounds on this map that the model was built from. For one match, it uses only those from other series. */
  learned: number;
  /** How it did on unseen series. `right`, `counting` and `rounds` are at 20 seconds. */
  test: {
    rounds: number;
    right: number;
    /** How often a model that only counts players near each site was right. */
    counting: number;
    /** Values that named a site, and how many of those were right. */
    sure: number;
    sureRight: number;
    /** The site it misses most. */
    weak: { site: string; found: number; planted: number };
  };
  /** By round number. Entry k is the value at 5 * k seconds: whole percents in the order of `sites`. */
  rounds: Record<string, number[][]>;
  /** Where the spike went, by round number. Rounds without a known place are missing. */
  planted: Record<string, string>;
}

/** What the importer could not find. */
export interface Report {
  id: string;
  counts: Record<string, number>;
  playedAgain: number[];
  gaps: { what: string; text: string; rounds: number[] }[];
}

/** Something the server is working on. */
export interface Job {
  state: 'waiting' | 'running' | 'done' | 'failed';
  progress: number;
  problem: string | null;
}

export interface Status {
  app: 'cloudvision';
  version: string;
  hasGrid: boolean;
  howToGetGrid: string | null;
  samples: Job;
}

export type AiKind = 'off' | 'openrouter' | 'local' | 'other';

export interface AiStatus {
  on: boolean;
  kind: AiKind;
  service: string | null;
  url: string | null;
  model: string | null;
  hasKey: boolean;
  /** Last 4 characters. Null for a short key and for no key. */
  keyEnd: string | null;
  problem: string | null;
  /** Saved in the app, or from `.env`. Null if nothing is set up. */
  source: 'app' | 'env' | null;
  /** True if `.env` holds working settings. */
  inEnv: boolean;
}

/** What the user entered. Without a key, the server keeps the one that belongs to this address. */
export interface AiDraft {
  kind: AiKind;
  url: string;
  model: string;
  key: string | null;
}

/** OpenRouter's models that fit, and the ones the app suggests. */
export interface AiModels {
  models: AiModel[];
  suggested: string;
  /** Writes if the suggested model gives no usable text. */
  fallback: string;
}

/** A model on OpenRouter that fits the app. */
export interface AiModel {
  id: string;
  name: string;
  /** US dollars per million tokens. */
  input: number;
  output: number;
  /** Some providers may keep requests to look into abuse. */
  mayKeep: boolean;
}

export interface AiLine {
  text: string;
  facts: string[];
  /** Round IDs as in match files. */
  rounds: string[];
  /** Null means the fact's own sentence, not AI. */
  model: string | null;
}

/** The page for the players. See src/cloudvision/ai/player_plan.py. */
export const PLAYER_PLAN_FORMAT = 1;

export interface PlanLine {
  label: string;
  text: string;
  facts: string[];
  /** Round IDs as in match files. */
  rounds: string[];
  /** Null means made by code, not AI. */
  model: string | null;
  /** Where the rounds open, in seconds. */
  t: number;
}

/** `sides` are the opponent's sides. */
export interface PlayerPlanFile {
  format: number;
  team: string;
  /** The opponent's latest name. */
  name: string;
  games: { id: string }[];
  sides: Record<Side, PlanLine[]>;
}

export interface PlanDraft {
  key: string;
  accepted: boolean;
  lines: PlanLine[];
}

/** The saved AI drafts of one plan. */
export interface PlanDrafts {
  on: boolean;
  problem: string | null;
  drafts: Record<Side, PlanDraft | null>;
}

export interface AiText {
  lines: AiLine[];
  problem: string | null;
}

export interface AiTest {
  text: AiText;
  passed: number;
  removed: number;
  seconds: number;
  /** US dollars. */
  cost: number | null;
}

/** Rounds in which other teams stood in nearly the same places. See data/similar and data/similar-plans. */
export const SIMILAR_FORMAT = 1;

export interface Similar {
  /** The round the others are compared to. */
  from: string;
  /** How many of the closest rounds were counted, how many of them were lost, and by how many teams they were played. */
  closest: number;
  closestLost: number;
  teams: number;
  /** All gun rounds that were searched: this side and map, without the games of the team itself. */
  usual: { rounds: number; lost: number };
  /** The closest ones. */
  lost: NearRound[];
  won: NearRound[];
}

export interface NearRound {
  round: string;
  /** Meters per player, on average. */
  apart: number;
  date: string;
  /** The team that stood like this first, then the one they played. */
  teams: { id: string; name: string; agents: string[] }[];
}

/** How well close rounds agreed on the plant site, in attack rounds. */
export interface SimilarTest {
  rounds: number;
  agree: number;
  /** The most common plant site, and in how many rounds it was used. */
  site: string;
  base: number;
}

interface SimilarFile {
  format: number;
  /** Why this is off, in a sentence for the page. */
  why: string | null;
  test: SimilarTest | null;
}

export interface MatchSimilar extends SimilarFile {
  id: string;
  /** One per team and gun round in which all five players were seen. */
  rounds: (Similar & { team: string; side: Side })[];
}

export interface PlanSimilar extends SimilarFile {
  team: string;
  games: string[];
  plans: (Similar & { side: Side; plan: string })[];
}

/** What the first screen of the public demo leads to. See src/cloudvision/start.py. */
export const START_FORMAT = 1;

export interface Start {
  format: number;
  round: { match: string; n: number; t: number; text: string; /** Rounds of other matches that the win chance comes from. */ learned: number } | null;
  throw: { match: string; n: number; cast: string; t: number; player: string; ability: string; amount: number; hurt: number } | null;
  summary: { match: string } | null;
  /** `map` is the map file. */
  tip: { team: string; name: string; map: string; side: Side; plan: string; beaten: number; worked: number } | null;
}
