import { abilityOf } from '../data/abilities';
import type { Match } from '../data/types';
import { count } from '../data/words';
import { placeOf } from '../lineups/words';
import type { FlatMap } from '../replay/useFlatMap';
import { timeOf } from '../replay/say';
import { Choice } from '../ui/parts';
import type { Asked } from './asked';
import { FlatHeat } from './FlatHeat';
import { Map3D } from './Map3D';
import { marksOf, NoFlashed, shapeOf, ThrowRow, watchOf } from './rows';
import type { Picture, Throw } from './throws';

const VIEWS = [{ value: 'flat' as const, label: 'Flat map' }, { value: '3d' as const, label: '3D' }];

interface Props {
  match: Match;
  mapFile: string;
  order: string[];
  flat: FlatMap | null;
  /** Every throw of the match. The filters above don't reach down here. */
  throws: Throw[];
  asked: Asked;
  onChange: (part: Partial<Asked>) => void;
}

/** Every throw of one player, on one map and in one list. */
export function OnePlayer({ match, mapFile, order, flat, throws, asked, onChange }: Props) {
  const players = [...match.players].sort((a, b) => order.indexOf(a.team) - order.indexOf(b.team));
  const player = players.find((p) => p.id === asked.who) ?? players[0];
  if (!player) return null;
  const mark = marksOf(match, order);
  const own = throws.filter((one) => one.cast.player === player.id);
  const abilities = [...new Set(own.flatMap((one) => one.cast.ability ?? []))];
  const used = abilities.find((a) => a === asked.used);
  const shown = used ? own.filter((one) => one.cast.ability === used) : own;
  const groups = [...new Set(shown.map((one) => abilityOf(one.cast.ability).name))];
  const picture: Picture = { kind: 'throws', throws: shown, team: shapeOf(order, player.team) };
  const open = (id: string) => {
    const one = shown.find((t) => t.id === id);
    if (one) window.location.hash = watchOf(match, one);
  };
  return (
    <section className="one-player" aria-labelledby="one-player">
      <h2 id="one-player">One player, every throw</h2>
      <div className="who" role="group" aria-label="Whose throws">
        {players.map((p) => (
          <button key={p.id} type="button" aria-pressed={p === player} onClick={() => onChange({ who: p.id, used: undefined })}>
            {mark(p)}
            {p.name}
          </button>
        ))}
      </div>
      <div className="one-player-board">
        <div>
          <Choice label="Map of one player" options={VIEWS} value={asked.seen ?? 'flat'} onChange={(view) => onChange({ seen: view === '3d' ? view : undefined })} />
          {asked.seen ? (
            <div className="utility-3d">
              <Map3D mapFile={mapFile} picture={picture} onPick={open} />
            </div>
          ) : flat ? (
            <FlatHeat match={match} flat={flat} picture={picture} />
          ) : (
            <p role="status">Opening the map…</p>
          )}
          {!asked.seen && <p className="hint">Dashes show the aim. Pick a throw in the list or on the flat map to watch it.</p>}
        </div>
        <div className="one-player-list">
          {own.length ? (
            <>
              <p>
                {count(shown.length, 'throw')} in {count(new Set(shown.map((one) => one.round.n)).size, 'round')}.
              </p>
              <label>
                Ability of {player.name}
                <select value={used ?? ''} onChange={(e) => onChange({ used: e.target.value || undefined })}>
                  <option value="">All abilities</option>
                  {abilities.map((a) => (
                    <option key={a} value={a}>
                      {abilityOf(a).name}
                    </option>
                  ))}
                </select>
              </label>
              {used && abilityOf(used).type === 'flash' && <NoFlashed />}
              {groups.map((name) => (
                <div key={name} role="group" aria-label={name}>
                  <h3>{name}</h3>
                  <ul>
                    {shown.filter((one) => abilityOf(one.cast.ability).name === name).map((one) => (
                      <ThrowRow key={one.id} match={match} one={one}>
                        <span>
                          {placeOf(one)} <small>{timeOf(one.round, one.cast.t)}</small>
                        </span>
                      </ThrowRow>
                    ))}
                  </ul>
                </div>
              ))}
            </>
          ) : (
            <p className="hint">{player.name} used no utility with a known position.</p>
          )}
        </div>
      </div>
    </section>
  );
}
