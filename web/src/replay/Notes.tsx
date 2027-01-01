import type { ReactNode } from 'react';
import type { Icons } from './AbilityIcon';
import type { FlatMap } from './useFlatMap';

/** Riot's own words, with our name in them. */
const NOTICE =
  "CloudVision isn't endorsed by Riot Games and doesn't reflect the views or opinions of Riot Games or anyone officially involved in producing or managing Riot Games properties. " +
  'Riot Games, and all associated properties are trademarks or registered trademarks of Riot Games, Inc.';

interface Props {
  map: string;
  flat: FlatMap | null;
  /** Leave out where no icons are shown. */
  icons?: Icons;
  /** Without the server, nobody can build a map. */
  canBuild: boolean;
  children?: ReactNode;
}

/** What the coach should know about the picture, and whose pictures they are. */
export function Notes({ map, flat, icons, canBuild, children }: Props) {
  const pictures = flat?.minimap ? (icons?.size ? 'minimap and the ability icons belong' : 'minimap belongs') : icons?.size ? 'ability icons belong' : null;
  return (
    <div className="notes">
      {children}
      <p>Faded: last seen more than 5 s ago.</p>
      {flat && !flat.drawing && !flat.minimap && (
        <p>
          There is no picture of this map yet.{canBuild && <> To make one, run <code>uv run cloudvision build-map {map}</code></>}
        </p>
      )}
      <p>
        Match data by GRID.{pictures && ` The ${pictures} to Riot Games.`} This project is not endorsed by Riot Games.
      </p>
      {pictures && (
        <details>
          <summary>Riot's notice</summary>
          <p>{NOTICE}</p>
        </details>
      )}
    </div>
  );
}
