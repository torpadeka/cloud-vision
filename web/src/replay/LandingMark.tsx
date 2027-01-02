import { useId } from 'react';
import type { Estimate } from './landing';
import type { View } from './view';

/** An estimated landing. Its size is in centimeters and it has no outline and no middle, so it stays an area however close the coach looks. In the text color where it belongs to no team. */
export function LandingMark({ estimate: { from, to, radius }, label, team, view }: { estimate: Estimate; label?: string; team: 'one' | 'two' | 'ink'; view: View }) {
  const id = useId();
  const [x, y] = view.at(from);
  const [x2, y2] = view.at(to);
  const length = Math.hypot(x2 - x, y2 - y) / view.scale;
  const turn = (Math.atan2(y2 - y, x2 - x) * 180) / Math.PI;
  const fade = (
    <>
      <stop offset="0" stopOpacity=".55" />
      <stop offset=".5" stopOpacity=".45" />
      <stop offset="1" stopOpacity="0" />
    </>
  );
  const end = `A${radius} ${radius} 0 0 1`;
  return (
    <g className={`landing ${team}`} aria-hidden="true">
      <defs>
        <radialGradient id={`${id}end`} gradientUnits="userSpaceOnUse" cx="0" cy="0" r={radius}>{fade}</radialGradient>
        <linearGradient id={`${id}side`} gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="0" y2={radius} spreadMethod="reflect">{fade}</linearGradient>
      </defs>
      <g transform={`translate(${x.toFixed(1)} ${y.toFixed(1)}) rotate(${turn.toFixed(2)}) scale(${view.scale})`}>
        {length > 0 ? (
          <>
            <path d={`M0 ${radius}${end} 0 ${-radius}Z`} fill={`url(#${id}end)`} />
            <rect y={-radius} width={length} height={2 * radius} fill={`url(#${id}side)`} />
            <path d={`M0 ${-radius}${end} 0 ${radius}Z`} transform={`translate(${length})`} fill={`url(#${id}end)`} />
          </>
        ) : (
          <circle r={radius} fill={`url(#${id}end)`} />
        )}
      </g>
      {label && <text x={Math.min(Math.max((x + x2) / 2, 82), view.width - 82)} y={(y + y2) / 2 + radius * view.scale + 9}>{label}</text>}
    </g>
  );
}
