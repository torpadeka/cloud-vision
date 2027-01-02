import { abilityOf } from '../data/abilities';
import type { Lineups, Playbook, Side } from '../data/types';
import { BUY, count } from '../data/words';
import { keyOf, placeOf, whenOf } from '../lineups/words';
import { fromPlace } from '../match/names';
import type { Played } from '../lineups/asked';
import { PART } from '../match/UtilityUse';
import { Changes } from './Changes';
import { Lost } from './Lost';
import { ON, Open } from './open';

const LINEUPS = 8;
const BUYS = ['gun', 'low', 'pistol'] as const;

interface Props {
  lineups: Lineups;
  playbook: Playbook;
  side: Side;
  /** All games of the team on this map. */
  all: Played[];
  nameOf: (player: string) => string;
  /** The Lineups page with the same games, and one of them open if asked. */
  toLineup: (open?: string, spot?: number) => string;
}

/** What doesn't need plans: round types, lost rounds, what changed, repeated lineups, utility and the Operator. Maps without plans have these too. */
export function Habits({ lineups, playbook, side, all, nameOf, toLineup }: Props) {
  const own = playbook.sides[side];
  const team = { kind: 'team' as const, id: playbook.team };
  const one = (id: string) => ({ kind: 'player' as const, id });
  const spots = lineups.abilities.filter((a) => a.side === side).flatMap((a) => a.spots.map((spot, i) => ({ a, spot, n: i + 1 }))).sort((x, y) => y.spot.rounds - x.spot.rounds);
  const { holders, spots: held, won, lost } = own.operator;
  const total = own.rounds.length;
  return (
    <>
      <section>
        <h2 id="report-rounds">Rounds {ON[side]}</h2>
        <div className="scroll">
          <table aria-labelledby="report-rounds">
            <thead><tr><th scope="col">Round type</th><th scope="col">Rounds</th><th scope="col">Won</th></tr></thead>
            <tbody>
              <tr><th scope="row">All</th><td><Open ids={own.rounds} who={team}>{total}</Open></td><td><Open ids={own.won} who={team}>{own.won.length}</Open></td></tr>
              {BUYS.filter((buy) => own.buys[buy].rounds.length).map((buy) => (
                <tr key={buy}>
                  <th scope="row">{BUY[buy]}</th>
                  <td><Open ids={own.buys[buy].rounds} who={team}>{own.buys[buy].rounds.length}</Open></td>
                  <td><Open ids={own.buys[buy].won} who={team}>{own.buys[buy].won.length}</Open></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <Lost playbook={playbook} side={side} />
      <Changes {...{ playbook, side, all, nameOf, toLineup }} />

      <section>
        <h2 id="report-lineups">Lineups {ON[side]}</h2>
        {!spots.length && <p className="hint">They used nothing from the same spot often enough.</p>}
        {!!spots.length && (
          <div className="scroll">
            <table aria-labelledby="report-lineups">
              <thead><tr><th scope="col">Ability</th><th scope="col">Player</th><th scope="col">Used in</th></tr></thead>
              <tbody>
                {spots.slice(0, LINEUPS).map(({ a, spot, n }) => (
                  <tr key={`${keyOf(a)} ${n}`}>
                    <th scope="row"><a href={toLineup(keyOf(a), n)}>{abilityOf(a.ability).name}</a><small>{placeOf(spot)}, {whenOf(spot.t).replace(/^As/, 'as')}</small></th>
                    <td>{nameOf(a.player)}</td>
                    <td><Open ids={[...new Set(spot.throws.map((t) => t.round))]} t={spot.t} who={one(a.player)}>{spot.rounds} of {count(total, 'round')}</Open></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
        <p className="scout-more"><a href={toLineup()}>{spots.length > LINEUPS ? `See all ${spots.length} lineups on the map` : 'Open the lineups on the map'}</a></p>
      </section>

      <section>
        <h2 id="report-utility">Most used utility {ON[side]}</h2>
        {!own.utility.length && <p className="hint">No utility used.</p>}
        {!!own.utility.length && (
          <div className="scroll">
            <table aria-labelledby="report-utility">
              <thead><tr><th scope="col">Utility</th><th scope="col">Player</th><th scope="col">Used in</th></tr></thead>
              <tbody>
                {own.utility.map((u) => (
                  <tr key={`${u.player} ${u.ability} ${u.place} ${u.part}`}>
                    <th scope="row">{abilityOf(u.ability).name} {fromPlace(u.place)}, {PART[u.part]}</th>
                    <td>{nameOf(u.player)}</td>
                    <td><Open ids={u.rounds} t={u.t} who={one(u.player)}>{u.rounds.length} of {count(u.of, 'round')}</Open></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
        <p className="hint scout-more">
          {playbook.hasPlaces ? 'A place is where the player stood, not where the utility landed.' : 'Places have no names until the map is built.'} The rounds are counted out of all rounds the player was in {ON[side]}.
        </p>
      </section>

      <section>
        <h2 id="report-operator">Operator {ON[side]}</h2>
        {!holders.length && <p className="hint">Nobody started a round {ON[side]} with an Operator.</p>}
        {!!holders.length && (
          <>
            <div className="scroll">
              <table aria-labelledby="report-operator">
                <thead><tr><th scope="col">Player</th><th scope="col">Started with it</th><th scope="col">Won</th><th scope="col">Where they stood 10 seconds in</th></tr></thead>
                <tbody>
                  {holders.map((h) => (
                    <tr key={h.player}>
                      <th scope="row">{nameOf(h.player)}</th>
                      <td><Open ids={h.rounds} who={one(h.player)}>{h.rounds.length} of {count(total, 'round')}</Open></td>
                      <td><Open ids={h.won} who={one(h.player)}>{h.won.length}</Open></td>
                      <td className="scout-places">
                        {held.filter((s) => s.player === h.player).map((s, i) => (
                          <span key={s.place}>{i > 0 && ', '}{s.place ?? 'places without a name'} <Open ids={s.rounds} t={10} who={one(h.player)} label={`${s.place ?? 'Places without a name'}, ${count(s.rounds.length, 'round')}`}>{s.rounds.length}</Open></span>
                        ))}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <p className="scout-more">
              Opening duels of the Operator player: <Open ids={won.map((d) => d.round)} who={team}>won {won.length}</Open>, <Open ids={lost.map((d) => d.round)} who={team}>lost {lost.length}</Open>.{' '}
              <span className="hint">The opening duel is the first kill of a round.</span>
            </p>
          </>
        )}
      </section>
    </>
  );
}
