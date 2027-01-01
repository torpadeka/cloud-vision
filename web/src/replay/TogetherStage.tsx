import { memo, useMemo, useState } from 'react';
import type { Match } from '../data/types';
import { day, mapName } from '../data/words';
import { letters } from './letters';
import { MapBack } from './MapBack';
import { describe } from './say';
import { Cross, Dot, Tip } from './Stage';
import type { Dot as Placed, Entry, Groups, Shape } from './together';
import type { FlatMap } from './useFlatMap';
import { useSize } from './useSize';
import { boundsOf, fit } from './view';

interface Props {
  /** Any match of the list. They are all on the same map. */
  match: Match;
  dots: Placed[];
  flat: FlatMap;
  colors: Groups;
  /** The rounds are from more than one match, so a dot has to say which one. */
  several: boolean;
  /** ID of the round that is pointed at, here or in the list. */
  pointed: string | null;
  onPoint: (round: string | null) => void;
  onOpen: (entry: Entry) => void;
}

/** Only the place changes from frame to frame. With hundreds of dots, drawing their insides again would cost most of the time. */
const Sign = memo(function Sign({ dead, team, letter }: { dead: boolean; team: Shape; letter: string }) {
  return dead ? <Cross team={team} letter="" /> : <Dot team={team} letter={letter} />;
});

/** The map with everyone from all rounds. Pointing at someone brings out the rest of their round. */
export function TogetherStage({ match, dots, flat, colors, several, pointed, onPoint, onOpen }: Props) {
  const { box, size } = useSize();
  const [over, setOver] = useState<string | null>(null);
  const bounds = useMemo(() => boundsOf(flat.drawing, flat.minimap?.place ?? null, match), [flat, match]);
  const view = useMemo(() => fit(bounds, size.width, size.height), [bounds, size]);
  const marks = useMemo(() => new Map<Match, Record<string, string>>(), []);
  const letter = ({ entry, player }: Placed) => {
    const found = marks.get(entry.match) ?? letters(entry.match.players);
    marks.set(entry.match, found);
    return found[player.id] ?? '';
  };
  const idOf = (d: Placed) => `${d.entry.round.id} ${d.player.id}`;
  const named = dots.find((d) => idOf(d) === over);
  // The living lie on top of the dead, and the round that is pointed at on top of all.
  const rank = (d: Placed) => (d.entry.round.id === pointed ? 2 : 0) + (d.died === null ? 1 : 0);
  const order = [...dots].sort((a, b) => rank(a) - rank(b));

  return (
    <div ref={box} className="stage" role="group" aria-label={`Map of ${mapName(match.map)}`}>
      <MapBack flat={flat} view={view} />
      <svg className={pointed ? 'marks pointing' : 'marks'} width={size.width} height={size.height}>
        {order.map((d) => {
          if (d.where.kind === 'none') return null;
          const id = idOf(d);
          const [x, y] = view.at(d.where.pos);
          const shape = colors.shape(d.entry, d.player.team);
          const classes = ['mark', shape, d.died !== null && 'dead', d.faded && 'faded', d.entry.round.id === pointed && 'of-round', id === over && 'named'].filter(Boolean).join(' ');
          return (
            // The list of rounds does the same with the keyboard.
            <g
              key={id}
              className={classes}
              transform={`translate(${x.toFixed(1)} ${y.toFixed(1)}) scale(.8)`}
              data-player={d.player.id}
              data-round={d.entry.round.id}
              role="img"
              aria-label={`${d.player.name}, round ${d.entry.round.n}`}
              onPointerEnter={() => (setOver(id), onPoint(d.entry.round.id))}
              onPointerLeave={() => (setOver(null), onPoint(null))}
              onClick={() => onOpen(d.entry)}
            >
              <Sign dead={d.died !== null} team={shape} letter={letter(d)} />
            </g>
          );
        })}
      </svg>
      {named && named.where.kind !== 'none' && <Tip at={view.at(named.where.pos)} view={view} {...about(named, several, flat)} />}
    </div>
  );
}

function about(dot: Placed, several: boolean, flat: FlatMap): { title: string; state: string } {
  const { match, round } = dot.entry;
  const { title, state } = describe({ ...dot, hidden: false }, match, round, flat.drawing?.sites);
  const against = match.teams.find((t) => t.id !== dot.player.team)?.name;
  return { title, state: `Round ${round.n}${several ? ` against ${against}, ${day(match.date)}` : ''}. ${state}` };
}
