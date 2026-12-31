import type { Match, Round } from '../data/types';
import { agentName, BUY } from '../data/words';
import { useClock } from './clock';
import { itemName, weapon } from './gear';
import { ago, describe } from './say';
import { toggle } from './selection';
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

/** Who is who on the map, what they held, and the filter. Pointing at a name, or reaching it with the keyboard, shows the player there. */
export function Teams({ match, round, shown, teams, letters, onPoint }: Props) {
  const { selected, select } = useClock();
  const only = (kind: 'player' | 'team', id: string) => selected?.kind === kind && selected.id === id;
  return (
    <div className="teams">
      <button type="button" className="everyone" aria-pressed={!selected} onClick={() => select(null)}>
        Everyone
      </button>
      {teams.map((id, n) => {
        const shape = n ? 'two' : 'one';
        const name = match.teams.find((t) => t.id === id)?.name;
        const side = round.teams[id];
        const players = shown.players.filter((p) => p.player.team === id);
        return (
          <section key={id} aria-label={name} className={players.every((p) => p.hidden) ? 'out' : undefined}>
            <h2>
              <button type="button" aria-pressed={only('team', id)} onClick={() => select(toggle(selected, { kind: 'team', id }))}>
                <Sign shape={shape} />
                <span className="name">{name}</span> <small>{side?.side === 'attack' ? 'Attack' : 'Defense'}</small>
              </button>
            </h2>
            {side && (
              <p className="loadout">
                {BUY[side.buy]}. Loadout {side.loadout.toLocaleString('en-US')}
              </p>
            )}
            <ul>
              {players.map((p) => {
                const items = round.gear[p.player.id]?.items ?? [];
                const main = weapon(items);
                const held = items.length ? `Held ${items.map(itemName).join(', ')}` : undefined;
                const { title, state } = describe(p, match, round);
                const classes = [p.died !== null && 'dead', p.hidden && 'out'].filter(Boolean).join(' ');
                return (
                  <li key={p.player.id}>
                    <button
                      type="button"
                      aria-pressed={only('player', p.player.id)}
                      aria-label={[title, state, held].filter(Boolean).join('. ')}
                      title={held}
                      className={classes || undefined}
                      onClick={() => select(toggle(selected, { kind: 'player', id: p.player.id }))}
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
                      <span className="who-is">
                        <span className="name">{p.player.name}</span>
                        <span className="about">{p.faded && 'age' in p.where ? ago(p.where.age) : agentName(p.player.agent)}</span>
                      </span>
                      {main && <span className="weapon">{itemName(main)}</span>}
                    </button>
                  </li>
                );
              })}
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
