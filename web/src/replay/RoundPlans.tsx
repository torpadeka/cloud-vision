import { useState } from 'react';
import { loadPlans } from '../data/load';
import type { Match, Round } from '../data/types';
import { useCounts } from '../match/useCounts';
import { SimilarRounds } from '../similar/SimilarRounds';
import { HowBeaten } from '../tips/HowBeaten';
import { useClock } from './clock';
import { Sign } from './Teams';

/** On a low screen it starts folded, so that all ten players stay in view. Narrow screens scroll, so there is room. */
const hasRoom = () => window.innerHeight >= 850 || window.innerWidth <= 800;

/** What both teams did 10 seconds into this round. A map without plans still offers similar rounds for gun rounds. */
export function RoundPlans({ match, round, teams }: { match: Match; round: Round; teams: string[] }) {
  const plans = useCounts(match.id, loadPlans);
  const [open, setOpen] = useState(hasRoom);
  if (plans === undefined) return null;
  const rows = teams.flatMap((team, n) => {
    const group = plans?.groups.find((g) => g.team === team && g.plans.some((p) => p.rounds.includes(round.id)));
    const plan = group?.plans.find((p) => p.rounds.includes(round.id));
    const gun = round.teams[team]?.buy === 'gun';
    return plan || gun ? [{ team, n, gun, known: group && plan && { group, plan: plan.name } }] : [];
  });
  if (!rows.length) return null;
  return (
    <details className="round-plans" open={open} onToggle={(e) => setOpen(e.currentTarget.open)}>
      <summary>{rows.some((row) => row.known) ? 'Plans at 10 seconds' : 'At 10 seconds'}</summary>
      {rows.map(({ team, n, gun, known }) => (
        <p key={team}>
          <Sign shape={n ? 'two' : 'one'} /> <span>{known ? known.plan : 'No plan known'}</span>
          {known && <HowBeaten game={match.id} team={team} side={known.group.side} buy={known.group.buy} plan={known.plan} onOpen={useClock.getState().pause} />}
          {gun && <SimilarRounds asked={{ of: 'round', match: match.id, round: round.id, team, name: match.teams.find((t) => t.id === team)?.name ?? team }} onOpen={useClock.getState().pause} />}
        </p>
      ))}
    </details>
  );
}
