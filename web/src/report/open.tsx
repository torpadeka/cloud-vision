import type { ReactNode } from 'react';
import type { Side } from '../data/types';
import { splitRound } from '../lineups/LineupsPage';
import type { Selection } from '../replay/selection';
import { toRound, toRounds } from '../ui/route';

/** One round in the replay, or several together, at the same moment. */
export function openIds(ids: string[], t = 0, selected: Selection | null = null): string {
  if (ids.length !== 1) return toRounds(ids, t, selected);
  const { game, n } = splitRound(ids[0]!);
  return toRound(game, n, { t, selected });
}

/** A count that opens its rounds. There is nothing to open for none. */
export const Open = ({ ids, t, who, children, label }: { ids: string[]; t?: number; who?: Selection; children: ReactNode; /** For screen readers, where the text needs its row. */ label?: string }) =>
  ids.length ? <a href={openIds(ids, t, who)} aria-label={label}>{children}</a> : <>{children}</>;

export const ON: Record<Side, string> = { attack: 'on attack', defense: 'on defense' };
export const SIDES = [{ value: 'attack' as const, label: 'On attack' }, { value: 'defense' as const, label: 'On defense' }];
