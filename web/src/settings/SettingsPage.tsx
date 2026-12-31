import { useCallback, useEffect, useState } from 'react';
import { loadAi, testAi, type TestRun } from '../data/load';
import type { AiStatus, AiTest } from '../data/types';
import { count } from '../data/words';
import { AiText } from '../ui/AiText';
import { Message } from '../ui/parts';

export function SettingsPage() {
  return (
    <>
      <h1>Settings</h1>
      <section aria-labelledby="ai-text">
        <h2 id="ai-text">AI text</h2>
        <Ai />
      </section>
    </>
  );
}

function Ai() {
  const [ai, setAi] = useState<AiStatus | 'loading' | 'failed'>('loading');
  const load = useCallback(() => {
    setAi('loading');
    loadAi().then(setAi, () => setAi('failed'));
  }, []);
  useEffect(load, [load]);

  if (ai === 'loading') return <p className="hint">Loading…</p>;
  if (ai === 'failed')
    return (
      <Message
        title="The AI settings could not be loaded"
        action={
          <button type="button" className="go" onClick={load}>
            Try again
          </button>
        }
      >
        Check that CloudVision is still running on this computer.
      </Message>
    );
  return (
    <div className="stack">
      {ai.on ? (
        <>
          <dl className="facts">
            <dt>Service</dt>
            <dd>{ai.service}</dd>
            <dt>Address</dt>
            <dd>{ai.url}</dd>
            <dt>Model</dt>
            <dd>{ai.model}</dd>
            <dt>Key</dt>
            <dd>{ai.keyEnd ? `ends in ${ai.keyEnd}` : 'not shown or not set'}</dd>
          </dl>
          <Test />
        </>
      ) : (
        <>
          <p>AI text is off. Everything else works without it.</p>
          {ai.problem && <p className="note">{ai.problem}</p>}
          <p>
            To turn it on, set <code>CLOUDVISION_AI_URL</code>, <code>CLOUDVISION_AI_MODEL</code> and <code>CLOUDVISION_AI_KEY</code> in the <code>.env</code> file in the project folder, then restart CloudVision. The file <code>.env.example</code> shows how.
          </p>
        </>
      )}
      <p className="hint">
        These values come from <code>.env</code>, or from variables set on this computer.
      </p>
    </div>
  );
}

function Test() {
  const [running, setRunning] = useState(false);
  const [run, setRun] = useState<TestRun | null>(null);
  const start = async () => {
    if (running) return;
    setRunning(true);
    setRun(await testAi());
    setRunning(false);
  };

  return (
    <>
      <p>The test sends made-up facts, never match data.</p>
      <button type="button" className="go" aria-disabled={running} onClick={start}>
        {running ? 'Testing…' : 'Test the connection'}
      </button>
      <p className="hint" role="status">
        {running && 'Waiting for the answer. A model on this computer can take a few minutes.'}
      </p>
      <div className="stack" role="status">
        {run && 'problem' in run && <p className="note">{run.problem}</p>}
        {run && 'test' in run && (
          <>
            <p>{summary(run.test)}</p>
            <AiText text={run.test.text} onWriteAgain={start} busy={running} />
          </>
        )}
      </div>
    </>
  );
}

function summary({ passed, removed, seconds, cost }: AiTest): string {
  const all = passed + removed;
  return [
    all > 0 && `${passed} of ${count(all, 'line')} passed the checks.`,
    `It took ${seconds.toFixed(1)} seconds.`,
    cost === null ? 'The service did not report a cost.' : `It cost ${dollars(cost)}.`,
  ]
    .filter(Boolean)
    .join(' ');
}

/** A tiny cost keeps its digits, so it never reads as $0.00. */
const dollars = (cost: number) => cost.toLocaleString('en-US', { style: 'currency', currency: 'USD', ...(cost > 0 && cost < 0.01 && { maximumSignificantDigits: 2 }) });
