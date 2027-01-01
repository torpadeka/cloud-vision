import { useState } from 'react';
import { loadPlans } from '../data/load';
import type { Match, Round } from '../data/types';
import { useCounts } from '../match/useCounts';
import { HowBeaten } from '../tips/HowBeaten';
import { useClock } from './clock';
import { Sign } from './Teams';

/** On a low screen it starts folded, so that all ten players stay in view. Narrow screens scroll, so there is room. */
const hasRoom = () => window.innerHeight >= 810 || window.innerWidth <= 800;

/** What both teams did 10 seconds into this round. Not there on a map without plans, where the page of the match says why. */
export function RoundPlans({ match, round, teams }: { match: Match; round: Round; teams: string[] }) {
  const plans = useCounts(match.id, loadPlans);
  const [open, setOpen] = useState(hasRoom);
  const found = teams.flatMap((team, n) => {
    const group = plans?.groups.find((g) => g.team === team && g.plans.some((p) => p.rounds.includes(round.id)));
    const plan = group?.plans.find((p) => p.rounds.includes(round.id));
    return group && plan ? [{ team, n, group, plan: plan.name }] : [];
  });
  if (!found.length) return null;
  return (
    <details className="round-plans" open={open} onToggle={(e) => setOpen(e.currentTarget.open)}>
      <summary>Plans at 10 seconds</summary>
      {found.map(({ team, n, group, plan }) => (
        <p key={team}>
          <Sign shape={n ? 'two' : 'one'} /> <span>{plan}</span>
          <HowBeaten game={match.id} team={team} side={group.side} buy={group.buy} plan={plan} onOpen={useClock.getState().pause} />
        </p>
      ))}
    </details>
  );
}
