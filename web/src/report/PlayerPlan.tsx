import { useId, useState } from 'react';
import type { PlanLine } from '../data/types';
import { count, day, mapName } from '../data/words';
import type { Played } from '../lineups/asked';
import { TO_SETTINGS } from '../ui/route';
import { Message } from '../ui/parts';
import { type Note, useOurPlan } from './ourPlan';
import { Open } from './open';
import { PlanSheet, type SheetPart } from './PlanSheet';
import { type Ai, usePlayerPlan } from './usePlayerPlan';
import './playerPlan.css';

const NO_LINES = 'Nothing came up often enough for a line.';
const NOT_ACCEPTED = 'AI draft, not accepted by the coach yet';
const BY_AI = 'Includes text written by AI';

interface Props {
  team: string;
  name: string;
  map: string;
  mapFile: string;
  madeUp: boolean;
  chosen: Played[];
  /** IDs of the games that were read. */
  games: string[];
  canImport: boolean;
}

/** One page for the players. The lines are by code or an AI draft, and "Our plan" is the coach's own. */
export function PlayerPlan({ team, name, map, mapFile, madeUp, chosen, games, canImport }: Props) {
  const { file, ai, write, accept, drop, tryAgain } = usePlayerPlan(team, games, canImport);
  // Their attack is what we defend against.
  const ours = { attack: useOurPlan(team, mapFile, 'attack', canImport), defense: useOurPlan(team, mapFile, 'defense', canImport) };
  const [tooLong, setTooLong] = useState(false);
  const [copied, setCopied] = useState<{ text: string; ok: boolean }>();

  const plan = file.step === 'ready' ? file.plan : null;
  const title = `${plan?.name ?? name} on ${mapName(map)}`;
  const dates = chosen.filter(({ game }) => games.includes(game.id)).map(({ series }) => series.date).sort();
  const stands = `${count(games.length, 'game')}${dates.length ? `, played from ${day(dates[0]!)} to ${day(dates[dates.length - 1]!)}` : ''}`;
  const parts = ([['attack', 'When we defend'], ['defense', 'When we attack']] as const).map(([side, heading]) => {
    const part = ai.step === 'ready' ? ai.parts[side] : null;
    const note = ours[side].note;
    const lines = part?.draft?.lines ?? plan?.sides[side] ?? [];
    // Players get the plan without the labels on the screen.
    const mark = part?.draft && !part.draft.accepted ? NOT_ACCEPTED : lines.some((l) => l.model !== null) ? BY_AI : null;
    return { side, heading, part, lines, mark, our: 'text' in note ? note.text : '' };
  });
  const ready = !!plan && ai.step !== 'loading' && ours.attack.note.step !== 'loading' && ours.defense.note.step !== 'loading';

  const text = [
    [title, 'Player plan', ...(madeUp ? ['Made-up match'] : []), stands].join('\n'),
    ...parts.map(({ heading, lines, mark, our }) =>
      [heading, ...(mark ? [mark] : []), ...(lines.length ? lines.map((l) => `${l.label}: ${l.text}`) : [NO_LINES]), ...(our ? ['Our plan:', our] : [])].join('\n')),
  ].join('\n\n');
  const copy = () =>
    Promise.resolve()
      .then(() => navigator.clipboard.writeText(text))
      .then(() => setCopied({ text, ok: true }), () => setCopied({ text, ok: false }));

  return (
    <div className="player-plan">
      <h2>Player plan</h2>
      <p className="hint">One page for your players about what {plan?.name ?? name} did in these games.</p>
      <div className="actions plan-actions">
        <button type="button" className="go" disabled={!ready || tooLong} onClick={() => window.print()}>Print</button>
        <button type="button" className="go plain" disabled={!ready} onClick={() => void copy()}>Copy</button>
        <span role="status">{copied?.text === text && (copied.ok ? 'Copied' : "Not copied. The browser didn't allow it.")}</span>
      </div>
      {tooLong && <p className="note" role="status">This is too long for one page. Shorten your plan.</p>}
      <AiState ai={ai} tryAgain={tryAgain} />
      {file.step === 'loading' && <p role="status" className="hint">Reading the plan…</p>}
      {file.step === 'failed' && (
        <Message title="The player plan could not be opened" action={<button type="button" className="go" onClick={tryAgain}>Try again</button>}>Check that CloudVision is still running.</Message>
      )}
      {parts.map(({ side, heading, part, lines }) => (
        <section key={side} aria-labelledby={`plan-${side}`}>
          <h2 id={`plan-${side}`}>{heading}</h2>
          {part?.draft && (
            <div className="note">
              <b>{part.draft.accepted ? 'AI draft, accepted by the coach' : 'AI draft. Read it before the players do.'}</b>
              <div className="actions">
                {!part.draft.accepted && <Button busy={part.step !== 'idle' && part.step !== 'problem'} onClick={() => void accept(side, part.draft!)}>Accept</Button>}
                <Button busy={part.step !== 'idle' && part.step !== 'problem'} onClick={() => void drop(side, part.draft!)}>Use the app's lines</Button>
              </div>
            </div>
          )}
          {part?.step === 'problem' && <p className="note" role="status">{part.problem}</p>}
          {plan && (lines.length ? <Lines lines={lines} team={team} /> : <p className="hint">{NO_LINES}</p>)}
          {plan && ai.step === 'ready' && ai.on && part && (
            <div className="actions">
              <Button busy={part.step === 'writing' || part.step === 'choosing'} onClick={() => void write(side, part.draft)}>
                {part.step === 'writing' ? 'Writing…' : part.draft ? 'Write again' : 'Write with AI'}
              </Button>
            </div>
          )}
          <OurPlan {...ours[side]} canSave={canImport} />
        </section>
      ))}
      <PlanSheet title={title} stands={stands} madeUp={madeUp} ready={ready} onTooLong={setTooLong} parts={parts.map(({ heading, lines, mark, our }): SheetPart => ({ heading, lines, mark, our }))} empty={NO_LINES} />
    </div>
  );
}

const Button = ({ busy, onClick, children }: { busy: boolean; onClick: () => void; children: string }) => (
  <button type="button" className="go plain" aria-disabled={busy} onClick={busy ? undefined : onClick}>{children}</button>
);

/** What is said once about AI text, for both parts. */
function AiState({ ai, tryAgain }: { ai: Ai; tryAgain: () => void }) {
  if (ai.step === 'failed') {
    return <p className="note" role="status">The AI drafts could not be loaded, so these are the app's lines. <button type="button" className="link" onClick={tryAgain}>Try again</button></p>;
  }
  if (ai.step !== 'ready') return null;
  return (
    <>
      {ai.problem && <p className="note" role="status">{ai.problem}</p>}
      {!ai.on && <p className="hint plan-off">AI text is off. The plan is complete without it. <a href={TO_SETTINGS}>Open the settings</a></p>}
    </>
  );
}

function Lines({ lines, team }: { lines: PlanLine[]; team: string }) {
  return (
    <ul className="plain plan-lines">
      {lines.map((line, i) => {
        const watch = line.rounds.length === 1 ? 'Watch round' : `Watch ${count(line.rounds.length, 'round')}`;
        return (
          <li key={i}>
            <b>{line.label}</b>
            <div>{line.text}</div>
            <small>
              <Open ids={line.rounds} t={line.t} who={{ kind: 'team', id: team }} label={`${watch}: ${line.label}`}>{line.rounds.length ? watch : ''}</Open>
              {line.model !== null && <span>Written by AI ({line.model})</span>}
            </small>
          </li>
        );
      })}
    </ul>
  );
}

function OurPlan({ note, write, canSave }: { note: Note; write: (text: string) => void; canSave: boolean }) {
  const id = useId();
  const text = 'text' in note ? note.text : '';
  return (
    <div className="our-plan">
      <label htmlFor={id}>Our plan</label>
      <textarea id={id} rows={4} maxLength={1000} value={text} disabled={!('text' in note)} onChange={(e) => write(e.target.value)} />
      {!canSave && <p className="hint">This copy of the page can't save. Your text is gone when you close the page.</p>}
      {note.step === 'failed' && <p className="note">Your saved text could not be loaded, so the field is locked. Reload this page.</p>}
      <p role="status" className="hint">
        {note.step === 'loading' && 'Loading your text…'}
        {note.step === 'saving' && 'Saving…'}
        {note.step === 'saved' && 'Saved on this PC'}
        {note.step === 'unsaved' && <>Not saved. {note.problem} <button type="button" className="link" onClick={() => write(note.text)}>Try again</button></>}
      </p>
    </div>
  );
}
