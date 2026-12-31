import { useEffect, useRef } from 'react';
import type { EndReason, Match, Round } from '../data/types';
import { BUY, HOW } from '../data/words';
import type { Selection } from '../replay/selection';
import { Sign } from '../replay/Teams';
import { toRound } from '../ui/route';
import './strip.css';

const LETTER = { pistol: 'P', gun: 'G', low: 'L' };
const ENDINGS: Record<EndReason, string> = {
  opponentEliminated: 'M4 4l8 8M12 4l-8 8',
  bombExploded: 'M8 1v4M8 11v4M1 8h4M11 8h4M3 3l2.5 2.5M13 3l-2.5 2.5M3 13l2.5-2.5M13 13l-2.5-2.5',
  bombDefused: 'M3 8.5l3.5 3.5L13 4.5',
  timeExpired: 'M14 8A6 6 0 1 1 2 8a6 6 0 1 1 12 0M8 4.5V8l2.5 1.5',
};
/** The first round of the second half, and of overtime. */
const NEW_HALF = [13, 25];

interface Props {
  match: Match;
  order: string[];
  /** The round in the replay. Without it, this is the page of the match, with team names and a key. */
  open?: number;
  /** Stays with the coach from round to round. */
  selected?: Selection | null;
}

/** Every round at a glance: what both teams bought, who won, how and on which side. */
export function RoundStrip({ match, order, open, selected }: Props) {
  const teams = [...match.teams].sort((a, b) => order.indexOf(a.id) - order.indexOf(b.id));
  const full = open === undefined;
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
    <div className="strip">
      <nav aria-label="All rounds">
        <div className="rows" aria-hidden="true">
          <span />
          {teams.map((t, n) => (
            <span key={t.id}>
              <Sign shape={n ? 'two' : 'one'} />
              {full && t.name}
            </span>
          ))}
          <span>Ended</span>
          <span>Won on</span>
        </div>
        <ol ref={list}>
          {match.rounds.map((r) => (
            <li key={r.id} className={NEW_HALF.includes(r.n) ? 'after-switch' : undefined}>
              <a href={toRound(match.id, r.n, { selected })} aria-current={r.n === open ? 'true' : undefined} aria-label={tell(r)} title={tell(r)}>
                <span>{r.n}</span>
                {teams.map((t, n) => {
                  const buy = r.teams[t.id]?.buy;
                  return (
                    <span key={t.id} className={`cell ${n ? 'two' : 'one'}${r.winner === t.id ? ' won' : ''}`}>
                      {buy && LETTER[buy]}
                    </span>
                  );
                })}
                <Ending how={r.endReason} />
                <span>{{ attack: 'Atk', defense: 'Def', none: '' }[r.teams[r.winner]?.side ?? 'none']}</span>
              </a>
            </li>
          ))}
        </ol>
      </nav>
      {full && (
        <p className="key">
          P pistol round, G gun round, L low buy. The filled letter shows who won.
          {Object.entries(HOW).map(([how, words]) => (
            <span key={how}>
              <Ending how={how as EndReason} />
              {words}
            </span>
          ))}
        </p>
      )}
    </div>
  );
}

const Ending = ({ how }: { how: EndReason }) => (
  <svg className="ending" width="16" height="16" viewBox="0 0 16 16" aria-hidden="true">
    <path d={ENDINGS[how]} />
  </svg>
);
