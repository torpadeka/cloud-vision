import { useCallback, useEffect, useState } from 'react';
import { loadAiModels } from '../data/load';
import type { AiModels } from '../data/types';
import { count, dollars } from '../data/words';

/** OpenRouter's models that fit the app. Typing in the field above filters them. */
export function ModelPicker({ typed, onPick }: { typed: string; onPick: (id: string) => void }) {
  const [list, setList] = useState<AiModels | { problem: string } | null>(null);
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
  const first = (id: string) => (id === list.suggested ? 0 : id === list.fallback ? 1 : 2);
  const found = list.models.filter((m) => words.every((w) => `${m.id} ${m.name}`.toLowerCase().includes(w))).sort((a, b) => first(a.id) - first(b.id));
  const name = (id: string) => list.models.find((m) => m.id === id)?.name ?? id;
  return (
    <>
      {typed.trim() === list.suggested && <p className="hint">If this model gives no usable text, {name(list.fallback)} writes it instead. The test asks only this model.</p>}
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
                <span>
                  {m.name}
                  {m.id === list.suggested && <b className="tag">Suggested</b>}
                </span>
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
