import type { Match, Round } from '../data/types';
import { agentName, clock, countdown } from '../data/words';
import { type Site, tell } from './moments';
import { type Shown, timerAt } from './state';

/** The time on the round timer, such as "0:49". Before the barriers drop, it says so. */
export function timeOf(round: Round, t: number): string {
  const { phase, seconds } = timerAt(round, t);
  return phase === 'before' ? `${countdown(seconds)} before the barriers drop` : countdown(seconds);
}

/** What the data says about a player at this moment. */
export function describe({ player, where, died }: Shown['players'][number], match: Match, round: Round, sites: Site[] = []): { title: string; state: string } {
  const title = `${player.name}, ${agentName(player.agent)}`;
  if (died !== null) {
    const kill = round.kills.find((k) => k.victim === player.id && k.t === died);
    const how = kill && tell({ kind: 'kill', t: died, kill }, match, round, sites);
    if (!how) return { title, state: `Died at ${timeOf(round, died)}` };
    return { title, state: `Died at ${timeOf(round, died)}. ${how.text}${how.more && `: ${how.more}`}` };
  }
  if (where.kind === 'none') return { title, state: 'Not seen yet in this round' };
  if (where.kind === 'moving' || where.age < 1) return { title, state: 'Alive' };
  return { title, state: `Alive, last seen ${ago(where.age)}` };
}

export const ago = (seconds: number) => (seconds < 60 ? `${Math.floor(seconds)} s ago` : `${clock(seconds)} min ago`);
