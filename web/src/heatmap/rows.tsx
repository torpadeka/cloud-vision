import type { ReactNode } from 'react';
import { abilityOf } from '../data/abilities';
import type { Match, Player } from '../data/types';
import { timeOf } from '../replay/say';
import { letters } from '../replay/letters';
import { Dot } from '../replay/Stage';
import { toCast, toRound } from '../ui/route';
import type { Throw } from './throws';

export const shapeOf = (order: string[], team: string) => (order.indexOf(team) === 1 ? 'two' : 'one');

/** A player's team mark with their letter, like in the replay. */
export function marksOf(match: Match, order: string[]) {
  const found = letters(match.players);
  return ({ id, team }: Pick<Player, 'id' | 'team'>) => (
    <svg className="marks" width="22" height="22" viewBox="-11 -11 22 22" aria-hidden="true">
      <g className={`mark ${shapeOf(order, team)}`}>
        <Dot team={shapeOf(order, team)} letter={found[id] ?? '?'} />
      </g>
    </svg>
  );
}

export const watchOf = (match: Match, { round, cast }: Throw) => toRound(match.id, round.n, { t: cast.t, selected: { kind: 'player', id: cast.player } });

/** What a link to one throw is called, such as "Round 2, Shock Bolt, kindle, 1:22". */
export const nameOfThrow = (match: Match, { round, cast }: Throw) =>
  [`Round ${round.n}`, abilityOf(cast.ability).name, match.players.find((p) => p.id === cast.player)?.name ?? 'Someone', timeOf(round, cast.t)].join(', ');

/** One throw in a list. The row opens it in the replay, and "3D" opens it in 3D beside the replay. */
export function ThrowRow({ match, one, children }: { match: Match; one: Throw; children: ReactNode }) {
  const name = nameOfThrow(match, one);
  return (
    <li className="throw-row">
      <a href={watchOf(match, one)} aria-label={name}>
        <b>{one.round.n}</b>
        {children}
      </a>
      <a className="in-3d" href={toCast(match.id, one.round.n, one.cast, { kind: 'player', id: one.cast.player })} aria-label={`3D, ${name}`}>
        3D
      </a>
    </li>
  );
}

export const NoFlashed = () => <p className="hint">The data does not record who was flashed.</p>;
