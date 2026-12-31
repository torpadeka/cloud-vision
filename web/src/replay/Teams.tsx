import type { Match, Round } from '../data/types';
import { agentName } from '../data/words';
import { useClock } from './clock';
import { ago, describe } from './say';
import { Dot } from './Stage';
import type { Shown } from './state';

interface Props {
  match: Match;
  round: Round;
  shown: Shown;
  teams: string[];
  letters: Record<string, string>;
  onPoint: (player: string | null) => void;
}

/** Who is who on the map. Pointing at a name, or reaching it with the keyboard, shows the player there. */
export function Teams({ match, round, shown, teams, letters, onPoint }: Props) {
  const { selected, select } = useClock();
  return (
    <div className="teams">
      {teams.map((id, n) => {
        const shape = n ? 'two' : 'one';
        return (
          <section key={id} aria-label={match.teams.find((t) => t.id === id)?.name}>
            <h2>
              <Sign shape={shape} />
              {match.teams.find((t) => t.id === id)?.name}
              <small>{round.teams[id]?.side === 'attack' ? 'Attack' : 'Defense'}</small>
            </h2>
            <ul>
              {shown.players.filter((p) => p.player.team === id).map((p) => (
                <li key={p.player.id}>
                  <button
                    type="button"
                    aria-pressed={selected === p.player.id}
                    aria-label={`${describe(p, match, round).title}. ${describe(p, match, round).state}`}
                    className={p.died !== null ? 'dead' : undefined}
                    onClick={() => select(selected === p.player.id ? null : p.player.id)}
                    onPointerEnter={() => onPoint(p.player.id)}
                    onPointerLeave={() => onPoint(null)}
                    onFocus={() => onPoint(p.player.id)}
                    onBlur={() => onPoint(null)}
                  >
                    <svg className="marks" width="24" height="24" viewBox="-12 -12 24 24" aria-hidden="true">
                      <g className={`mark ${shape}`}>
                        <Dot team={shape} letter={letters[p.player.id] ?? ''} />
                      </g>
                    </svg>
                    <span className="name">{p.player.name}</span>
                    <span className="about">{p.faded && 'age' in p.where ? ago(p.where.age) : agentName(p.player.agent)}</span>
                  </button>
                </li>
              ))}
            </ul>
          </section>
        );
      })}
    </div>
  );
}

export function Sign({ shape }: { shape: 'one' | 'two' }) {
  return (
    <svg className={`sign ${shape}`} width="13" height="13" viewBox="0 0 13 13" aria-hidden="true">
      {shape === 'one' ? <circle cx="6.5" cy="6.5" r="6" /> : <rect x=".5" y=".5" width="12" height="12" rx="2.5" />}
    </svg>
  );
}
