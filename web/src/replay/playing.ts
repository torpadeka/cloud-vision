import { type MouseEvent, useEffect } from 'react';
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

/** Space plays and pauses. The arrows move by a second, and with Shift to the next or previous event if there are any. Escape clears the filter. */
export function useKeys(onStep?: (way: 'next' | 'previous') => void) {
  useEffect(() => {
    const press = (e: KeyboardEvent) => {
      const { time, playing, play, pause, seek, selected, select } = useClock.getState();
      const target = e.target instanceof Element ? e.target : document.body;
      if (e.defaultPrevented || e.ctrlKey || e.metaKey || e.altKey || target.closest('input:not([type=range]), select, textarea')) return;
      if (e.key === ' ') {
        // The browser already presses a button or opens a menu that was reached with the keyboard.
        if (target.closest('button, summary')) return;
        if (!e.repeat) (playing ? pause : play)();
      } else if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') {
        const way = e.key === 'ArrowRight' ? 1 : -1;
        if (e.shiftKey && onStep) onStep(way > 0 ? 'next' : 'previous');
        else seek(time + way);
      } else if (e.key === 'Escape' && selected) select(null);
      else return;
      e.preventDefault();
    };
    window.addEventListener('keydown', press);
    return () => window.removeEventListener('keydown', press);
  }, [onStep]);
}

/** After a click with the mouse, the space bar should play and pause again instead of pressing the same button. */
export function leaveControl(e: MouseEvent) {
  if (e.detail > 0 && e.target instanceof Element) e.target.closest<HTMLElement>('button, a, input')?.blur();
}
