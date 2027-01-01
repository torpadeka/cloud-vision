import { useCallback, useEffect, useRef, useState } from 'react';
import { dropSavedAi, loadAi, saveAi, testAi, type TestRun } from '../data/load';
import type { AiDraft, AiKind, AiStatus, AiTest } from '../data/types';
import { count, dollars } from '../data/words';
import { AiText } from '../ui/AiText';
import { Choice, Message } from '../ui/parts';
import { ModelPicker } from './ModelPicker';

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
    <Form ai={ai} onSaved={setAi} />
  );
}

function InUse({ ai }: { ai: AiStatus }) {
  const from = ai.source === 'app' ? 'Saved in the app' : 'From .env';
  if (!ai.on)
    return (
      <>
        <p>AI text is off. Everything else works without it.</p>
        {ai.problem && <p className="note">{ai.problem}</p>}
        {ai.source === 'app' && ai.inEnv && <p className="hint">This choice was saved in the app, so the service in .env is not used.</p>}
      </>
    );
  return (
    <dl className="facts">
      <dt>In use</dt>
      <dd>{from}</dd>
      <dt>Service</dt>
      <dd>{ai.service}</dd>
      <dt>Address</dt>
      <dd>{ai.url}</dd>
      <dt>Model</dt>
      <dd>{ai.model}</dd>
      <dt>Key</dt>
      <dd>{savedKey(ai)}</dd>
    </dl>
  );
}

const savedKey = (ai: AiStatus) => (ai.keyEnd ? `ends in ${ai.keyEnd}` : ai.hasKey ? 'saved' : 'none');

const KINDS: { value: AiKind; label: string; about: string }[] = [
  { value: 'off', label: 'Off', about: 'Every page shows the counted facts.' },
  { value: 'openrouter', label: 'OpenRouter', about: 'One key for many models. The app asks for no storage and no training.' },
  { value: 'local', label: 'A model on this PC', about: 'Ollama or LM Studio. No key, and nothing leaves this PC.' },
  { value: 'other', label: 'Another service', about: 'Any service with an OpenAI-style address.' },
];
const OLLAMA = 'http://127.0.0.1:11434/v1';
const LM_STUDIO = 'http://127.0.0.1:1234/v1';
const ADDRESS: Record<AiKind, string> = { off: '', openrouter: 'https://openrouter.ai/api/v1', local: OLLAMA, other: '' };

/** The fields for one choice: what is in use now, or the known address. */
const fields = (kind: AiKind, ai: AiStatus): AiDraft =>
  kind === ai.kind ? { kind, url: ai.url ?? '', model: ai.model ?? '', key: null } : { kind, url: ADDRESS[kind], model: '', key: null };

const tidy = (url: string) => url.trim().replace(/\/+$/, '').replace(/\/chat\/completions$/, '');

function Form({ ai, onSaved }: { ai: AiStatus; onSaved: (ai: AiStatus) => void }) {
  const [draft, setDraft] = useState(() => fields(ai.kind, ai));
  const [busy, setBusy] = useState<'saving' | 'testing' | null>(null);
  const [said, setSaid] = useState<string | null>(null);
  const [run, setRun] = useState<TestRun | null>(null);
  // An answer that arrives after a change is about something else, so it is dropped.
  const version = useRef(0);

  const change = (next: AiDraft) => {
    version.current += 1;
    setBusy((now) => (now === 'testing' ? null : now));
    setSaid(null);
    setRun(null);
    setDraft(next);
  };
  const edit = (part: Partial<AiDraft>) => change({ ...draft, ...part });

  const store = async (send: () => ReturnType<typeof saveAi>, done: string) => {
    if (busy) return;
    setBusy('saving');
    setSaid(null);
    const answer = await send();
    setBusy(null);
    if (!('on' in answer)) return setSaid(answer.problem);
    change(fields(answer.kind, answer));
    setSaid(done);
    onSaved(answer);
  };
  const test = async () => {
    if (busy) return;
    const mine = version.current;
    setBusy('testing');
    setSaid(null);
    const answer = await testAi(draft);
    if (mine !== version.current) return;
    setRun(answer);
    setBusy(null);
  };

  const sameAddress = ai.on && tidy(draft.url) === ai.url;
  const on = draft.kind !== 'off';
  return (
    <form
      className="ai"
      onSubmit={(event) => {
        event.preventDefault();
        void store(() => saveAi(draft), on ? 'Saved. AI text now uses this model.' : 'Saved. AI text is off.');
      }}
    >
      <fieldset disabled={busy === 'saving'}>
        <p className="hint">CloudVision counts everything itself. AI can turn those counts into short lines, and code checks each line before you see it.</p>
        <div className="kinds" role="group" aria-label="AI service">
          {KINDS.map(({ value, label, about }) => (
            <button key={value} type="button" aria-pressed={value === draft.kind} aria-label={label} aria-describedby={`ai-${value}`} onClick={() => change(fields(value, ai))}>
              <b>{label}</b>
              <span id={`ai-${value}`}>{about}</span>
            </button>
          ))}
        </div>
      </fieldset>
      <div className="stack">
        <InUse ai={ai} />
        <fieldset className="stack" disabled={busy === 'saving'}>
          {draft.kind === 'off' && ai.source === 'app' && ai.hasKey && <p className="hint">Saving this also removes the key saved in the app.</p>}
          {draft.kind === 'openrouter' && (
            <p className="hint">
              One key reaches many models. The app asks for no storage and no training on every request. Some providers may still keep requests to look into abuse. To rule them out too, turn on “ZDR only” in{' '}
              <a href="https://openrouter.ai/settings/privacy" target="_blank" rel="noreferrer">
                OpenRouter’s privacy settings
              </a>
              .
            </p>
          )}
          {draft.kind === 'local' && (
            <>
              <p className="hint">Nothing leaves this PC, and no key is needed. This is true for models that run here, not for cloud models that a program passes on.</p>
              <Choice
                label="Program"
                options={[
                  { value: OLLAMA, label: 'Ollama' },
                  { value: LM_STUDIO, label: 'LM Studio' },
                ]}
                value={tidy(draft.url)}
                onChange={(url) => edit({ url })}
              />
            </>
          )}
          {draft.kind === 'other' && (
            <p className="note">The app doesn’t know this service. Check that it neither stores nor trains on requests, because the match data license asks for that.</p>
          )}

          {(draft.kind === 'local' || draft.kind === 'other') && (
            <div className="field">
              <label htmlFor="ai-url">Address</label>
              <input id="ai-url" type="text" inputMode="url" autoComplete="off" spellCheck={false} value={draft.url} placeholder="https://…/v1" onChange={(e) => edit({ url: e.target.value })} />
            </div>
          )}
          {(draft.kind === 'openrouter' || draft.kind === 'other') && (
            <div className="field">
              <label htmlFor="ai-key">Key</label>
              <input id="ai-key" type="password" autoComplete="off" value={draft.key ?? ''} aria-describedby="ai-key-hint" onChange={(e) => edit({ key: e.target.value || null })} />
              <small id="ai-key-hint">{keyHint(ai, draft.kind, sameAddress)}</small>
            </div>
          )}
          {on && (
            <div className="field">
              <label htmlFor="ai-model">Model</label>
              <input id="ai-model" type="text" autoComplete="off" spellCheck={false} value={draft.model} onChange={(e) => edit({ model: e.target.value })} />
              {draft.kind === 'local' && <small>The name as the program shows it, for example qwen3:8b.</small>}
            </div>
          )}
          {draft.kind === 'openrouter' && <ModelPicker typed={draft.model} onPick={(model) => edit({ model })} />}
        </fieldset>

        {on && <p>The test sends made-up facts, never match data.</p>}
        <div className="actions">
          <button type="submit" className="go" aria-disabled={busy !== null}>
            {busy === 'saving' ? 'Saving…' : 'Save'}
          </button>
          {on && (
            <button type="button" className="go plain" aria-disabled={busy !== null} onClick={test}>
              {busy === 'testing' ? 'Testing…' : 'Test the connection'}
            </button>
          )}
          {ai.source === 'app' && ai.inEnv && (
            <button type="button" className="go plain" aria-disabled={busy !== null} onClick={() => store(dropSavedAi, 'The app uses .env again.')}>
              Use .env instead
            </button>
          )}
        </div>
        <p className="hint" role="status">
          {busy === 'testing' ? 'Waiting for the answer. A model on this computer can take a few minutes.' : said}
        </p>
        <div className="stack" role="status">
          {run && 'problem' in run && <p className="note">{run.problem}</p>}
          {run && 'test' in run && (
            <>
              <p>{summary(run.test)}</p>
              <AiText text={run.test.text} onWriteAgain={test} busy={busy !== null} />
            </>
          )}
        </div>
      </div>
    </form>
  );
}

function keyHint(ai: AiStatus, kind: AiKind, sameAddress: boolean): string {
  if (ai.hasKey && sameAddress) return `The key in use ${ai.keyEnd ? `ends in ${ai.keyEnd}` : 'is saved'}. Leave this empty to keep it.`;
  const start = kind === 'other' ? 'Leave this empty if the service needs none.' : 'It stays on this computer, outside the project folder.';
  return ai.hasKey && ai.source === 'app' ? `${start} Saving a new address removes the old key.` : start;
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
