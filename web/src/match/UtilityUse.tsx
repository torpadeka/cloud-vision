import { useState } from 'react';
import { abilityOf } from '../data/abilities';
import { loadUtility } from '../data/load';
import type { At, Match, UtilityRow } from '../data/types';
import { count } from '../data/words';
import { timeOf } from '../replay/say';
import { Sign } from '../replay/Teams';
import { toRound } from '../ui/route';
import { useCounts } from './useCounts';

/** More rows stay folded, because most utility is used from a spot only once or twice. */
const SHOWN = 5;
const SIDES = [
  { side: 'attack', title: 'On attack' },
  { side: 'defense', title: 'On defense' },
] as const;
const PART: Record<UtilityRow['part'], string> = {
  before: 'before the round',
  early: 'in the first 20 seconds',
  later: 'after 20 seconds',
  planted: 'after the plant',
};

/** Which utility each team relied on: who used it, from where and when. Every throw opens in the replay. */
export function UtilityUse({ match, order }: { match: Match; order: string[] }) {
  const utility = useCounts(match.id, loadUtility);
  if (utility === undefined) return null;
  return (
    <section>
      <h2>Most used utility</h2>
      {utility === null ? (
        <p className="hint">The utility of this match could not be loaded.</p>
      ) : (
        <>
          {order.map((team, n) => (
            <div key={team} className="by-side">
              <h3>
                <Sign shape={n ? 'two' : 'one'} />
                {match.teams.find((t) => t.id === team)?.name}
              </h3>
              {SIDES.map(({ side, title }) => (
                <div key={side}>
                  <h4>{title}</h4>
                  <Rows match={match} rows={utility.rows.filter((r) => r.team === team && r.side === side)} />
                </div>
              ))}
            </div>
          ))}
          <p className="hint">
            {utility.hasPlaces ? 'A place is where the player stood, not where the utility landed.' : 'Places have no names until the map is built.'} The rounds are counted out of all
            rounds the player was in on that side. "After 20 seconds" ends with the plant.
          </p>
          <Damage match={match} order={order} damage={utility.damage} />
        </>
      )}
    </section>
  );
}

function Rows({ match, rows }: { match: Match; rows: UtilityRow[] }) {
  const [all, setAll] = useState(false);
  if (!rows.length) return <p className="hint">No utility used.</p>;
  return (
    <>
      <table>
        <thead>
          <tr>
            <th scope="col">Utility</th>
            <th scope="col">Used in</th>
          </tr>
        </thead>
        <tbody>
          {(all ? rows : rows.slice(0, SHOWN)).map((row) => {
            const { name, type } = abilityOf(row.ability);
            return (
              <tr key={`${row.player} ${row.ability} ${row.place} ${row.part}`}>
                <th scope="row">
                  {name} {from(row.place)}, {PART[row.part]}
                  <small>
                    {nameOf(match, row.player)}
                    {type === 'flash' && '. Who was flashed is not recorded'}
                  </small>
                </th>
                <td>
                  <details className="throws">
                    <summary>
                      {row.rounds} of {count(row.of, 'round')}
                    </summary>
                    <Throws match={match} player={row.player} throws={row.throws} />
                  </details>
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
      {rows.length > SHOWN && (
        <button type="button" className="link more-rows" aria-expanded={all} onClick={() => setAll(!all)}>
          {all ? `Show only the first ${SHOWN}` : `Show all ${rows.length}`}
        </button>
      )}
    </>
  );
}

/** "from B Site", "near A" or that it is not known. */
const from = (place: string | null) => (place === null ? 'from an unknown place' : place.startsWith('near ') ? place : `from ${place}`);

const nameOf = (match: Match, id: string) => match.players.find((p) => p.id === id)?.name ?? 'Someone';

function Throws({ match, player, throws }: { match: Match; player: string; throws: (At & { text?: string })[] }) {
  return throws.map(({ n, t, text }, i) => {
    const round = match.rounds.find((r) => r.n === n);
    return (
      <a key={i} href={toRound(match.id, n, { t, selected: { kind: 'player', id: player } })}>
        Round {n}
        {text ? `: ${text}` : round && `, ${timeOf(round, t)}`}
      </a>
    );
  });
}

function Damage({ match, order, damage }: { match: Match; order: string[]; damage: { player: string; amount: number; hits: (At & { ability: string; amount: number })[] }[] }) {
  return (
    <>
      <table className="damage">
        <thead>
          <tr>
            <th scope="col">Player</th>
            <th scope="col">Utility damage</th>
          </tr>
        </thead>
        <tbody>
          {damage.map(({ player, amount, hits }) => (
            <tr key={player}>
              <th scope="row">
                <Sign shape={order.indexOf(match.players.find((p) => p.id === player)?.team ?? '') === 1 ? 'two' : 'one'} />
                {nameOf(match, player)}
              </th>
              <td>
                {hits.length ? (
                  <details className="throws">
                    <summary>
                      {amount} in {count(new Set(hits.map((h) => h.n)).size, 'round')}
                    </summary>
                    <Throws match={match} player={player} throws={hits.map((h) => ({ ...h, text: `${abilityOf(h.ability).name}, ${h.amount}` }))} />
                  </details>
                ) : (
                  0
                )}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="hint">This is damage to enemies by abilities. Weapons are not in here.</p>
    </>
  );
}
