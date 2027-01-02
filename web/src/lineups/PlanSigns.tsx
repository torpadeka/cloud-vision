import { abilityOf } from '../data/abilities';
import type { EarlySign, Lineups, RepeatedAbility, Side } from '../data/types';
import { count } from '../data/words';
import { EARLY, explain } from '../match/Plans';
import { HowBeaten } from '../tips/HowBeaten';
import { toRounds } from '../ui/route';
import { placeOf, whenOf } from './words';

interface Props {
  lineups: Lineups;
  /** The open game. */
  game: string;
  /** Other games than the usual ones are chosen. */
  ownChoice: boolean;
  side: Side;
  map: string;
  nameOf: (player: string) => string;
  /** Show a lineup on the map above. */
  onShow: (ability: RepeatedAbility, spot: number) => void;
}

/** What the team did in gun rounds of the chosen games, and which lineups often came with it. */
export function PlanSigns({ lineups, game, ownChoice, side, map, nameOf, onShow }: Props) {
  const { why, sites, groups } = lineups.plans;
  const group = groups.find((g) => g.side === side);
  const open = (ids: string[]) => toRounds(ids, EARLY, { kind: 'team', id: lineups.team });
  return (
    <section>
      <h2 id="plan-signs">Plans and their early signs</h2>
      {why && <p className="hint">{why}</p>}
      {!why && !group && <p className="hint">No gun rounds on {side} where all five players were seen.</p>}
      {group && (
        <>
          <div className="scroll">
            <table className="plan-signs" aria-labelledby="plan-signs">
              <thead>
                <tr>
                  <th scope="col">Plan</th>
                  <th scope="col">Gun rounds</th>
                  <th scope="col">Won</th>
                  <th scope="col">Early signs</th>
                </tr>
              </thead>
              <tbody>
                {group.plans.map((plan) => (
                  <tr key={plan.name}>
                    <th scope="row">
                      {plan.name}
                      <HowBeaten game={game} team={lineups.team} side={side} buy="gun" plan={plan.name} ownChoice={ownChoice} />
                    </th>
                    <td><a href={open(plan.rounds)}>{plan.rounds.length} of {group.rounds}</a></td>
                    <td>{plan.won.length ? <a href={open(plan.won)}>{plan.won.length}</a> : 0}</td>
                    <td>{plan.signs.length ? <ul>{plan.signs.map(row)}</ul> : <span className="hint">No early sign found</span>}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="hint">
            "10 of 13 times" means: they used this lineup in 13 gun rounds and played the plan in 10 of them. That says little if they play the plan in most rounds anyway, so compare it with the second column. A sign was true at least 4 times and in at least 60% of its rounds.
          </p>
          <p className="hint">{explain(map, sites, 'in these games')}</p>
        </>
      )}
    </section>
  );

  function row(sign: EarlySign) {
    const ability = lineups.abilities.find((a) => a.side === side && a.player === sign.player && a.agent === sign.agent && a.ability === sign.ability);
    const spot = ability?.spots[sign.spot - 1];
    if (!ability || !spot) return null;
    return (
      <li key={`${sign.player} ${sign.agent} ${sign.ability} ${sign.spot}`}>
        <button type="button" className="link" onClick={() => onShow(ability, sign.spot)}>{abilityOf(sign.ability).name} from {placeOf(spot)}</button> <span>{nameOf(sign.player)}</span>{' '}
        <a href={open(sign.followed)}>{sign.followed.length} of {count(sign.rounds.length, 'time')}</a>{' '}
        <small>
          Usually {whenOf(spot.t).replace(/^As/, 'as')}.
          {!!sign.late.length && ` In ${sign.late.length} of the ${sign.rounds.length} it came after 10 seconds, too late to be a warning.`}
        </small>
      </li>
    );
  }
}
