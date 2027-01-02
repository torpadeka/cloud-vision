import { useMemo } from 'react';
import { abilityOf } from '../data/abilities';
import type { Landings, Match, Round } from '../data/types';
import { countdown } from '../data/words';
import { Badge, type Icons } from './AbilityIcon';
import { CastShape } from './CastMark';
import { useClock } from './clock';
import { eventsOf, type RoundEvent, tellEvent } from './events';
import type { Site } from './moments';
import { timeOf } from './say';
import type { Selection } from './selection';
import { timerAt } from './state';

interface Props {
  match: Match;
  round: Round;
  time: number;
  teams: string[];
  sites: Site[];
  icons: Icons;
  landings: Landings | null | undefined;
  selected: Selection | null;
}

/** Everything that happened in the round, in order. A click goes to its exact moment. */
export function EventList({ match, round, time, teams, sites, icons, landings, selected }: Props) {
  const { event: chosen, show } = useClock();
  const events = useMemo(() => eventsOf(round, match, selected), [round, match, selected]);
  const now = events.find((e) => e.id === chosen && e.t === time) ?? events.findLast((e) => e.t <= time);
  return (
    <ol className="events" aria-label="Events">
      {events.map((e) => {
        const { text, more } = tellEvent(e, match, round, sites, landings);
        const { phase, seconds } = timerAt(round, e.t);
        return (
          <li key={e.id}>
            <button type="button" aria-current={e === now || undefined} aria-label={`${timeOf(round, e.t)}, ${text}${more && `: ${more}`}`} onClick={() => show(e.t, e.id)}>
              <time>{phase === 'before' ? `-${countdown(seconds)}` : countdown(seconds)}</time>
              <Glyph event={e} icons={icons} team={(id) => (match.players.find((p) => p.id === id)?.team === teams[0] ? 'one' : 'two')} />
              <span>
                <b>{text}</b>
                {more && <small>{more}</small>}
              </span>
            </button>
          </li>
        );
      })}
    </ol>
  );
}

/** The same signs as on the map and on the bar. */
function Glyph({ event, icons, team }: { event: RoundEvent; icons: Icons; team: (player: string) => 'one' | 'two' }) {
  if (event.kind === 'cast') {
    const shape = team(event.cast.player);
    const { ability } = event.cast;
    if (ability && icons.has(ability))
      return (
        <svg className="glyph" viewBox="-11.5 -11.5 23 23" aria-hidden="true">
          <Badge ability={ability} team={shape} />
        </svg>
      );
    return (
      <svg className={`glyph cast ${shape}`} viewBox="-21 -21 42 42" aria-hidden="true">
        <CastShape type={abilityOf(event.cast.ability).type} team={shape} />
      </svg>
    );
  }
  const { moment } = event;
  const color = moment.kind === 'kill' ? team(moment.kill.victim) : moment.kind === 'revive' ? team(moment.player) : '';
  return (
    <svg className={`glyph ${moment.kind} ${color}`} viewBox="-10 -10 20 20" aria-hidden="true">
      {moment.kind === 'kill' && <path className="cross" d="M-5-5 5 5M5-5-5 5" />}
      {moment.kind === 'revive' && <circle className="cross" r="5" />}
      {(moment.kind === 'plant' || moment.kind === 'defuse') && <path className="diamond" d="M0-8 8 0 0 8-8 0Z" />}
      {moment.kind === 'defuse' && <path className="check" d="M-3 0-1 2.5 3-2" />}
      {moment.kind === 'end' && <path className="stop" d="M-4-6V6M4-6V6" />}
    </svg>
  );
}
