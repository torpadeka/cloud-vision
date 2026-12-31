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
      {team === 'one' ? <circle r="13" /> : <rect x="-12.5" y="-12.5" width="25" height="25" rx="5" />}
      <image href={iconPath(ability)} x="-9" y="-9" width="18" height="18" />
    </g>
  );
}
