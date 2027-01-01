import { useMemo, useState } from 'react';
import type { HoldingSpot, Match, OperatorSide } from '../data/types';
import { count, mapName } from '../data/words';
import { MapBack, RIOT_NOTICE } from '../replay/MapBack';
import { timeOf } from '../replay/say';
import { useCamera } from '../replay/useCamera';
import { type FlatMap, useFlatMap } from '../replay/useFlatMap';
import { useStageBox } from '../replay/useStageBox';
import { boundsOf, visible } from '../replay/view';
import { ZoomButtons } from '../replay/ZoomButtons';
import { Choice } from '../ui/parts';
import { toRound } from '../ui/route';
import { nameOf, openRounds } from './names';

const MOMENTS = [{ value: 'early' as const, label: 'At 10 seconds' }, { value: 'kills' as const, label: 'At each Operator kill' }];

interface Props {
  match: Match;
  mapFile: string;
  order: string[];
  sides: OperatorSide[];
  hasPlaces: boolean;
}

/** Where a team's Operator players stood, one side at a time, on the map and as a list. */
export function OperatorMap({ match, mapFile, order, sides, hasPlaces }: Props) {
  const flat = useFlatMap(mapFile, match.madeUp);
  const some = sides.filter((s) => s.early.length || s.kills.length);
  const roundsOf = (s: OperatorSide) => new Set(s.holders.flatMap((h) => h.rounds)).size;
  // The side with the most Operator rounds says the most.
  const first = [...some].sort((a, b) => roundsOf(b) - roundsOf(a))[0];
  const [chosen, setChosen] = useState<string | null>(null);
  const [moment, setMoment] = useState<'early' | 'kills'>('early');
  const keyOf = (s: OperatorSide) => `${s.side} ${s.team}`;
  const side = some.find((s) => keyOf(s) === chosen) ?? first;
  if (!side) return null;
  const spots = side[moment];
  const shape = order.indexOf(side.team) === 1 ? 'two' : 'one';
  return (
    <div className="operator-map">
      <h3>Where they held it</h3>
      <div className="operator-options">
        <label>
          Team and side
          <select value={keyOf(side)} onChange={(e) => setChosen(e.target.value)}>
            {some.map((s) => (
              <option key={keyOf(s)} value={keyOf(s)}>
                {match.teams.find((t) => t.id === s.team)?.name} on {s.side}
              </option>
            ))}
          </select>
        </label>
        <Choice label="Which moment" options={MOMENTS} value={moment} onChange={setMoment} />
      </div>
      {flat ? <Spots match={match} flat={flat} spots={spots} shape={shape} side={side.side} /> : <p role="status">Opening the map…</p>}
      {spots.length ? (
        <ul className="plain">
          {spots.map((s) => (
            <li key={keyOfSpot(s)}>
              {nameOf(match, s.player)}, {placeName(s.place)}:{' '}
              {moment === 'kills' ? <Times match={match} spot={s} /> : <a href={openRounds(match, s.player, s.times)}>{count(s.rounds, 'round')}</a>}
            </li>
          ))}
        </ul>
      ) : (
        <p className="hint">{moment === 'kills' ? 'No kill with an Operator.' : 'Nobody started a round with one.'}</p>
      )}
      <p className="hint">
        The number on a mark is its rounds. Nearby positions in one {hasPlaces ? 'named place' : 'part of the map'} share a mark.
        {!hasPlaces && ' Places have no names until the map is built.'}
        {moment === 'kills' && ' Kills with an Operator that was picked up during the round count too.'}
      </p>
      {flat?.minimap && (
        <details>
          <summary>The minimap belongs to Riot Games</summary>
          <p>{RIOT_NOTICE}</p>
        </details>
      )}
    </div>
  );
}

const keyOfSpot = (s: HoldingSpot) => `${s.player} ${s.pos.join(' ')}`;
const placeName = (place: string | null) => place ?? 'a place without a name';

/** Kills are at different times, so each one has its own link. */
function Times({ match, spot }: { match: Match; spot: HoldingSpot }) {
  return (
    <span className="throws">
      {count(spot.times.length, 'kill')}{' '}
      {spot.times.map(({ n, t }, i) => {
        const round = match.rounds.find((r) => r.n === n);
        return (
          <a key={i} href={toRound(match.id, n, { t, selected: { kind: 'player', id: spot.player } })}>
            Round {n}
            {round && `, ${timeOf(round, t)}`}
          </a>
        );
      })}
    </span>
  );
}

function Spots({ match, flat, spots, shape, side }: { match: Match; flat: FlatMap; spots: HoldingSpot[]; shape: 'one' | 'two'; side: 'attack' | 'defense' }) {
  const { box, size } = useStageBox();
  const bounds = useMemo(() => boundsOf(flat.drawing, flat.minimap?.place ?? null, match), [flat, match]);
  const { view, dragging, handlers, zoomIn, zoomOut, whole } = useCamera(box, bounds, size);
  return (
    <div ref={box} className={`stage${view.zoom > 1 ? ' close' : ''}${dragging ? ' dragging' : ''}`} role="group" aria-label={`Map of ${mapName(match.map)}`} tabIndex={0} {...handlers}>
      <MapBack flat={flat} view={view} />
      <svg className="marks" width={view.width} height={view.height}>
        {/* The most used one comes last, so it lies on top. */}
        {[...spots].reverse().map((s) => {
          const at = view.at(s.pos);
          if (!visible(view, at)) return null;
          const text = `${nameOf(match, s.player)}, ${placeName(s.place)}, ${count(s.rounds, 'round')}`;
          return (
            <a key={keyOfSpot(s)} className={`spot ${shape}`} href={openRounds(match, s.player, s.times)} aria-label={text}>
              <g transform={`translate(${at[0].toFixed(1)} ${at[1].toFixed(1)})`}>
                <title>{text}</title>
                {side === 'attack' ? <circle r="12" /> : <rect x="-11" y="-11" width="22" height="22" rx="4" />}
                <text>{s.rounds}</text>
              </g>
            </a>
          );
        })}
      </svg>
      <ZoomButtons zoomIn={zoomIn} zoomOut={zoomOut} whole={whole} />
    </div>
  );
}
