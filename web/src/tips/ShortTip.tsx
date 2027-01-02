import { type ReactNode, useState } from 'react';
import { writeTip } from '../data/load';
import type { CounterBrief } from '../data/types';

export function PracticeNote() {
  return <p className="beaten-note">Ideas to test in practice, not proven counters.</p>;
}

interface Props {
  game: string;
  practiceAs: 'attackers' | 'defenders';
  initial: CounterBrief;
  renderRound: (id: string, rounds: string[], cue: boolean) => ReactNode;
}

export function ShortTip({ game, practiceAs, initial, renderRound }: Props) {
  const [brief, setBrief] = useState(initial);
  const [busy, setBusy] = useState(false);
  const written = brief.lines.some((line) => line.model);
  async function write() {
    setBusy(true);
    const result = await writeTip(game, initial.key);
    setBrief('lines' in result ? result : { ...brief, problem: result.problem });
    setBusy(false);
  }
  return (
    <section className="counter-tip" aria-label="Counter tip" aria-busy={busy}>
      {brief.lines.map(({ kind, text, model, rounds }, i) => (
        <div key={i}>
          {brief.lines[i - 1]?.kind !== kind && (
            <>
              <h3>{kind}</h3>
              {kind === 'When it was beaten' && (
                <p className="hint">Compare rounds with the same plan. The counts alone can't tell us whether the action helped.</p>
              )}
              {kind === 'Test in practice' && (
                <p className="hint">Play as the {practiceAs}. Open an example and rewind to check where players stood and when they used utility.</p>
              )}
            </>
          )}
          <p>{text}</p>
          <small>
            {kind === 'When it was beaten' && 'Examples: '}
            {rounds.map((id, index) => (
              <span key={id}>
                {index > 0 && ' · '}
                {renderRound(id, rounds, kind === 'Spot it')}
              </span>
            ))}
            {model && ` · Written by AI (${model})`}
          </small>
        </div>
      ))}
      {brief.lines.some((line) => line.kind === 'When it was beaten') && !brief.lines.some((line) => line.kind === 'Test in practice') && (
        <div>
          <h3>Test in practice</h3>
          <p>Nothing here to try. What was counted was more common when the plan worked. Watch the rounds to see what beat it.</p>
        </div>
      )}
      <PracticeNote />
      {brief.problem && <p className="hint" role="status">{brief.problem}</p>}
      {brief.canWrite && (
        <button className="link" type="button" disabled={busy} onClick={write}>
          {busy ? 'Writing…' : written ? 'Write again' : 'Write with AI'}
        </button>
      )}
    </section>
  );
}
