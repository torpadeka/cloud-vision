import { useEffect, useRef } from 'react';
import type { EndReason, Match, Round } from '../data/types';
import { BUY, HOW } from '../data/words';
import type { Selection } from '../replay/selection';
import { Sign } from '../replay/Teams';
import { readList, toRound } from '../ui/route';
import './strip.css';

/** Our own signs on a 20 by 20 square, close to the ones players know. */
const ENDINGS: Record<EndReason, string> = {
  opponentEliminated: 'M10 4.5a5.5 5.5 0 1 0 0 11 5.5 5.5 0 1 0 0-11M3 3l14 14M17 3 3 17',
  bombExploded: 'M4.5 17.5 1 11l4.8 1.5L4 4.5l4.2 5.5L10 1l1.8 9L16 4.5l-1.8 8L19 11l-3.5 6.5z',
  bombDefused: 'M6 2.5C3.5 6 5.5 8.5 10 10.5l4.5 7M14 2.5c2.5 3.5.5 6-4 8l-4.5 7',
  timeExpired: 'M10 3a7 7 0 1 0 0 14 7 7 0 1 0 0-14M10 6.5V10l2.5 2',
};
/** The first round of the second half, and of overtime. */
export const NEW_HALF = [13, 25];

interface Props {
  match: Match;
  order: string[];
  /** The round in the replay. */
  open?: number;
  /** Stays with the coach from round to round. */
  selected?: Selection | null;
  /** The list the open round is from, see `readList`. Its other rounds stay in it. */
  from?: string;
  /** Show above each round how far ahead a team was after it. */
  lead?: boolean;
}

/** The score, and who won every round and how. Sides and round types are in each round's text. */
export function RoundStrip({ match, order, open, selected, from, lead }: Props) {
  const teams = [...match.teams].sort((a, b) => order.indexOf(a.id) - order.indexOf(b.id));
  const list = useRef<HTMLOListElement>(null);
  useEffect(() => {
    const show = () => {
      const box = list.current;
      const current = box?.querySelector('[aria-current]');
      if (!box || !current) return;
      // Only the strip scrolls, never the page.
      const [seen, at] = [box.getBoundingClientRect(), current.getBoundingClientRect()];
      if (at.left < seen.left) box.scrollLeft -= seen.left - at.left;
      else if (at.right > seen.right) box.scrollLeft += at.right - seen.right;
    };
    show();
    window.addEventListener('resize', show);
    return () => window.removeEventListener('resize', show);
  }, [open]);

  const listed = new Set(readList(from));
  const tell = (r: Round, score?: Score | false) => {
    const winner = teams.find((t) => t.id === r.winner)?.name ?? 'Nobody';
    const side = r.teams[r.winner]?.side;
    const bought = teams.flatMap((t) => {
      const team = r.teams[t.id];
      return team ? [` ${t.name}: ${BUY[team.buy]}.`] : [];
    });
    return `Round ${r.n}. ${winner} won${side ? ` on ${side}` : ''}: ${HOW[r.endReason].toLowerCase()}.${bought.join('')}${score ? ` ${score.join(':')} after it.` : ''}`;
  };

  const after = scores(match, teams.map((t) => t.id));
  const most = [0, 1].map((n) => Math.max(0, ...after.map((s) => s[n ? 1 : 0] - s[n ? 0 : 1]))) as [number, number];
  const levels = Math.max(1, most[0] + most[1]);

  return (
    <nav className={`strip${lead ? ' with-lead' : ''}`} aria-label="All rounds">
      <div className="rows">
        {lead && <small>How many rounds ahead</small>}
        {teams.map((t, n) => (
          <p key={t.id} className={n ? 'two' : 'one'}>
            <Sign shape={n ? 'two' : 'one'} />
            <span>{t.name}</span> <b>{t.score}</b>
          </p>
        ))}
      </div>
      <ol ref={list}>
        {match.rounds.map((r, i) => (
          <li key={r.id} className={NEW_HALF.includes(r.n) ? 'after-switch' : undefined}>
            <a href={toRound(match.id, r.n, { selected, list: listed.has(`${match.id}:${r.n}`) ? from : undefined })} aria-current={r.n === open ? 'true' : undefined} aria-label={tell(r, lead && after[i])} title={tell(r, lead && after[i])}>
              {lead && <Lead score={after[i] ?? [0, 0]} most={most} levels={levels} first={after.findIndex((s) => s[0] - s[1] === (after[i]?.[0] ?? 0) - (after[i]?.[1] ?? 0)) === i} />}
              {teams.map((t, n) => (
                <span key={t.id} className={n ? 'two' : 'one'}>
                  {r.winner === t.id ? <Ending how={r.endReason} /> : <i />}
                </span>
              ))}
              <span>{r.n}</span>
            </a>
          </li>
        ))}
      </ol>
    </nav>
  );
}

type Score = [one: number, two: number];

/** The score after every round. */
function scores(match: Match, [one, two]: string[]): Score[] {
  const now: Score = [0, 0];
  return match.rounds.map((r) => {
    if (r.winner === one) now[0] += 1;
    else if (r.winner === two) now[1] += 1;
    return [...now];
  });
}

/** A bar up for the first team and down for the second. The largest lead of each has its score. */
function Lead({ score, most, levels, first }: { score: Score; most: [number, number]; levels: number; first: boolean }) {
  const ahead = score[0] - score[1];
  const share = (rounds: number) => `${(rounds / levels) * 100}%`;
  const isMost = first && ahead !== 0 && (ahead === most[0] || -ahead === most[1]);
  return (
    <span className="lead">
      <span>
        <i style={{ top: share(most[0]) }} />
        {ahead !== 0 && <b className={ahead > 0 ? 'one' : 'two'} style={{ top: share(most[0] - Math.max(0, ahead)), height: share(Math.abs(ahead)) }} />}
        {isMost && <em className={ahead > 0 ? 'above' : 'below'}>{score.join(':')}</em>}
      </span>
    </span>
  );
}

const Ending = ({ how }: { how: EndReason }) => (
  <svg className={`ending ${how}`} width="20" height="20" viewBox="0 0 20 20" aria-hidden="true">
    <path d={ENDINGS[how]} />
  </svg>
);
