import type { ReactNode } from 'react';
import { type At, toRounds } from './route';

/** A count that opens the rounds behind it. `rounds` are round IDs of one map, such as "2748743-1:7", also from several matches. */
export function RoundsLink({ rounds, at, children }: { rounds: string[]; /** The moment to open them at, and who to show. */ at?: At; children: ReactNode }) {
  return rounds.length ? <a href={toRounds(rounds, at)}>{children}</a> : <span>{children}</span>;
}
