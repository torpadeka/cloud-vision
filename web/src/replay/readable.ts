import type { Round, SiteChances } from '../data/types';

/** Seconds between two values. */
export const STEP = 5;
/** Values from 0 to 60 seconds. */
export const STEPS = 13;
/** Percent from which a site is named. */
export const SURE = 70;

/** How the values before the plant stood to the site they planted on. */
export type Pointed =
  /** Named it from this second to the last value. */
  | { kind: 'since'; at: number }
  /** The last value named another site. */
  | { kind: 'elsewhere'; site: string }
  /** Named it last at this second, then couldn't tell. */
  | { kind: 'lost'; at: number }
  | { kind: 'never' };

/** What the meter says at one moment. `said` holds only the values up to that moment: the site each one named, or null. */
export type Reading = { said: (string | null)[] } & (
  | { kind: 'waiting' }
  | { kind: 'unsure'; at: number; percents: number[] }
  | { kind: 'named'; at: number; percents: number[]; site: string }
  | { kind: 'planted'; real: { site: string; pointed: Pointed } | null }
  /** The round is decided and nothing is planted, at least not yet. */
  | { kind: 'decided' }
);

/** Null if the round has no values. */
export function readableAt(chances: SiteChances, round: Round, time: number): Reading | null {
  const values = chances.rounds[round.n];
  if (!values?.length) return null;
  const real = chances.planted[round.n] ?? null;
  const name = (percents: number[]) => chances.sites[percents.findIndex((p) => p >= SURE)] ?? null;
  const shown = time < 0 ? [] : values.slice(0, Math.floor(time / STEP) + 1);
  const said = shown.map(name);

  if (round.plant && time >= round.plant.t) return { said, kind: 'planted', real: real === null ? null : { site: real, pointed: pointedTo(said, real) } };
  // Attackers who have already won may still plant after this.
  if (time >= round.decided) return { said, kind: 'decided' };
  const percents = shown.at(-1);
  if (!percents) return { said, kind: 'waiting' };
  const at = (shown.length - 1) * STEP;
  const site = name(percents);
  return site === null ? { said, kind: 'unsure', at, percents } : { said, kind: 'named', at, percents, site };
}

function pointedTo(said: (string | null)[], site: string): Pointed {
  const last = said.at(-1);
  if (last === site) return { kind: 'since', at: (said.findLastIndex((s) => s !== site) + 1) * STEP };
  if (last) return { kind: 'elsewhere', site: last };
  const k = said.lastIndexOf(site);
  return k < 0 ? { kind: 'never' } : { kind: 'lost', at: k * STEP };
}
