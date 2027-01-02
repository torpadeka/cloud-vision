import type { Spot } from '../data/types';
import type { View } from './view';

/** An exact landing: a crisp ring with a dot, the same size at any zoom, so it never reads as an estimated area. */
export function ConfirmedMark({ at, team, view, label = 'Confirmed' }: { at: Spot; team: 'one' | 'two'; view: View; label?: string }) {
  const [x, y] = view.at(at);
  return (
    <g className={`confirmed ${team}`} transform={`translate(${x.toFixed(1)} ${y.toFixed(1)})`} aria-hidden="true">
      <circle className="halo" r="9" />
      <circle className="ring" r="9" />
      <circle className="dot" r="3" />
      <text y="20">{label}</text>
    </g>
  );
}
