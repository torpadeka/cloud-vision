import { type ReactNode, useState } from 'react';
import type { At, Match, Player, PlayerCount, WinChances } from '../data/types';
import { agentName, count, mapName } from '../data/words';
import { Sign } from '../replay/Teams';
import { toRound, toRounds } from '../ui/route';
import { usePlayers } from './usePlayers';

type Row = PlayerCount & { player: Player };
type Column = { name: string; value: (row: Row) => number; show: (row: Row) => ReactNode };

/** What each player did in this match. The columns are never added up to one rating. */
export function Players({ match, order, chances }: { match: Match; order: string[]; chances: WinChances | null | undefined }) {
  const counts = usePlayers(match.id, chances);
  const [sorted, setSorted] = useState<string | null>(null);
  if (counts === undefined) return null;
  if (!counts) {
    return (
      <section>
        <h2>Players</h2>
        <p className="hint">The numbers of each player could not be loaded.</p>
      </section>
    );
  }

  const opens = (row: Row, moments: At[], text: ReactNode = moments.length) => <Count match={match} player={row.id} moments={moments} text={text} />;
  const all: Column[] = [
    {
      name: 'Round swing',
      value: (row) => row.swing?.points ?? -Infinity,
      show: (row) => row.swing && (
        <>
          {opens(row, row.rounds.map((n) => ({ n, t: 0 })), signed(row.swing.points))}
          <small>per round over {count(row.swing.rounds, 'round')}</small>
        </>
      ),
    },
    { name: 'Opening duels won', value: (row) => row.openingWon.length, show: (row) => opens(row, row.openingWon) },
    { name: 'Opening duels lost', value: (row) => row.openingLost.length, show: (row) => opens(row, row.openingLost) },
    { name: 'Trades', value: (row) => row.trades.length, show: (row) => opens(row, row.trades) },
    { name: 'Clutches won', value: (row) => won(row).length, show: (row) => <Clutches match={match} row={row} /> },
  ];
  const columns = counts.hasSwing ? all : all.slice(1);

  const column = columns.find((c) => c.name === sorted);
  const rows = counts.players
    .flatMap((c): Row[] => {
      const player = match.players.find((p) => p.id === c.id);
      return player ? [{ ...c, player }] : [];
    })
    // Without a choice, the players stand by team, so the page doesn't rank anyone.
    .sort((a, b) => (column ? column.value(b) - column.value(a) : 0) || order.indexOf(a.player.team) - order.indexOf(b.player.team) || a.player.name.localeCompare(b.player.name));

  const header = (name: string, key: string | null) => (
    <th scope="col" key={name} aria-sort={sorted === key ? (key ? 'descending' : 'other') : undefined}>
      <button type="button" onClick={() => setSorted(key)}>
        {name}
      </button>
    </th>
  );
  return (
    <section>
      <h2>Players</h2>
      <div className="scroll">
        <table className="players">
          <thead>
            <tr>
              {header('Player', null)}
              {columns.map((c) => header(c.name, c.name))}
            </tr>
          </thead>
          <tbody>
            {rows.map((row) => (
              <tr key={row.id}>
                <th scope="row">
                  <Sign shape={order.indexOf(row.player.team) === 1 ? 'two' : 'one'} />
                  {row.player.name}
                  <small>{agentName(row.player.agent)}</small>
                </th>
                {columns.map((c) => (
                  <td key={c.name} className={c.name === 'Clutches won' ? 'clutches' : undefined}>
                    {c.show(row)}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="hint">
        These numbers describe this match only, not how good a player is.{' '}
        {counts.hasSwing
          ? "Round swing is how much a player's kills, deaths, plants and defuses changed their team's chance to win. It can't see utility that did no damage, such as a smoke that saved the round. "
          : `${noSwing(match, chances)} `}
        The opening duel is the first kill of a round. A trade is killing an enemy within 5 seconds after they killed a teammate. A clutch is being the last one alive, and 1v2 counts the enemies left at that moment.
      </p>
    </section>
  );
}

const won = (row: Row) => row.clutches.filter((c) => c.won);

/** "+6 points", with a real minus. */
function signed(points: number): string {
  const whole = Math.round(points);
  return `${whole > 0 ? '+' : whole < 0 ? '−' : ''}${count(Math.abs(whole), 'point')}`;
}

const noSwing = (match: Match, chances: WinChances | null | undefined) =>
  chances ? `Round swing is hidden, because the win chance did not pass its test on ${mapName(match.map)}.` : 'Round swing is missing until the rounds to watch are worked out.';

/** A count that opens its rounds: one at its moment, several together. Only this player is brought out. */
function Count({ match, player, moments, text }: { match: Match; player: string; moments: At[]; text: ReactNode }) {
  const [first] = moments;
  if (!first) return text;
  const selected = { kind: 'player' as const, id: player };
  const rounds = new Set(moments.map((m) => m.n));
  const to = rounds.size === 1 ? toRound(match.id, first.n, { t: first.t, selected }) : toRounds([...rounds].map((n) => `${match.id}:${n}`), 0, selected);
  return (
    <a href={to} title={rounds.size === 1 ? `Watch round ${first.n}` : `Open ${rounds.size} rounds`}>
      {text}
    </a>
  );
}

function Clutches({ match, row }: { match: Match; row: Row }) {
  if (!row.clutches.length) return 0;
  return (
    <>
      {won(row).length} of {row.clutches.length}
      <small>
        {row.clutches.map((c) => (
          <a key={c.n} href={toRound(match.id, c.n, { t: c.t, selected: { kind: 'player', id: row.id } })} title={`Watch round ${c.n} from when they were alone`}>
            1v{c.against} {c.won ? 'won' : 'lost'}
          </a>
        ))}
      </small>
    </>
  );
}
