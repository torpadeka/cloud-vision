import { type Dispatch, type FormEvent, type SetStateAction, useState } from 'react';
import { abilityOf } from '../data/abilities';
import { removeLanding, saveLanding } from '../data/load';
import { count } from '../data/words';
import type { Lineups, LineupSpot, Spot, Stance } from '../data/types';
import { tellLanding } from '../replay/landing';

/** A landing that is being marked. The map and the form share it. */
export interface Draft {
  /** Which spot it is for, so it is dropped with that spot. */
  key: string;
  /** What it will be saved for: this spot, or what the landing that is changed was saved for. */
  stance: Stance;
  at: Spot | null;
  note: string;
  date: string;
  /** What was entered is on its way, so it can't be changed. */
  sending?: boolean;
  /** Set once it was saved: the counts of that moment. The form stays until newer ones are there. */
  sentFrom?: Lineups;
}

/** In the time of this computer, like "2026-01-02". */
const today = () => {
  const now = new Date();
  return new Date(now.getTime() - now.getTimezoneOffset() * 60_000).toISOString().slice(0, 10);
};

interface Props {
  id: string;
  spot: LineupSpot;
  ability: string;
  mapFile: string;
  /** False without the server. */
  canChange: boolean;
  draft: Draft | null;
  setDraft: Dispatch<SetStateAction<Draft | null>>;
  lineups: Lineups;
  onStart: () => void;
  /** Loads the lineups again. */
  onChanged: () => void;
}

/** Where the chosen spot lands, and the way to mark it after copying it in a custom game. */
export function ConfirmLanding({ id, spot, ability, mapFile, canChange, draft, setDraft, lineups, onStart, onChanged }: Props) {
  const { landing } = abilityOf(ability);
  const { label, why } = tellLanding(spot.confirmed ?? { label: landing });
  const partly = spot.confirmed && spot.confirmed.covers < spot.throws.length;
  const start = (from: LineupSpot['confirmed']) => {
    setDraft({ key: id, stance: from?.stance ?? spot.stance, at: from?.at ?? null, note: from?.note ?? '', date: from?.date ?? today() });
    onStart();
  };
  return (
    <div className="lands" role="group" aria-label="Where it lands">
      <h3>Where it lands</h3>
      <p><b>{label}.</b> {why}</p>
      {partly && <p>It was saved for a lineup close to this one and covers {spot.confirmed!.covers} of the {count(spot.throws.length, 'throw')} here.</p>}
      {/* A map screen places it, so where the player stood says nothing about the landing. */}
      {canChange && landing !== 'not_possible' && (
        draft ? (
          <MarkForm
            draft={draft}
            change={(part) => setDraft((now) => (now?.key === id ? { ...now, ...part } : now))}
            onCancel={() => setDraft(null)}
            onSave={async (at) => {
              const problem = await saveLanding({ map: mapFile, ability, ...draft.stance, at, note: draft.note.trim(), date: draft.date });
              if (!problem) {
                setDraft((now) => (now?.key === id ? { ...now, sentFrom: lineups } : now));
                onChanged();
              }
              return problem;
            }}
          />
        ) : spot.confirmed ? (
          <div className="lands-buttons">
            {partly && <button type="button" onClick={() => start(null)}>Mark for this lineup</button>}
            <button type="button" onClick={() => start(spot.confirmed)}>Change</button>
            <RemoveLanding key={spot.confirmed.id} id={spot.confirmed.id} onRemoved={onChanged} />
          </div>
        ) : (
          <div className="lands-buttons">
            <button type="button" onClick={() => start(null)}>Mark where it landed</button>
          </div>
        )
      )}
    </div>
  );
}

function MarkForm({ draft, change, onCancel, onSave }: { draft: Draft; change: (part: Partial<Draft>) => void; onCancel: () => void; onSave: (at: Spot) => Promise<string | null> }) {
  const { sending } = draft;
  const [problem, setProblem] = useState<string | null>(null);
  async function save(e: FormEvent) {
    e.preventDefault();
    if (!draft.at || !draft.date || sending) return;
    change({ sending: true });
    setProblem(null);
    const refused = await onSave(draft.at);
    if (!refused) return;
    setProblem(refused);
    change({ sending: false });
  }
  return (
    <form onSubmit={save}>
      <p className="hint">Copy the lineup in a custom game, then click the map where it landed.</p>
      <label>
        Note
        <input disabled={sending} value={draft.note} maxLength={200} onChange={(e) => change({ note: e.target.value })} />
      </label>
      <label>
        Date
        <input type="date" required disabled={sending} value={draft.date} onChange={(e) => change({ date: e.target.value })} />
      </label>
      {problem && <p role="alert">{problem}</p>}
      <div className="lands-buttons">
        <button type="submit" className="main" disabled={!draft.at || !draft.date || sending}>Save</button>
        <button type="button" disabled={sending} onClick={onCancel}>Cancel</button>
      </div>
    </form>
  );
}

/** A note can't be made again, so it asks once more. */
export function RemoveLanding({ id, label = 'Remove', onRemoved }: { id: string; label?: string; onRemoved: () => void }) {
  const [asking, setAsking] = useState(false);
  const [sending, setSending] = useState(false);
  const [problem, setProblem] = useState<string | null>(null);
  async function remove() {
    setSending(true);
    setProblem(null);
    const refused = await removeLanding(id);
    // After a removal the buttons stay off until the page has loaded what is left.
    if (!refused) return onRemoved();
    setProblem(refused);
    setSending(false);
  }
  return (
    <div className="remove-landing">
      {asking ? (
        <>
          <span>Remove it?</span>
          <button type="button" disabled={sending} onClick={remove}>Remove</button>
          <button type="button" autoFocus disabled={sending} onClick={() => setAsking(false)}>Keep it</button>
        </>
      ) : (
        <button type="button" onClick={() => setAsking(true)}>{label}</button>
      )}
      {problem && <p role="alert">{problem}</p>}
    </div>
  );
}
