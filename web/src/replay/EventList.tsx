import { useMemo } from 'react';
import { abilityOf } from '../data/abilities';
import type { Match, Round } from '../data/types';
import { countdown } from '../data/words';
import { CastShape } from './CastMark';
import { useClock } from './clock';
import { eventsOf, type RoundEvent, tellEvent } from './events';
import type { Site } from './moments';
import { timeOf } from './say';
import { timerAt } from './state';

interface Props {
  match: Match;
  round: Round;
  time: number;
  teams: string[];
  sites: Site[];
}

/** Everything that happened in the round, in order. A click goes to its exact moment. */
export function EventList({ match, round, time, teams, sites }: Props) {
  const { event: chosen, show } = useClock();
  const events = useMemo(() => eventsOf(round), [round]);
  const now = events.find((e) => e.id === chosen && e.t === time) ?? events.findLast((e) => e.t <= time);
  return (
    <ol className="events" aria-label="Events">
      {events.map((e) => {
        const { text, more } = tellEvent(e, match, round, sites);
        const { phase, seconds } = timerAt(round, e.t);
        return (
          <li key={e.id}>
            <button type="button" aria-current={e === now || undefined} aria-label={`${timeOf(round, e.t)}, ${text}${more && `: ${more}`}`} onClick={() => show(e.t, e.id)}>
              <time>{phase === 'before' ? `-${countdown(seconds)}` : countdown(seconds)}</time>
              <Glyph event={e} team={(id) => (match.players.find((p) => p.id === id)?.team === teams[0] ? 'one' : 'two')} />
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
function Glyph({ event, team }: { event: RoundEvent; team: (player: string) => 'one' | 'two' }) {
  if (event.kind === 'cast') {
    const shape = team(event.cast.player);
    return (
      <svg className={`glyph cast ${shape}`} viewBox="-26 -26 52 52" aria-hidden="true">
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
