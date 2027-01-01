import { type KeyboardEvent, type MouseEvent, useEffect, useRef, useState } from 'react';
import { createPortal } from 'react-dom';
import { loadBeaten, writeTip } from '../data/load';
import type { Beaten, BeatenFact, Buy, CounterBrief, PlanTip, Side } from '../data/types';
import { agentName, count, day } from '../data/words';
import { EARLY } from '../match/Plans';
import { useCounts } from '../match/useCounts';
import { toRound, toRounds, writeList } from '../ui/route';
import './beaten.css';

interface Asked {
  /** The open match. */
  game: string;
  team: string;
  side: Side;
  buy: Buy;
  plan: string;
  /** The page around it counts other games than the usual ones. */
  ownChoice?: boolean;
  /** No match is open on the page around it, and `game` is the team's latest one. */
  latest?: boolean;
}

/** A button for one plan, and the panel with the rounds in which it was beaten. */
export function HowBeaten({ onOpen, ...asked }: Asked & { onOpen?: () => void }) {
  const [open, setOpen] = useState(false);
  return (
    <>
      <button
        type="button" className="link how-beaten" aria-label={`How was this beaten? ${asked.plan}`} aria-haspopup="dialog"
        onClick={() => {
          onOpen?.();
          setOpen(true);
        }}
      >
        How was this beaten?
      </button>
      {open && createPortal(<Panel {...asked} onClose={() => setOpen(false)} />, document.body)}
    </>
  );
}

function Panel({ onClose, ...asked }: Asked & { onClose: () => void }) {
  const box = useRef<HTMLDialogElement>(null);
  const found = useCounts(asked.game, loadBeaten);
  // The browser keeps the keyboard inside, closes it with Escape, and goes back to the button afterwards.
  useEffect(() => box.current?.showModal(), []);
  const tip = found?.tips.find((t) => t.team === asked.team && t.side === asked.side && t.buy === asked.buy && t.plan === asked.plan);
  return (
    <dialog
      ref={box} className="beaten" aria-labelledby="beaten-title" onClose={onClose}
      // The replay behind it listens to the same keys.
      onKeyDown={(e: KeyboardEvent) => e.stopPropagation()}
      onClick={(e: MouseEvent) => {
        // The dialog itself is only hit beside its content. A link leads away from it.
        if (e.target === box.current || (e.target instanceof Element && e.target.closest('a'))) box.current?.close();
      }}
    >
      <div>
        <header>
          <h2 id="beaten-title">How "{asked.plan}" was beaten</h2>
          <button type="button" onClick={() => box.current?.close()}>Close</button>
        </header>
        {found === undefined && <p role="status">Looking through the rounds. The first time on a map this can take a few seconds.</p>}
        {found === null && <p role="status">The rounds could not be loaded. Check that CloudVision is still running.</p>}
        {found && <Found found={found} tip={tip} asked={asked} />}
      </div>
    </dialog>
  );
}

function Found({ found, tip, asked }: { found: Beaten; tip: PlanTip | undefined; asked: Asked }) {
  if (found.why) return <p>{found.why}</p>;
  if (!tip) return <p>The team didn't use this plan in {asked.latest ? 'its latest games' : 'this match or its five latest other games'} on this map.</p>;
  return (
    <>
      <Own tip={tip} asked={asked} />
      {tip.source ? <Facts tip={tip} game={asked.game} /> : (
        <section>
          <h3>No clear answer</h3>
          <p>{tooFew(tip)}</p>
        </section>
      )}
      {!!tip.rules.length && (
        <section>
          <h3>Over all teams</h3>
          {tip.rules.map((rule) => <p key={rule}>{rule}</p>)}
          <p className="hint">This held up in older and in newer matches. It is an average and no promise.</p>
        </section>
      )}
      {!!tip.watch.length && (
        <section>
          <h3>{tip.source ? 'Rounds to watch' : 'All rounds that were found'}</h3>
          <ul className="beaten-rounds">
            {tip.watch.map(({ round, date, teams }) => (
              <li key={round}>
                <a href={toRoundAt(round, tip.watch.map((w) => w.round))}>Round {split(round).n}</a>{' '}
                <span>on {day(date)}, {teams.map((t) => t.name).join(' against ')}</span>
                {teams.map((t) => <small key={t.id}>{t.name}: {t.agents.map(agentName).join(', ')}</small>)}
              </li>
            ))}
          </ul>
        </section>
      )}
      {!tip.brief && <PracticeNote />}
      <p className="hint">
        "Near A" is the part of the map that belongs to A, and where a player stood, not where anything landed. A difference between the two counts is often chance, so it is no reason why a round was won.
        {MIXED.has(tip.plan) && ` "${tip.plan}" is a mix of different setups, so the rounds tell more than the counts.`}
      </p>
      {tip.noRule && <p className="hint">{tip.noRule}</p>}
    </>
  );
}

/** This team and the others are never added up, so 5 and 5 are still too few. */
function tooFew({ here, elsewhere, beaten }: PlanTip): string {
  const own = here.length + elsewhere.length;
  const found = beaten ? `${count(beaten, 'beaten round')} could be found: ${own} of this team and ${beaten - own} of other teams.` : 'No beaten round could be found, also not among other teams.';
  return `${found} A count needs at least 6 from 2 games, all of this team or all of other teams.`;
}

/** What is left over after the plans with a meaning of their own. */
const MIXED = new Set(['Spread out', 'Other shapes']);
const KIND: Record<Buy, string> = { gun: 'gun rounds', low: 'low buys', pistol: 'pistol rounds' };

/** The team's own rounds always come first, also if they are too few to count. */
function Own({ tip, asked }: { tip: PlanTip; asked: Asked }) {
  const match = asked.latest ? 'the latest game' : 'this match';
  return (
    <section>
      <p className="hint">
        On {tip.side}, {KIND[tip.buy]} only. This counts {asked.latest ? 'their latest games on this map, six at most' : 'the open match and the five latest others on this map'}{asked.ownChoice && ', not the games chosen on this page'}.
        {!!tip.missing && ` ${count(tip.missing, 'game')} of this team ${tip.missing === 1 ? 'is' : 'are'} not imported yet and not counted. Opening its lineups imports them.`}
      </p>
      <p>
        {tip.here.length ? (
          <>
            Beaten in {match}:{' '}
            {tip.here.map((id, i) => (
              <span key={id}>{!!i && ', '}<a href={toRoundAt(id, tip.here)}>Round {split(id).n}</a></span>
            ))}
            .
          </>
        ) : `Not beaten in ${match}.`}{' '}
        {!!tip.elsewhere.length && <><a href={toRounds(tip.elsewhere, EARLY)}>{count(tip.elsewhere.length, 'more round')}</a> in their other games.</>}
      </p>
    </section>
  );
}

function PracticeNote() {
  return <p className="beaten-note">Ideas to test in practice, not proven counters.</p>;
}

function ShortTip({ game, initial }: { game: string; initial: CounterBrief }) {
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
          {brief.lines[i - 1]?.kind !== kind && <h3>{kind}</h3>}
          <p>{text}</p>
          <small>
            {rounds.map((id, index) => {
              const { game: match, n } = split(id);
              return (
                <span key={id}>
                  {index > 0 && ' · '}
                  <a href={toRoundAt(id, rounds)}>Round {n} ({match})</a>
                </span>
              );
            })}
            {model && ` · Written by AI (${model})`}
          </small>
        </div>
      ))}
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

function Facts({ tip, game }: { tip: PlanTip; game: string }) {
  const they = tip.side === 'attack' ? 'defenders' : 'attackers';
  const from = `${count(tip.beaten, 'round')} in ${count(tip.games, 'game')}`;
  return (
    <>
      <p>
        {tip.source === 'team' ? `The counts are from ${from.replace(/games?$/, 'of their games')}.` : `This team has too few beaten rounds, so the counts are from other teams with the same plan on this map: ${from}.`}
      </p>
      {tip.brief && <ShortTip key={tip.brief.key} game={game} initial={tip.brief} />}
      <Counts title={`What the ${they} did`} facts={tip.did} tip={tip} />
      <Counts title="How it ended" facts={tip.ended} tip={tip} />
    </>
  );
}

function Counts({ title, facts, tip }: { title: string; facts: BeatenFact[]; tip: PlanTip }) {
  return (
    <section>
      <table>
        <thead>
          <tr>
            <th scope="col"><h3>{title}</h3></th>
            <th scope="col">When beaten</th>
            <th scope="col">When it worked</th>
          </tr>
        </thead>
        <tbody>
          {facts.map((fact) => (
            <tr key={fact.id}>
              <th scope="row">{fact.text}</th>
              <td>{fact.rounds.length ? <a href={toRounds(fact.rounds, EARLY)}>{fact.beaten} of {tip.beaten}</a> : `${fact.beaten} of ${tip.beaten}`}</td>
              <td>
                {tip.worked ? `${fact.worked} of ${tip.worked}` : 'It never worked'}
                {fact.same && <small>just as common when it worked</small>}
              </td>
            </tr>
          ))}
          {!facts.length && <tr><td colSpan={3}>Nothing that was recorded.</td></tr>}
        </tbody>
      </table>
    </section>
  );
}

const split = (id: string) => {
  const at = id.lastIndexOf(':');
  return { game: id.slice(0, at), n: Number(id.slice(at + 1)) };
};
/** At the moment the plan is read. The next round is then the next one of this list. */
function toRoundAt(id: string, list: string[]): string {
  const { game, n } = split(id);
  return toRound(game, n, { t: EARLY, list: list.length > 1 ? writeList(list) : undefined });
}
