import type { CSSProperties, ReactNode } from 'react';
import type { Match, Round } from '../data/types';
import { SPEEDS, useClock } from './clock';
import { idOf } from './events';
import { type Moment, nextStop, previousStop, type Site, tell } from './moments';
import { timeOf } from './say';

/** Seconds. Pressing "previous" again while it plays goes past the event it just went to. */
const AGAIN = 0.8;

/** The same step for the button and the key. It also stops, so that the coach can look. */
export function jump(round: Round, events: Moment[], way: 'next' | 'previous') {
  const { time, playing, show } = useClock.getState();
  const to = way === 'next' ? nextStop(events, time) : previousStop(events, time, playing ? AGAIN : 0);
  if (to === null) return;
  const at = events.findLast((m) => m.t === to);
  show(to, at ? idOf(at, round) : null);
}

interface Props {
  match: Match;
  round: Round;
  time: number;
  teams: string[];
  sites: Site[];
  /** The events that are shown. */
  events: Moment[];
}

export function Controls({ match, round, time, teams, sites, events }: Props) {
  const { from, to, show } = useClock();
  const team = (player: string) => (match.players.find((p) => p.id === player)?.team === teams[0] ? 'one' : 'two');
  const steps = { previous: previousStop(events, time) !== null, next: nextStop(events, time) !== null, go: (way: 'next' | 'previous') => jump(round, events, way) };
  return (
    <Playback label="Time in the round" time={time} says={timeOf(round, time)} steps={steps}>
      {round.plant && events.some((m) => m.kind === 'plant') && (
        // Near the end of the bar, the word goes to the left of its line.
        <span className={`when ${round.plant.t > from + (to - from) * 0.85 ? 'before' : ''}`} style={share(round.plant.t, from, to)}>
          Planted
        </span>
      )}
      {events.map((m) => {
        if (m.kind !== 'kill' && m.kind !== 'revive') return null;
        const { text, more } = tell(m, match, round, sites);
        const about = `${timeOf(round, m.t)}, ${text}${more && `: ${more}`}`;
        const player = m.kind === 'kill' ? m.kill.victim : m.player;
        return (
          <button key={`${m.kind} ${m.t} ${player}`} type="button" className={`moment ${m.kind} ${team(player)}`} style={share(m.t, from, to)} aria-label={about} data-tip={about} onClick={() => show(m.t, idOf(m, round))}>
            <svg width="12" height="12" viewBox="-6 -6 12 12" aria-hidden="true">
              {m.kind === 'kill' ? <path d="M-4-4 4 4M4-4-4 4" /> : <circle r="4" />}
            </svg>
          </button>
        );
      })}
    </Playback>
  );
}

/** How far along the bar a time is. */
const share = (t: number, from: number, to: number) => ({ '--at': to > from ? (Math.min(to, Math.max(from, t)) - from) / (to - from) : 0 }) as CSSProperties;

interface PlaybackProps {
  label: string;
  time: number;
  /** The time in words. */
  says: string;
  /** Buttons for the next and previous event. Many rounds together have none. */
  steps?: { previous: boolean; next: boolean; go: (way: 'next' | 'previous') => void };
  /** Marks on the bar. */
  children?: ReactNode;
}

/** Play, the bar and the speeds, for one round or many. */
export function Playback({ label, time, says, steps, children }: PlaybackProps) {
  const { from, to, speed, playing, play, pause, seek, setSpeed } = useClock();
  return (
    <div className="controls" role="group" aria-label="Playback">
      <div className="buttons">
        {steps && (
          <button type="button" aria-label="Previous event" title="Previous event (Shift + Left)" disabled={!steps.previous} onClick={() => steps.go('previous')}>
            <Icon d="M7 5v14M18 5v14L9 12z" />
          </button>
        )}
        <button type="button" className="play" aria-label={playing ? 'Pause' : 'Play'} title={`${playing ? 'Pause' : 'Play'} (Space)`} onClick={playing ? pause : play}>
          <Icon d={playing ? 'M8 5h3v14H8zM14 5h3v14h-3z' : 'M8 5v14l11-7z'} />
        </button>
        {steps && (
          <button type="button" aria-label="Next event" title="Next event (Shift + Right)" disabled={!steps.next} onClick={() => steps.go('next')}>
            <Icon d="M17 5v14M6 5v14l9-7z" />
          </button>
        )}
      </div>
      <div className="bar" style={share(time, from, to)}>
        <input type="range" aria-label={label} aria-valuetext={says} min={from} max={to} step="any" value={time} onChange={(e) => seek(e.target.valueAsNumber)} />
        <span className="when before start" style={share(0, from, to)}>
          Barriers drop
        </span>
        {children}
      </div>
      <div className="speeds" role="group" aria-label="Speed">
        {SPEEDS.map((s) => (
          <button key={s} type="button" aria-pressed={s === speed} onClick={() => setSpeed(s)}>
            {s}x
          </button>
        ))}
      </div>
    </div>
  );
}

const Icon = ({ d }: { d: string }) => (
  <svg width="24" height="24" viewBox="0 0 24 24" aria-hidden="true">
    <path d={d} />
  </svg>
);
