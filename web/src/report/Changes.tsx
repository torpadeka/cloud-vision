import type { ReactNode } from 'react';
import { abilityOf } from '../data/abilities';
import type { Habit, Playbook, Side } from '../data/types';
import { agentName, count, day } from '../data/words';
import type { Played } from '../lineups/asked';
import { keyOf, placeOf, whenOf } from '../lineups/words';
import { rival, splitRound } from '../lineups/LineupsPage';
import { ON, Open } from './open';

interface Props {
  playbook: Playbook;
  side: Side;
  /** All games of the team on this map. */
  all: Played[];
  nameOf: (player: string) => string;
  toLineup: (open?: string, spot?: number) => string;
}

/** Habits game by game, and which ones are gone or new in the latest of the chosen games. */
export function Changes({ playbook, side, all, nameOf, toLineup }: Props) {
  const habits = playbook.changes?.[side];
  const games = playbook.games.map(({ id }) => ({ id, played: all.find(({ game }) => game.id === id), rounds: playbook.sides[side].rounds.filter((r) => splitRound(r).game === id).length }));
  const latest = games[games.length - 1]?.played;
  const title = <h2 id="report-changes">What changed {ON[side]}</h2>;
  if (!habits) return <section>{title}<p className="hint">This needs at least 3 games.</p></section>;

  const marked = habits.filter((h) => h.mark);
  const others = habits.filter((h) => !h.mark);
  const table = (some: Habit[], label: string) => (
    <div className="scroll">
      <table className="scout-games" aria-label={label}>
        <thead>
          <tr>
            <th scope="col">Habit</th>
            {some === marked && <th scope="col">Latest game</th>}
            {games.map(({ id, played, rounds }) => (
              <th key={id} scope="col"><span>{played ? day(played.series.date) : id}</span>{played && <small>{rival(played, playbook.team)}</small>}<small>{count(rounds, 'round')}</small></th>
            ))}
          </tr>
        </thead>
        <tbody>
          {some.map((h, n) => (
            <tr key={`${n} ${h.player} ${h.ability} ${h.spot}`}>
              <th scope="row"><Name {...{ habit: h, nameOf, toLineup }} /></th>
              {some === marked && <td><Mark habit={h} team={playbook.team} last={playbook.games[playbook.games.length - 1]!} /></td>}
              {games.map(({ id }, i) => (
                <td key={id}>
                  {h.played[i] ? <Open ids={h.games[i]!} t={h.t} who={{ kind: 'player', id: h.player }}>{h.games[i]!.length}</Open> : <span className="hint" role="img" aria-label="not there">–</span>}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
  return (
    <section>
      {title}
      {latest && <p>This compares the latest of these games, on {day(latest.series.date)} against {rival(latest, playbook.team)}, with the {games.length - 1} before it. One game can't show if something is a new plan or a one-off.</p>}
      {marked.length ? table(marked, `What changed ${ON[side]}`) : <p className="hint">No habit is gone or new.</p>}
      {!!others.length && (
        <details className="scout-others">
          <summary>{marked.length ? `${count(others.length, 'other habit')} game by game` : `${count(others.length, 'habit')} game by game`}</summary>
          {table(others, `Other habits ${ON[side]}`)}
        </details>
      )}
      <p className="hint scout-more">
        Habits are lineups and starting with the Operator. Gone: in every earlier game, and in no round of the latest. New: in at least 3 rounds of the latest game, and never before.
        {habits.some((h) => h.mark === 'close') && ' Almost the same: the player did not use this lineup, but somebody on the team stood and aimed nearly the same.'}
        {habits.some((h) => h.played.includes(false)) && ' A dash means that the player was not in that game or played another agent.'}
      </p>
    </section>
  );
}

function Name({ habit: { player, agent, ability, spot, place, t }, nameOf, toLineup }: { habit: Habit } & Pick<Props, 'nameOf' | 'toLineup'>): ReactNode {
  if (!ability || !agent) return <>Starts with the Operator<small>{nameOf(player)}</small></>;
  const { name } = abilityOf(ability);
  return <>{spot ? <a href={toLineup(keyOf({ player, agent, ability }), spot)}>{name}</a> : name}<small>{nameOf(player)}, {placeOf({ place }).replace(/^A place/, 'a place')}, {whenOf(t).replace(/^As/, 'as')}</small></>;
}

/** What is different in the latest game. A lineup is also gone when its player sat out or played another agent, so this says it. */
function Mark({ habit: { mark, player, agent, played, close }, team, last }: { habit: Habit; team: string; last: Playbook['games'][number] }) {
  if (mark === 'close') return <>Almost the same<small>in <Open ids={close} who={{ kind: 'team', id: team }}>{count(close.length, 'round')}</Open></small></>;
  if (mark === 'new') return <><b>New</b>{!played.slice(0, -1).includes(true) && <small>{agent ? `their first of these games as ${agentName(agent)}` : 'their first of these games'}</small>}</>;
  const now = last.players.find((p) => p.id === player)?.agent;
  return <><b>Gone</b>{!played[played.length - 1] && <small>{now ? `played ${agentName(now)}` : "didn't play"}</small>}</>;
}
