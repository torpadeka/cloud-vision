import type { Playbook, Side } from '../data/types';
import { count } from '../data/words';
import { ON, Open } from './open';

/** Where the spike was planted in the rounds they lost. */
export function Lost({ playbook, side }: { playbook: Playbook; side: Side }) {
  const { lost, rounds, won } = playbook.sides[side];
  const team = { kind: 'team' as const, id: playbook.team };
  const planted = side === 'attack' ? 'Planted' : 'The attackers planted';
  const nameOf = (plant: string) => (plant === 'none' ? 'No plant' : plant === 'unknown' ? 'Planted, site not recorded' : `${planted} on ${plant}`);
  const all = { rounds: lost.flatMap((row) => row.rounds), bothFull: lost.flatMap((row) => row.bothFull) };
  // In the order they were played, like every other list of rounds.
  const inOrder = (ids: string[]) => rounds.filter((id) => ids.includes(id));
  return (
    <section>
      <h2 id="report-lost">Lost rounds {ON[side]}</h2>
      {won.length === rounds.length ? <p className="hint">They lost none.</p> : (
        <>
          <div className="scroll">
            <table aria-labelledby="report-lost">
              <thead><tr><th scope="col">Spike</th><th scope="col">Lost</th><th scope="col">Both teams full buy</th><th scope="col">All rounds like this</th></tr></thead>
              <tbody>
                {lost.map((row) => (
                  <tr key={row.plant}>
                    <th scope="row">{nameOf(row.plant)}</th>
                    <td><Open ids={row.rounds} who={team}>{count(row.rounds.length, 'round')}</Open></td>
                    <td>{row.rounds.length ? <Open ids={row.bothFull} who={team}>{row.bothFull.length} of {row.rounds.length}</Open> : <span className="hint">None to count</span>}</td>
                    <td><Open ids={row.all} who={team}>{row.all.length}</Open></td>
                  </tr>
                ))}
                <tr>
                  <th scope="row">All</th>
                  <td><Open ids={inOrder(all.rounds)} who={team}>{count(all.rounds.length, 'round')}</Open></td>
                  <td><Open ids={inOrder(all.bothFull)} who={team}>{all.bothFull.length} of {all.rounds.length}</Open></td>
                  <td><Open ids={rounds} who={team}>{rounds.length}</Open></td>
                </tr>
              </tbody>
            </table>
          </div>
          <p className="hint scout-more">Full buy means a team had weapons, armor and abilities worth 20,000 or more.</p>
        </>
      )}
    </section>
  );
}
