import type { Match } from '../data/types';
import { BUY, clock, HOW } from '../data/words';
import { Sign } from '../replay/Teams';
import { toRound } from '../ui/route';

/** Every round with its winner, how it ended and what both teams bought. */
export function RoundTable({ match, order }: { match: Match; order: string[] }) {
  const teams = [...match.teams].sort((a, b) => order.indexOf(a.id) - order.indexOf(b.id));
  return (
    <div className="scroll">
      <table className="round-table">
        <thead>
          <tr>
            <th scope="col">Round</th>
            <th scope="col">Won by</th>
            <th scope="col">How</th>
            <th scope="col">Attackers</th>
            {teams.map((t) => (
              <th scope="col" key={t.id}>
                {t.name}
              </th>
            ))}
            <th scope="col">Spike planted</th>
            <th scope="col">Decided at</th>
          </tr>
        </thead>
        <tbody>
          {match.rounds.map((r) => (
            <tr key={r.id} className={r.n === 13 ? 'new-half' : undefined}>
              <th scope="row">
                <a href={toRound(match.id, r.n)} title={`Watch round ${r.n}`}>
                  {r.n}
                </a>
              </th>
              <td className="winner">
                <Sign shape={r.winner === teams[0]?.id ? 'one' : 'two'} />
                {teams.find((t) => t.id === r.winner)?.name}
              </td>
              <td>{HOW[r.endReason]}</td>
              <td>{teams.find((t) => r.teams[t.id]?.side === 'attack')?.name}</td>
              {teams.map((t) => {
                const side = r.teams[t.id];
                return (
                  <td key={t.id}>
                    {side && BUY[side.buy]}
                    {side && <small>{side.loadout.toLocaleString('en-US')}, {side.money.toLocaleString('en-US')} left</small>}
                  </td>
                );
              })}
              <td>{r.plant ? clock(r.plant.t) : ''}</td>
              <td>{clock(r.decided)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
