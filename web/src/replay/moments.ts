import { toolName } from '../data/abilities';
import type { Kill, Match, Round, Spot } from '../data/types';
import { HOW } from '../data/words';

/** Something that happened at one exact time. */
export type Moment =
  | { kind: 'kill'; t: number; kill: Kill }
  | { kind: 'revive'; t: number; player: string; by: string }
  | { kind: 'plant' | 'defuse'; t: number; player: string | null }
  /** The round ended without a player doing it. */
  | { kind: 'end'; t: number };

export type Site = { name: string; pos: Spot };

/** Everything that happened in a round, in order. */
export function moments(round: Round): Moment[] {
  const found: Moment[] = [
    ...round.kills.map((kill) => ({ kind: 'kill' as const, t: kill.t, kill })),
    ...round.revives.map((r) => ({ kind: 'revive' as const, ...r })),
  ];
  if (round.plant) found.push({ kind: 'plant', t: round.plant.t, player: round.plant.player });
  if (round.defuse) found.push({ kind: 'defuse', t: round.defuse.t, player: round.defuse.player });
  if (round.endReason === 'bombExploded' || round.endReason === 'timeExpired') found.push({ kind: 'end', t: round.decided });
  return found.sort((a, b) => a.t - b.t);
}

/** Where the buttons for the next and previous event stop. The start of the round counts too. */
const stops = (events: Moment[]) => [0, ...events.map((m) => m.t)].sort((a, b) => a - b);

export const nextStop = (events: Moment[], t: number) => stops(events).find((s) => s > t) ?? null;

/** While it plays, `slack` lets a second press get past the event that the first one went to. */
export const previousStop = (events: Moment[], t: number, slack = 0) => stops(events).findLast((s) => s < t - slack) ?? null;

/** Meters between two spots, or null if one is not known. */
export const metersApart = (a: Spot | null, b: Spot | null) => (a && b ? Math.round(Math.hypot(a[0] - b[0], a[1] - b[1]) / 100) : null);

/** " on A", or nothing if the data doesn't say where. The spike can only be planted on a site, so the closest one is right. */
function siteOf(pos: Spot | null, sites: Site[]): string {
  if (!pos || !sites.length) return '';
  const far = (s: Site) => Math.hypot(s.pos[0] - pos[0], s.pos[1] - pos[1]);
  return ` on ${sites.reduce((a, b) => (far(b) < far(a) ? b : a)).name}`;
}

/** One event in words, such as "ochre killed tongs" with "Snake Bite, 22 m". */
export function tell(moment: Moment, match: Match, round: Round, sites: Site[] = []): { text: string; more: string } {
  const name = (id: string | null) => match.players.find((p) => p.id === id)?.name ?? 'Someone';
  switch (moment.kind) {
    case 'kill': {
      const { killer, victim, kind, pos, killerPos } = moment.kill;
      const far = metersApart(pos, killerPos);
      const tool = moment.kill.with && toolName(moment.kill.with);
      if (kind === 'self') return { text: `${name(victim)} died without an enemy`, more: tool ?? '' };
      const more = [tool, far !== null && `${far} m`].filter(Boolean).join(', ');
      return { text: `${name(killer)} killed ${kind === 'team' ? 'their teammate ' : ''}${name(victim)}`, more };
    }
    case 'revive':
      return { text: `${name(moment.by)} revived ${name(moment.player)}`, more: '' };
    case 'plant':
      return { text: `Spike planted${siteOf(round.plant?.pos ?? null, sites)}`, more: moment.player ? `by ${name(moment.player)}` : '' };
    case 'defuse':
      return { text: 'Spike defused', more: moment.player ? `by ${name(moment.player)}` : '' };
    case 'end':
      return { text: HOW[round.endReason], more: '' };
  }
}
