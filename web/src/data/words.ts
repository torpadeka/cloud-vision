import type { Buy, EndReason } from './types';

/** "haven" becomes "Haven". */
export const mapName = (id: string) => id.charAt(0).toUpperCase() + id.slice(1);

export const BUY: Record<Buy, string> = { pistol: 'Pistol', gun: 'Gun round', low: 'Low buy' };

export const HOW: Record<EndReason, string> = {
  opponentEliminated: 'Everyone eliminated',
  bombDefused: 'Spike defused',
  bombExploded: 'Spike exploded',
  timeExpired: 'Time ran out',
};

const DAY = new Intl.DateTimeFormat('en-GB', { day: 'numeric', month: 'short', year: 'numeric', timeZone: 'UTC' });

/** "2026-01-02" becomes "2 Jan 2026". */
export function day(date: string): string {
  const parsed = new Date(`${date}T00:00:00Z`);
  return Number.isNaN(parsed.getTime()) ? date : DAY.format(parsed);
}

/** 83.4 becomes "1:23". */
export function clock(seconds: number): string {
  const whole = Math.floor(Math.max(0, seconds));
  return `${Math.floor(whole / 60)}:${String(whole % 60).padStart(2, '0')}`;
}

export const count = (n: number, one: string, many = `${one}s`) => `${n.toLocaleString('en-US')} ${n === 1 ? one : many}`;

/** A tiny cost keeps its digits, so it never reads as $0.00. */
export const dollars = (cost: number) => cost.toLocaleString('en-US', { style: 'currency', currency: 'USD', ...(cost > 0 && cost < 0.01 && { maximumSignificantDigits: 2 }) });

/** A time that is left, rounded up like in the game: 0:01 until it is over. */
export const countdown = (seconds: number) => clock(Math.ceil(seconds - 1e-6));

/** "kay/o" becomes "KAY/O". */
export const agentName = (id: string) => (id === 'kay/o' ? 'KAY/O' : nameOf(id));

/** "shock-bolt" becomes "Shock Bolt". */
export const nameOf = (id: string) => id.replace(/(^|-)(\w)/g, (_, dash: string, letter: string) => (dash ? ' ' : '') + letter.toUpperCase());
