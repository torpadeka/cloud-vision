import { useMemo } from 'react';
import type { Match, Round } from '../data/types';
import { mapName } from '../data/words';
import { toRound } from '../ui/route';
import { useClock } from './clock';
import { letters } from './letters';
import { MapBack } from './MapBack';
import { covers } from './selection';
import { OLD } from './state';
import { useCamera } from './useCamera';
import { useStageBox } from './useStageBox';
import type { FlatMap } from './useFlatMap';
import { boundsOf, visible } from './view';
import { where } from './where';
import { ZoomButtons } from './ZoomButtons';

export function ComparisonStage({ flat, entries, list }: { flat: FlatMap; entries: { match: Match; round: Round }[]; /** The whole list, see `writeList`. */ list: string }) {
  const { box, size } = useStageBox();
  const match = entries[0]!.match;
  const bounds = useMemo(() => boundsOf(flat.drawing, flat.minimap?.place ?? null, match), [flat, match]);
  const { view, dragging, handlers, zoomIn, zoomOut, whole } = useCamera(box, bounds, size);
  const time = useClock((state) => state.time);
  const selected = useClock((state) => state.selected);
  const rounds = useMemo(() => entries.map(({ match, round }) => ({ match, round, labels: letters(match.players) })), [entries]);
  return (
    <div ref={box} className={`stage comparison-stage${view.zoom > 1 ? ' close' : ''}${dragging ? ' dragging' : ''}`} role="group" aria-label={`Map of ${mapName(match.map)}`} tabIndex={0} {...handlers}>
      <MapBack flat={flat} view={view} />
      <svg className="marks comparison-marks" width={view.width} height={view.height} aria-label="Round positions">
        {rounds.map(({ match, round, labels }) => {
          if (time < round.start || time > round.end) return null;
          const href = toRound(match.id, round.n, { t: time, selected, list });
          return (
            <g key={round.id}>
              {match.players.map((player) => {
                const side = round.teams[player.team]?.side;
                if (!side || !covers(selected, player)) return null;
                const position = where(round, player.id, time);
                if (position.kind === 'none') return null;
                const at = view.at(position.pos);
                if (!visible(view, at)) return null;
                const faded = position.kind === 'last' && position.age > OLD;
                return (
                  <a
                    key={player.id}
                    data-round={round.id}
                    href={href}
                    className={`comparison-dot ${side}${faded ? ' stale' : ''}`}
                    tabIndex={-1}
                    aria-label={`${player.name} · Round ${round.n} · ${match.teams.map((team) => team.name).join(' vs ')}`}
                  >
                    <g transform={`translate(${at[0].toFixed(1)} ${at[1].toFixed(1)})`}>
                      <title>{`${player.name} · Round ${round.n}`}</title>
                      {side === 'attack' ? <circle r="7" /> : <rect x="-6.5" y="-6.5" width="13" height="13" rx="2" />}
                      <text>{position.kind === 'dead' ? '×' : labels[player.id]}</text>
                    </g>
                  </a>
                );
              })}
            </g>
          );
        })}
      </svg>
      <ZoomButtons zoomIn={zoomIn} zoomOut={zoomOut} whole={whole} />
    </div>
  );
}
