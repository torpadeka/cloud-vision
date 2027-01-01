import type { Cast, Kill, Match, Player, Round, Spot } from '../data/types';
import { type Moment, moments } from './moments';
import { covers, involves, type Selection, showsPlayer } from './selection';
import { death, type Where, where } from './where';

/** Seconds. */
export const ROUND = 100;
export const SPIKE = 45;
/** A dot fades when its position is older than this. */
export const OLD = 5;
/** How long a kill's line and the text of an event stay. */
const SHOWN = 2.5;
/** How long the mark of an ability stays. This is not how long the ability lasts, which the data does not say. */
export const CAST_SHOWN = 5;

export interface Timer {
  phase: 'before' | 'round' | 'planted' | 'over';
  /** Counts down. */
  seconds: number;
}

export interface Shown {
  timer: Timer;
  players: { player: Player; where: Where; /** When they died, if they are dead. */ died: number | null; faded: boolean; /** Outside the filter. */ hidden: boolean }[];
  /** How many are alive, by team ID. */
  alive: Record<string, number>;
  /** Kills from the last moments. */
  kills: Kill[];
  /** Utility from the last moments. */
  casts: Cast[];
  spike: { state: 'planted' | 'defused' | 'exploded'; pos: Spot | null } | null;
  /** The last event, while it is still new. */
  latest: Moment | null;
}

/** The round timer. It stops when the round is decided. */
export function timerAt(round: Round, t: number): Timer {
  if (t < 0) return { phase: 'before', seconds: -t };
  const now = Math.min(t, round.decided);
  const phase = t >= round.decided ? 'over' : round.plant && t >= round.plant.t ? 'planted' : 'round';
  const left = round.plant && now >= round.plant.t ? round.plant.t + SPIKE - now : ROUND - now;
  return { phase, seconds: Math.max(0, left) };
}

/**
 * Everything on screen at time T. It depends on nothing else, so the same time always gives the same picture.
 * A selection narrows the events. The timer and who is alive always count everyone.
 */
export function stateAt(match: Match, round: Round, t: number, selected: Selection | null = null): Shown {
  const players = match.players.map((player) => {
    const found = where(round, player.id, t);
    return { player, where: found, died: death(round, player.id, t), faded: found.kind === 'last' && found.age > OLD, hidden: !covers(selected, player) };
  });
  const alive = Object.fromEntries(match.teams.map((team) => [team.id, players.filter((p) => p.player.team === team.id && p.died === null).length]));
  const isNew = (e: { t: number }, long = SHOWN) => e.t <= t && t - e.t < long;
  const events = moments(round).filter((m) => involves(selected, m, match, round));
  return {
    timer: timerAt(round, t),
    players,
    alive,
    kills: events.flatMap((m) => (m.kind === 'kill' && isNew(m) ? [m.kill] : [])),
    casts: round.casts.filter((c) => isNew(c, CAST_SHOWN) && showsPlayer(selected, c.player, match)),
    spike: events.some((m) => m.kind === 'plant' || m.kind === 'defuse') ? spikeAt(round, t) : null,
    latest: events.findLast((event) => isNew(event)) ?? null,
  };
}

function spikeAt(round: Round, t: number): Shown['spike'] {
  const { plant, defuse } = round;
  if (!plant || t < plant.t) return null;
  const pos = plant.pos ?? defuse?.pos ?? null;
  if (defuse && t >= defuse.t) return { state: 'defused', pos };
  return { state: round.endReason === 'bombExploded' && t >= round.decided ? 'exploded' : 'planted', pos };
}
