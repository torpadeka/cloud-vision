import type { AiText as Text } from '../data/types';

/** "test-1:9" is round 9. */
function rounds(ids: string[]): string {
  const numbers = [...new Set(ids.map((id) => Number(id.slice(id.lastIndexOf(':') + 1))))].sort((a, b) => a - b);
  return numbers.length ? `${numbers.length === 1 ? 'Round' : 'Rounds'} ${numbers.join(', ')}` : '';
}

/** Short text about counted facts. A line is marked when AI wrote it. */
export function AiText({ text, onWriteAgain, busy = false }: { text: Text; onWriteAgain?: () => void; busy?: boolean }) {
  return (
    <div className="stack">
      {text.problem && <p className="note">{text.problem}</p>}
      <ul className="plain">
        {text.lines.map((line, i) => (
          <li key={i}>
            {line.text}
            <small>{[rounds(line.rounds), line.model !== null && `Written by AI (${line.model})`].filter(Boolean).join(' · ')}</small>
          </li>
        ))}
      </ul>
      {onWriteAgain && (
        <button type="button" className="go plain" aria-disabled={busy} onClick={busy ? undefined : onWriteAgain}>
          {busy ? 'Writing…' : 'Write again'}
        </button>
      )}
    </div>
  );
}
