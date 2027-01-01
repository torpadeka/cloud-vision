import { create } from 'zustand';
import type { Round } from '../data/types';
import type { At } from '../ui/route';
import type { Selection } from './selection';

export const SPEEDS = [0.5, 1, 2, 4] as const;
export type Speed = (typeof SPEEDS)[number];

/** Seconds before the barriers drop. Rounds can wait longer than that, but then nothing happens. */
const EARLIEST = -30;
/** Seconds. The browser stops drawing a hidden tab, and the round must not jump ahead after that. */
const LONGEST_STEP = 0.25;

/** One clock for everything that shows a round: the 2D replay now, the event list and 3D later. */
export interface Clock {
  match: string | null;
  round: number | null;
  /** Instead of one round, a list of them, see `readList`. */
  list: string | null;
  /** Seconds after the barriers dropped. */
  time: number;
  from: number;
  to: number;
  speed: Speed;
  playing: boolean;
  selected: Selection | null;
  /** ID of the event that was clicked, see RoundEvent. */
  event: string | null;
  /** Show a round, paused, at the moment the barriers drop unless told otherwise. Only the speed stays. */
  open: (match: string, round: Round, at?: At) => void;
  /** The same for many rounds at once. The bar reaches from the earliest start to the last decision. */
  openTogether: (list: string, rounds: Round[], at?: At) => void;
  seek: (time: number) => void;
  /** Stop at the exact moment of an event, also when it is earlier than the bar starts. */
  show: (time: number, event: string | null) => void;
  play: () => void;
  pause: () => void;
  setSpeed: (speed: Speed) => void;
  select: (selected: Selection | null) => void;
  /** Real seconds went by. */
  tick: (seconds: number) => void;
}

const startOf = (round: Round) => Math.min(0, Math.max(round.start, EARLIEST));

/** An event can be earlier than the bar starts. From there, time goes on as usual, but not further back. */
const within = (time: number, now: Pick<Clock, 'from' | 'to' | 'time'>) => Math.min(now.to, Math.max(Math.min(now.from, now.time), time));

export const useClock = create<Clock>()((set) => ({
  match: null,
  round: null,
  list: null,
  time: 0,
  from: 0,
  to: 0,
  speed: 1,
  playing: false,
  selected: null,
  event: null,
  open: (match, round, { t = 0, selected = null } = {}) => {
    const range = { from: startOf(round), to: Math.max(round.end, round.decided, 0) };
    set({ match, round: round.n, list: null, ...range, time: within(t, { ...range, time: round.start }), playing: false, selected, event: null });
  },
  openTogether: (list, rounds, { t = 0, selected = null } = {}) => {
    const range = { from: Math.min(0, ...rounds.map(startOf)), to: Math.max(0, ...rounds.map((r) => r.decided)) };
    const earliest = Math.min(0, ...rounds.map((r) => r.start));
    set({ match: null, round: null, list, ...range, time: within(t, { ...range, time: earliest }), playing: false, selected, event: null });
  },
  seek: (time) => set((now) => ({ time: within(time, now) })),
  show: (time, event) => set({ time, event, playing: false }),
  // At the end, it starts again from the moment the barriers drop.
  play: () => set((now) => ({ playing: true, time: now.time >= now.to ? 0 : now.time })),
  pause: () => set({ playing: false }),
  setSpeed: (speed) => set({ speed }),
  select: (selected) => set({ selected }),
  tick: (seconds) =>
    set((now) => {
      if (!now.playing) return now;
      const time = within(now.time + Math.min(seconds, LONGEST_STEP) * now.speed, now);
      return { time, playing: time < now.to };
    }),
}));
