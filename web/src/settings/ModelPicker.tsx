import { useCallback, useEffect, useState } from 'react';
import { loadAiModels } from '../data/load';
import type { AiModel } from '../data/types';
import { count, dollars } from '../data/words';

/** OpenRouter's models that fit the app. Typing in the field above filters them. */
export function ModelPicker({ typed, onPick }: { typed: string; onPick: (id: string) => void }) {
  const [list, setList] = useState<{ models: AiModel[] } | { problem: string } | null>(null);
  const load = useCallback(() => {
    setList(null);
    void loadAiModels().then(setList);
  }, []);
  useEffect(load, [load]);

  if (!list) return <p className="hint">Loading the models…</p>;
  if ('problem' in list)
    return (
      <>
        <p className="note">{list.problem}</p>
        <button type="button" className="link" onClick={load}>
          Load the models again
        </button>
      </>
    );
  const words = typed.toLowerCase().split(/\s+/).filter(Boolean);
  const found = list.models.filter((m) => words.every((w) => `${m.id} ${m.name}`.toLowerCase().includes(w)));
  return (
    <>
      <p className="hint" role="status">
        {found.length
          ? `${count(found.length, 'model')} with a fixed answer shape and no storage. Prices are for a million tokens, at the cheapest provider that fits.${words.length ? ` Clear the name to see all ${list.models.length}.` : ''}`
          : 'No model in the list fits this name. Models that store requests are left out.'}
      </p>
      {found.length > 0 && (
        <ul className="models" aria-label="Models that fit">
          {found.map((m) => (
            <li key={m.id}>
              <button type="button" aria-pressed={m.id === typed.trim()} onClick={() => onPick(m.id)}>
                <span>{m.name}</span>
                <span className="price">
                  {dollars(m.input)} in · {dollars(m.output)} out
                </span>
                <small>{m.id}</small>
                {m.mayKeep && <small className="price">may be kept to look into abuse</small>}
              </button>
            </li>
          ))}
        </ul>
      )}
    </>
  );
}
