import { useEffect, useRef } from 'react';
import type { EndReason, Match, Round } from '../data/types';
import { BUY, HOW } from '../data/words';
import { readList } from '../replay/roundList';
import type { Selection } from '../replay/selection';
import { Sign } from '../replay/Teams';
import { toRound } from '../ui/route';
import './strip.css';

/** Our own signs on a 20 by 20 square, close to the ones players know. */
const ENDINGS: Record<EndReason, string> = {
  opponentEliminated: 'M10 4.5a5.5 5.5 0 1 0 0 11 5.5 5.5 0 1 0 0-11M3 3l14 14M17 3 3 17',
  bombExploded: 'M4.5 17.5 1 11l4.8 1.5L4 4.5l4.2 5.5L10 1l1.8 9L16 4.5l-1.8 8L19 11l-3.5 6.5z',
  bombDefused: 'M6 2.5C3.5 6 5.5 8.5 10 10.5l4.5 7M14 2.5c2.5 3.5.5 6-4 8l-4.5 7',
  timeExpired: 'M10 3a7 7 0 1 0 0 14 7 7 0 1 0 0-14M10 6.5V10l2.5 2',
};
/** The first round of the second half, and of overtime. */
const NEW_HALF = [13, 25];

interface Props {
  match: Match;
  order: string[];
  /** The round in the replay. */
  open?: number;
  /** Stays with the coach from round to round. */
  selected?: Selection | null;
  /** The list the open round is from. Its other rounds stay in it. */
  list?: string | null;
}

/** The score, and who won every round and how. Sides and round types are in each round's text. */
export function RoundStrip({ match, order, open, selected, list: from }: Props) {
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

  const listed = new Set(from ? readList(from) : []);
  const tell = (r: Round) => {
    const winner = teams.find((t) => t.id === r.winner)?.name ?? 'Nobody';
    const side = r.teams[r.winner]?.side;
    const bought = teams.flatMap((t) => {
      const team = r.teams[t.id];
      return team ? [` ${t.name}: ${BUY[team.buy]}.`] : [];
    });
    return `Round ${r.n}. ${winner} won${side ? ` on ${side}` : ''}: ${HOW[r.endReason].toLowerCase()}.${bought.join('')}`;
  };

  return (
    <nav className="strip" aria-label="All rounds">
      <div className="rows">
        {teams.map((t, n) => (
          <p key={t.id} className={n ? 'two' : 'one'}>
            <Sign shape={n ? 'two' : 'one'} />
            <span>{t.name}</span> <b>{t.score}</b>
          </p>
        ))}
      </div>
      <ol ref={list}>
        {match.rounds.map((r) => (
          <li key={r.id} className={NEW_HALF.includes(r.n) ? 'after-switch' : undefined}>
            <a href={toRound(match.id, r.n, { selected, list: listed.has(r.id) ? from : null })} aria-current={r.n === open ? 'true' : undefined} aria-label={tell(r)} title={tell(r)}>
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

const Ending = ({ how }: { how: EndReason }) => (
  <svg className={`ending ${how}`} width="20" height="20" viewBox="0 0 20 20" aria-hidden="true">
    <path d={ENDINGS[how]} />
  </svg>
);
