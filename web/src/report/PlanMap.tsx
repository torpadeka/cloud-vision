import { useMemo, useState } from 'react';
import type { PlaybookSpot, Side, Spot } from '../data/types';
import { count, mapName } from '../data/words';
import { EARLY } from '../match/Plans';
import { MapBack } from '../replay/MapBack';
import { useCamera } from '../replay/useCamera';
import type { FlatMap } from '../replay/useFlatMap';
import { useStageBox } from '../replay/useStageBox';
import { boundsOf, visible } from '../replay/view';
import { ZoomButtons } from '../replay/ZoomButtons';
import { openIds } from './open';
import { floorAround, HEIGHT, spread } from './spread';

interface Props {
  map: string;
  flat: FlatMap;
  /** Where the floor is. Empty if that is not known. */
  outline: Spot[][];
  side: Side;
  spots: PlaybookSpot[];
  team: string;
  /** Of the whole plan. */
  rounds: number;
  /** By player ID. */
  letters: Record<string, string>;
  nameOf: (player: string) => string;
}

const idsOf = (spots: PlaybookSpot[]) => [...new Set(spots.flatMap((s) => s.rounds))];
const playersOf = (spots: PlaybookSpot[]) => [...new Set(spots.map((s) => s.player))];

/** Where the players stood 10 seconds into the rounds of one plan. Marks never cover each other. */
export function PlanMap({ map, flat, outline, side, spots, team, rounds, letters, nameOf }: Props) {
  const { box, size } = useStageBox();
  const bounds = useMemo(() => boundsOf(flat.drawing, flat.minimap?.place ?? null, { bounds: null }), [flat]);
  const { view, dragging, handlers, zoomIn, zoomOut, whole } = useCamera(box, bounds, size);
  const floor = useMemo(() => floorAround(outline), [outline]);
  const [told, setTold] = useState<string | null>(null);

  const textOf = useMemo(() => (some: PlaybookSpot[]) => {
    const players = playersOf(some);
    if (players.length > 1) return String(players.length);
    const number = idsOf(some).length;
    return (letters[players[0]!] ?? '?') + (number > 1 ? number : '');
  }, [letters]);
  const placed = useMemo(() => {
    const widthOf = (some: PlaybookSpot[]) => Math.max(HEIGHT, textOf(some).length * 9 + 10);
    return spread(spots, view.scale, widthOf, floor).map((p) => ({ ...p, width: widthOf(p.marks), key: p.marks.map((m) => `${m.player} ${m.pos.join(' ')}`).join(', ') }));
  }, [spots, view.scale, textOf, floor]);

  const tell = (some: PlaybookSpot[]) => playersOf(some).map((p) => `${nameOf(p)}, ${idsOf(some.filter((s) => s.player === p)).length} of ${count(rounds, 'round')}`);
  const open = placed.find((p) => p.key === told);
  const tip = open && view.at(open.pos);
  return (
    <div ref={box} className={`stage${view.zoom > 1 ? ' close' : ''}${dragging ? ' dragging' : ''}`} role="group" aria-label={`Map of ${mapName(map)}`} tabIndex={0} {...handlers}>
      <MapBack flat={flat} view={view} />
      <svg className="marks" width={view.width} height={view.height}>
        {/* The one used most comes last, so the keyboard ends there and it lies on top while the map moves. */}
        {[...placed].reverse().map(({ marks, pos, width, key }) => {
          const at = view.at(pos as Spot);
          if (!visible(view, at)) return null;
          const players = playersOf(marks);
          const who = players.length > 1 ? { kind: 'team' as const, id: team } : { kind: 'player' as const, id: players[0]! };
          const text = `${players.length > 1 ? `${players.length} players close together: ` : ''}${tell(marks).join('; ')}`;
          return (
            <a
              key={key} className={`spot two${players.length > 1 ? ' several' : ''}`} href={openIds(idsOf(marks), EARLY, who)} aria-label={text}
              onPointerEnter={() => setTold(key)} onPointerLeave={() => setTold(null)} onFocus={() => setTold(key)} onBlur={() => setTold(null)}
            >
              <g transform={`translate(${at[0].toFixed(1)} ${at[1].toFixed(1)})`}>
                <rect x={-width / 2} y={-HEIGHT / 2} width={width} height={HEIGHT} rx={side === 'attack' ? HEIGHT / 2 : 5} />
                <text>{textOf(marks)}</text>
              </g>
            </a>
          );
        })}
      </svg>
      {open && tip && (
        // The mark says the same to screen readers.
        <ul className={`mark-tip${tip[1] < view.height / 2 ? ' below' : ''}`} style={{ left: Math.min(Math.max(tip[0], 110), view.width - 110), top: tip[1] }} aria-hidden="true">
          {tell(open.marks).map((line) => <li key={line}>{line}</li>)}
        </ul>
      )}
      <ZoomButtons zoomIn={zoomIn} zoomOut={zoomOut} whole={whole} />
    </div>
  );
}
