import { loadOperator } from '../data/load';
import type { Duel, Match, OperatorSide } from '../data/types';
import { toolName } from '../data/abilities';
import { count } from '../data/words';
import { itemName, weapon } from '../replay/gear';
import { timeOf } from '../replay/say';
import { Sign } from '../replay/Teams';
import { toRound } from '../ui/route';
import { fromPlace, nameOf, openRounds } from './names';
import { OperatorMap } from './OperatorMap';
import { useCounts } from './useCounts';
import './operator.css';

/** Who started rounds with an Operator, where they held, how their opening duels went, and what the others had. */
export function Operator({ match, mapFile, order }: { match: Match; mapFile: string; order: string[] }) {
  const operator = useCounts(match.id, loadOperator);
  if (operator === undefined) return null;
  return (
    <section>
      <h2>Operator</h2>
      {operator === null ? (
        <p className="hint">The Operator rounds of this match could not be loaded.</p>
      ) : (
        <>
          {order.map((team, n) => {
            const sides = operator.sides.filter((s) => s.team === team);
            const name = match.teams.find((t) => t.id === team)?.name;
            return (
              <div key={team} className="by-side">
                <h3>
                  <Sign shape={n ? 'two' : 'one'} />
                  {name}
                </h3>
                {sides.some((s) => s.holders.length) ? (
                  sides.map((s) => <Side key={s.side} match={match} side={s} />)
                ) : (
                  <p className="hint">{name} never started a round with an Operator.</p>
                )}
              </div>
            );
          })}
          <p className="hint">This counts who had an Operator when the barriers dropped. The opening duel is the first kill of a round.</p>
          <OperatorMap match={match} mapFile={mapFile} order={order} sides={operator.sides} hasPlaces={operator.hasPlaces} />
        </>
      )}
    </section>
  );
}

function Side({ match, side }: { match: Match; side: OperatorSide }) {
  const open = (player: string, rounds: number[]) => openRounds(match, player, rounds.map((n) => ({ n, t: 0 })));
  return (
    <div>
      <h4>{side.side === 'attack' ? 'On attack' : 'On defense'}</h4>
      {side.holders.length ? (
        <>
          <table>
            <thead>
              <tr>
                <th scope="col">Player</th>
                <th scope="col">Started with it</th>
                <th scope="col">Won</th>
              </tr>
            </thead>
            <tbody>
              {side.holders.map(({ player, rounds, won }) => (
                <tr key={player}>
                  <th scope="row">{nameOf(match, player)}</th>
                  <td>
                    <a href={open(player, rounds)}>
                      {rounds.length} of {count(side.rounds, 'round')}
                    </a>
                  </td>
                  <td>{won.length ? <a href={open(player, won)}>{won.length}</a> : 0}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <Duels match={match} title="Opening duels won" duels={side.won} who="killer" />
          <Duels match={match} title="Opening duels lost" duels={side.lost} who="victim" />
          <Buys match={match} side={side} />
        </>
      ) : (
        <p className="hint">Nobody started a round with one.</p>
      )}
    </div>
  );
}

/** `who` is the Operator player's part in these kills. */
function Duels({ match, title, duels, who }: { match: Match; title: string; duels: Duel[]; who: 'killer' | 'victim' }) {
  return (
    <div className="duels">
      {title}: {duels.length}
      {!!duels.length && (
        <ul>
          {duels.map((d) => {
            const round = match.rounds.find((r) => r.n === d.n);
            return (
              <li key={d.n}>
                <a href={toRound(match.id, d.n, { t: d.t, selected: { kind: 'player', id: d[who] } })}>
                  Round {d.n}
                  {round && `, ${timeOf(round, d.t)}`}
                </a>
                : {nameOf(match, d.killer)} killed {nameOf(match, d.victim)} {fromPlace(d.place)} with {d.with ? toolName(d.with) : 'something that is not recorded'}
              </li>
            );
          })}
        </ul>
      )}
    </div>
  );
}

function Buys({ match, side }: { match: Match; side: OperatorSide }) {
  const held = new Map<number, string[]>();
  for (const { player, rounds } of side.holders) for (const n of rounds) held.set(n, [...(held.get(n) ?? []), player]);
  return (
    <details>
      <summary>What the others had in {count(held.size, 'round')}</summary>
      <table className="buys">
        <thead>
          <tr>
            <th scope="col">Round</th>
            <th scope="col">Team loadout</th>
            <th scope="col">The others</th>
          </tr>
        </thead>
        <tbody>
          {[...held]
            .sort(([a], [b]) => a - b)
            .map(([n, holders]) => {
              const round = match.rounds.find((r) => r.n === n);
              if (!round) return null;
              const others = match.players.filter((p) => p.team === side.team && !holders.includes(p.id) && round.gear[p.id]);
              return (
                <tr key={n}>
                  <th scope="row">
                    <a href={toRound(match.id, n, { selected: { kind: 'team', id: side.team } })}>Round {n}</a>
                  </th>
                  <td>{round.teams[side.team]?.loadout.toLocaleString('en-US')}</td>
                  <td>
                    {others.map((p) => {
                      const items = round.gear[p.id]?.items ?? [];
                      const gun = weapon(items);
                      const armor = items.find((i) => i.endsWith('shield'));
                      return (
                        <div key={p.id}>
                          {p.name}: {gun ? itemName(gun) : 'no gun'}, {armor ? itemName(armor) : 'no armor'}
                        </div>
                      );
                    })}
                  </td>
                </tr>
              );
            })}
        </tbody>
      </table>
    </details>
  );
}
