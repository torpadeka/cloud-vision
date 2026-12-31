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
  /** Seconds after the barriers dropped. */
  time: number;
  from: number;
  to: number;
  speed: Speed;
  playing: boolean;
  selected: Selection | null;
  /** Show a round, paused, at the moment the barriers drop unless told otherwise. Only the speed stays. */
  open: (match: string, round: Round, at?: At) => void;
  seek: (time: number) => void;
  play: () => void;
  pause: () => void;
  setSpeed: (speed: Speed) => void;
  select: (selected: Selection | null) => void;
  /** Real seconds went by. */
  tick: (seconds: number) => void;
}

const within = (time: number, { from, to }: Pick<Clock, 'from' | 'to'>) => Math.min(to, Math.max(from, time));

export const useClock = create<Clock>()((set) => ({
  match: null,
  round: null,
  time: 0,
  from: 0,
  to: 0,
  speed: 1,
  playing: false,
  selected: null,
  open: (match, round, { t = 0, selected = null } = {}) => {
    const range = { from: Math.min(0, Math.max(round.start, EARLIEST)), to: Math.max(round.end, round.decided, 0) };
    set({ match, round: round.n, ...range, time: within(t, range), playing: false, selected });
  },
  seek: (time) => set((now) => ({ time: within(time, now) })),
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
