import type { ReactNode } from 'react';
import type { Match, WinChances } from '../data/types';
import { count, mapName } from '../data/words';
import { timeOf } from '../replay/say';
import { Sign } from '../replay/Teams';
import { toRound } from '../ui/route';
import { useWinChances } from './useWinChances';

/** The step that explains the win chance. It is far from a coin flip, and still goes wrong often enough to see. */
const EXAMPLE = 70;

/** Which rounds to watch first. Each one opens at its moment. */
export function KeyRounds({ match, order, hasServer }: { match: Match; order: string[]; hasServer: boolean }) {
  // The app works out the made-up matches by itself, shortly after the first start.
  const soon = hasServer && match.madeUp;
  const chances = useWinChances(match.id, soon);
  if (chances === undefined) return null;
  return (
    <section>
      <h2>Rounds to watch</h2>
      {chances?.on ? <List match={match} order={order} chances={chances} /> : <p className="hint">{whyNot(match, chances, hasServer, soon)}</p>}
    </section>
  );
}

function whyNot(match: Match, chances: WinChances | null, hasServer: boolean, soon: boolean): ReactNode {
  if (chances) return `The win chance did not pass its test on ${mapName(match.map)}, so the app can't say which rounds swung the most.`;
  if (soon) return 'The app is still working them out. This takes a minute or two after the first start.';
  if (!hasServer) return 'They were not saved with this page.';
  return (
    <>
      Not worked out for this match yet. Run <code>uv run cloudvision win-chance</code> in the project folder, then reload this page.
    </>
  );
}

function List({ match, order, chances }: { match: Match; order: string[]; chances: WinChances }) {
  const example = chances.steps.find((step) => step.from === EXAMPLE);
  return (
    <>
      <ol className="key-rounds">
        {chances.keyRounds.map((key) => {
          const round = match.rounds.find((r) => r.n === key.n);
          if (!round) return null;
          return (
            <li key={key.n}>
              <a href={toRound(match.id, key.n, { t: key.t })}>
                <b>
                  <Sign shape={order.indexOf(key.team) === 1 ? 'two' : 'one'} />
                  Round {key.n}
                </b>
                <small>at {timeOf(round, key.t)}</small>
                <span>{key.text}</span>
              </a>
            </li>
          );
        })}
      </ol>
      <p className="hint">
        The three rounds with the biggest swing, and every round won from under 20%. The chance to win comes from {count(chances.learned, 'round')} of other matches. It knows who is alive, the spike, the time and what both teams bought.
        {example && ` When it gave attackers ${EXAMPLE} to ${EXAMPLE + 10}%, they won ${example.won.toLocaleString('en-US')} of ${count(example.moments, 'time')}.`}
      </p>
    </>
  );
}
