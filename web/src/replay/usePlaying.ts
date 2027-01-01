import { useEffect } from 'react';
import { useClock } from './clock';

/** Moves the clock while it plays. Nothing plays before the coach asks for it. */
export function usePlaying() {
  const playing = useClock((c) => c.playing);
  useEffect(() => {
    if (!playing) return;
    let last = performance.now();
    let next = requestAnimationFrame(function step(now) {
      useClock.getState().tick(Math.max(0, now - last) / 1000);
      last = now;
      next = requestAnimationFrame(step);
    });
    return () => cancelAnimationFrame(next);
  }, [playing]);
}
