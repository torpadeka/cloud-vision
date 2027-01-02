import { useEffect, useSyncExternalStore } from 'react';
import { loadOurPlan, saveOurPlan } from '../data/load';
import type { Side } from '../data/types';

/** The coach's own text of one team, map and side. */
export type Note =
  | { step: 'loading' }
  | { step: 'failed' }
  | { step: 'loaded' | 'saving' | 'saved'; text: string }
  | { step: 'unsaved'; text: string; problem: string };

// Kept outside the components: the text and a save on its way outlive the view, the page and the choice of games.
const notes = new Map<string, Note>();
const listeners = new Set<() => void>();
const LOADING: Note = { step: 'loading' };

function set(key: string, note: Note) {
  notes.set(key, note);
  for (const changed of listeners) changed();
}

const listen = (changed: () => void) => {
  listeners.add(changed);
  return () => void listeners.delete(changed);
};

/** For tests, which share this module. */
export const forgetOurPlans = () => notes.clear();

/** One request at a time, always with the newest text, so an older one can't land last. */
async function send(key: string, team: string, mapFile: string, side: Side) {
  for (;;) {
    const { text } = notes.get(key) as { text: string };
    const problem = await saveOurPlan(team, mapFile, side, text);
    if ((notes.get(key) as { text: string } | undefined)?.text !== text) {
      if (notes.has(key)) continue;
      return;
    }
    set(key, problem ? { step: 'unsaved', text, problem } : { step: 'saved', text });
    return;
  }
}

export function useOurPlan(team: string, mapFile: string, side: Side, canSave: boolean): { note: Note; write: (text: string) => void } {
  const key = JSON.stringify([team, mapFile, side]);
  const note = useSyncExternalStore(listen, () => notes.get(key)) ?? (canSave ? LOADING : { step: 'loaded' as const, text: '' });

  useEffect(() => {
    // A failed load is tried again the next time the field appears.
    const old = notes.get(key);
    if (!canSave || (old && old.step !== 'failed')) return;
    set(key, LOADING);
    loadOurPlan(team, mapFile, side).then(
      ({ text }) => set(key, { step: 'loaded', text }),
      () => set(key, { step: 'failed' }),
    );
  }, [key, team, mapFile, side, canSave]);

  const write = (text: string) => {
    const busy = notes.get(key)?.step === 'saving';
    set(key, { step: canSave ? 'saving' : 'loaded', text });
    if (canSave && !busy) void send(key, team, mapFile, side);
  };

  return { note, write };
}
