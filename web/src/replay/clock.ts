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

/** One clock for the replay, event list and 3D view. */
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
  /** ID of the event that was clicked, see RoundEvent. */
  event: string | null;
  /** The cast in the drawer stays put when the selected event moves to a kill or plant. */
  inspecting: string | null;
  closeThrow: () => void;
  /** Show a round, paused, at the moment the barriers drop unless told otherwise. Only the speed stays. */
  open: (match: string, round: Round, at?: At) => void;
  /** Many rounds at once. Like one round, the bar skips a long wait before the barriers drop. */
  compare: (from: number, to: number, time: number, selected: Selection | null) => void;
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

/** An event can be earlier than the bar starts. From there, time goes on as usual, but not further back. */
const within = (time: number, now: Pick<Clock, 'from' | 'to' | 'time'>) => Math.min(now.to, Math.max(Math.min(now.from, now.time), time));

export const useClock = create<Clock>()((set) => ({
  match: null,
  round: null,
  time: 0,
  from: 0,
  to: 0,
  speed: 1,
  playing: false,
  selected: null,
  event: null,
  inspecting: null,
  closeThrow: () => set({ inspecting: null }),
  open: (match, round, { t = 0, selected = null, cast } = {}) => {
    const range = { from: Math.min(0, Math.max(round.start, EARLIEST)), to: Math.max(round.end, round.decided, 0) };
    set({ match, round: round.n, ...range, time: within(t, { ...range, time: round.start }), playing: false, selected, event: cast ?? null, inspecting: cast ?? null });
  },
  compare: (from, to, time, selected) =>
    set({ match: null, round: null, from: Math.max(from, EARLIEST), to, time: Math.min(to, Math.max(from, time)), playing: false, selected, event: null, inspecting: null }),
  seek: (time) => set((now) => ({ time: within(time, now) })),
  show: (time, event) => set((now) => ({ time, event, playing: false, inspecting: event?.startsWith('c') ? event : now.inspecting })),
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
