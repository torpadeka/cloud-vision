import { useEffect, useState } from 'react';
import { iconPath, loadIconNames } from '../data/load';

/** IDs of the abilities with a picture on this computer. Without any, our own signs stand alone. */
export type Icons = ReadonlySet<string>;

const NONE: Icons = new Set();

export function useIcons(): Icons {
  const [icons, setIcons] = useState(NONE);
  useEffect(() => {
    let wanted = true;
    loadIconNames().then((names) => wanted && setIcons(new Set(names)), () => {});
    return () => {
      wanted = false;
    };
  }, []);
  return icons;
}

/** Riot's icon on a dark badge in the team's shape, around zero. The icons are white. */
export function Badge({ ability, team }: { ability: string; team: 'one' | 'two' }) {
  return (
    <g className={`badge ${team}`}>
      {team === 'one' ? <circle r="10" /> : <rect x="-9.5" y="-9.5" width="19" height="19" rx="4" />}
      <image href={iconPath(ability)} x="-7" y="-7" width="14" height="14" />
    </g>
  );
}
