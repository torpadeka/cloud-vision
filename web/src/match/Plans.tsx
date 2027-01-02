import { loadPlans } from '../data/load';
import type { Match, PlanGroup } from '../data/types';
import { BUY, count } from '../data/words';
import { Sign } from '../replay/Teams';
import { HowBeaten } from '../tips/HowBeaten';
import { toLineups, toRound, toRounds } from '../ui/route';
import { useCounts } from './useCounts';

/** Plans are read from where everyone stands at this moment, so their rounds open there. */
export const EARLY = 10;
const SIDES = [
  { side: 'attack', title: 'On attack' },
  { side: 'defense', title: 'On defense' },
] as const;

/** Which plans each team used, by side and round type. It only says what they did, never what they will do. */
export function Plans({ match, order }: { match: Match; order: string[] }) {
  const plans = useCounts(match.id, loadPlans);
  if (plans === undefined) return null;
  return (
    <section>
      <h2>What each team kept doing</h2>
      {plans === null && <p className="hint">The plans of this match could not be loaded.</p>}
      {plans?.why && <p className="hint">{plans.why}</p>}
      {plans && !plans.why && (
        <>
          {order.map((team, n) => (
            <div key={team} className="by-side">
              <h3>
                <Sign shape={n ? 'two' : 'one'} />
                {match.teams.find((t) => t.id === team)?.name}
              </h3>
              {SIDES.map(({ side, title }) => {
                const groups = plans.groups.filter((g) => g.team === team && g.side === side);
                const others = groups.filter((g) => g.buy !== 'gun');
                return (
                  <div key={side}>
                    <h4>{title}</h4>
                    {groups.filter((g) => g.buy === 'gun').map((g) => <Group key={g.buy} group={g} match={match} />)}
                    {groups.length === others.length && <p className="hint">No gun rounds.</p>}
                    {!!others.length && (
                      <details>
                        <summary>{others.map((g) => count(g.rounds, ...KIND[g.buy])).join(' and ')}</summary>
                        {others.map((g) => <Group key={g.buy} group={g} match={match} />)}
                      </details>
                    )}
                  </div>
                );
              })}
            </div>
          ))}
          <p className="hint">{explain(match.map, plans.sites, 'in this match')}</p>
          <p className="hint"><a href={toLineups(match.id)}>Early signs of each plan</a> need several games of a team, so they are with its lineups.</p>
        </>
      )}
    </section>
  );
}

const KIND = { gun: ['gun round'], low: ['low buy'], pistol: ['pistol round'] } satisfies Record<PlanGroup['buy'], [string]>;

function Group({ group, match }: { group: PlanGroup; match: Match }) {
  const selected = { kind: 'team' as const, id: group.team };
  const open = (ids: string[]) => {
    const only = ids.length === 1 && match.rounds.find((r) => r.id === ids[0]);
    return only ? toRound(match.id, only.n, { t: EARLY, selected }) : toRounds(ids, EARLY, selected);
  };
  return (
    <table>
      <thead>
        <tr>
          <th scope="col">Plan</th>
          <th scope="col">{BUY[group.buy]}s</th>
          <th scope="col">Won</th>
        </tr>
      </thead>
      <tbody>
        {group.plans.map((p) => (
          <tr key={p.name}>
            <th scope="row">
              {p.name}
              <HowBeaten game={match.id} team={group.team} side={group.side} buy={group.buy} plan={p.name} />
            </th>
            <td>
              <a href={open(p.rounds)}>
                {p.rounds.length} of {count(group.rounds, 'round')}
              </a>
              {p.rounds.length < 3 && <small>only once or twice</small>}
            </td>
            <td>{p.won.length ? <a href={open(p.won)}>{p.won.length}</a> : 0}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

/** `where` says which games were counted. */
export function explain(map: string, sites: string[], where: string): string {
  const attack = `A plan is where the five players stood 10 seconds after the barriers dropped, and what they did ${where}, not what they will do. "Group up toward A" means 4 or 5 attackers in A, and "Lean A" means 3. "Spread out" is everything else.`;
  if (map === 'haven') return `${attack} "Balanced" is 2 defenders in A, 1 in B and 2 in C. "One floating" is 2 in A, 2 in C and 1 in mid or elsewhere. "Heavy A" is 3 in A and 2 in C, and "Heavy C" is the other way around. "Other shapes" is everything else.`;
  const [shape, first, rest] = sites.length === 3 ? ['2-1-2', '2 defenders', '1 closest to B and 2 closest to C'] : ['3-2', '3 defenders', '2 closest to B'];
  return `${attack} "${shape}" means ${first} closest to A on foot, ${rest}. "Between" means about as close to two sites.`;
}
