import { abilityOf } from '../data/abilities';
import type { Cast, Landing, Landings, Match, Round, Spot } from '../data/types';
import { day } from '../data/words';
import { onMap } from './where';

/** Until the labels are loaded, or without them, a throw has the label of its ability. That never claims more than they do. */
export const landingOf = (found: Landings | null | undefined, round: Round, cast: Cast): Landing =>
  found?.rounds[round.n]?.[cast.id] ?? { label: abilityOf(cast.ability).landing };

const WORDS: Record<Landing['label'], { label: string; why: string }> = {
  confirmed: { label: 'Confirmed', why: 'Marked by hand' },
  estimated_area: { label: 'Estimated area', why: 'It hurt someone here.' },
  estimated_line: { label: 'Estimated line', why: 'It follows the aim.' },
  near_player: { label: 'Near the player', why: 'It is placed close to where they stand.' },
  unknown: { label: 'Not known yet', why: 'The data does not record where it landed.' },
  not_possible: { label: 'Not possible to know', why: 'It is placed on a map screen or from far away.' },
  not_tracked: { label: 'Not tracked', why: 'The spot and the aim matter more than a landing.' },
};

export function tellLanding(landing: Landing, players: Match['players'] = []): { label: string; why: string } {
  const words = WORDS[landing.label];
  if (landing.label === 'confirmed') {
    const hurt = (landing.hurt ?? []).map((h) => `${players.find((p) => p.id === h.player)?.name ?? 'someone'} for ${Math.round(h.amount)}`);
    // The note comes last, so a card that has no room for all of it still tells the damage.
    const why = [`${words.why} on ${day(landing.date)}.`, hurt.length ? `It hurt ${LIST.format(hurt)}.` : '', landing.note];
    return { ...words, why: why.filter(Boolean).join(' ') };
  }
  if (landing.label === 'estimated_area') return { ...words, label: `${words.label}, ${landing.radius / 50} m wide` };
  if (landing.label === 'unknown' && landing.hurtNobody) return { ...words, why: 'No damage was recorded for it. It may have been destroyed, avoided or never used.' };
  return words;
}

const LIST = new Intl.ListFormat('en-GB');

/** An area with soft edges around a spot, or along a line between two. In centimeters, so it grows with the map. */
export interface Estimate {
  from: Spot;
  to: Spot;
  radius: number;
}

const NEAR = 500;
const LINE = { length: 4000, radius: 150 };

/** The exact point of a confirmed landing, which is drawn as a point and never as an area. */
export const confirmedAt = (landing: Landing): Spot | null => (landing.label === 'confirmed' ? landing.at : null);

/** All that may be drawn of an estimated landing. Null if that is nothing. */
export function estimateOf(cast: Cast, landing: Landing): Estimate | null {
  switch (landing.label) {
    case 'estimated_area':
      return { from: landing.at, to: landing.at, radius: landing.radius };
    case 'near_player': {
      const spot = spotOf(cast);
      return spot && { from: spot, to: spot, radius: NEAR };
    }
    case 'estimated_line': {
      const spot = spotOf(cast);
      const length = cast.view && Math.hypot(cast.view[0], cast.view[1]);
      if (!spot || !cast.view || !length) return null;
      const far = LINE.length / length;
      return { from: spot, to: [spot[0] + cast.view[0] * far, spot[1] + cast.view[1] * far], radius: LINE.radius };
    }
    case 'confirmed':
    case 'unknown':
    case 'not_possible':
    case 'not_tracked':
      return null;
  }
}

function spotOf({ pos }: Cast): Spot | null {
  const spot: Spot | null = pos && [pos[0], pos[1]];
  return spot && onMap(spot) ? spot : null;
}
