import type { Round, SiteChances } from '../data/types';
import { type Pointed, type Reading, readableAt, STEP, STEPS } from './readable';
import './siteMeter.css';
import { useSiteChances } from './useSiteChances';

interface Props {
  matchId: string;
  round: Round;
  time: number;
}

/** Which site the attackers' positions point to, if they plant. */
export function SiteMeter({ matchId, round, time }: Props) {
  const chances = useSiteChances(matchId);
  const reading = chances && readableAt(chances, round, time);
  if (!chances || !reading) return null;
  const live = reading.kind === 'unsure' || reading.kind === 'named' ? reading : null;
  const { weak } = chances.test;
  return (
    <div className="meter" role="group" aria-label="Site meter">
      {/* The line stays when it is empty, so that nothing below it moves at the plant. */}
      <p className="if">{(live || reading.kind === 'waiting') && 'If they plant'}</p>
      <p className="verdict">{verdict(reading)}</p>
      <p className="when-said">{about(reading)}</p>
      <ol className="steps" aria-label="Every 5 seconds">
        {Array.from({ length: STEPS }, (_, k) => {
          const site = reading.said[k];
          // A step that is still to come holds nothing, so it can't give anything away.
          if (site === undefined) return <li key={k} className="later" aria-hidden="true" />;
          return (
            <li key={k} className={`${site === null ? 'open' : 'sure'}${live && k === reading.said.length - 1 ? ' current' : ''}`}>
              <span aria-hidden="true">{site}</span>
              <span className="spoken">
                {k * STEP} s: {site ?? "can't tell"}
              </span>
            </li>
          );
        })}
      </ol>
      <p className="scale" aria-hidden="true">
        <span>0 s</span>
        <span>30 s</span>
        <span>60 s</span>
      </p>
      {live && (
        <ul className="sites" aria-label="Chance for each site">
          {chances.sites.map((site, n) => (
            <li key={site} className={live.kind === 'named' && live.site === site ? 'named' : ''}>
              <span>{site}</span>
              <i aria-hidden="true">
                <b style={{ width: `${live.percents[n]}%` }} />
              </i>
              <span>{live.percents[n]}%</span>
            </li>
          ))}
        </ul>
      )}
      <p className="weak">
        Misses {weak.site} most: found {count(weak.found)} of {count(weak.planted)} plants there
      </p>
      <HowGood chances={chances} />
    </div>
  );
}

function verdict(reading: Reading): string {
  switch (reading.kind) {
    case 'waiting':
      return 'Not started';
    case 'unsure':
      return "Can't tell yet";
    case 'named':
      return `Looks like ${reading.site}`;
    case 'planted':
      return reading.real ? `Planted on ${reading.real.site}` : 'Planted';
    case 'decided':
      return 'The round ended before a plant';
  }
}

/** The line under the verdict: which moment it belongs to, or what came before the plant. */
function about(reading: Reading): string {
  switch (reading.kind) {
    case 'waiting':
      return 'Starts when the barriers drop';
    case 'unsure':
    case 'named':
      return reading.at ? `After ${reading.at} s` : 'As the barriers drop';
    case 'planted':
      return reading.real ? before(reading.real.pointed, reading.real.site) : '';
    case 'decided':
      return '';
  }
}

function before(pointed: Pointed, site: string): string {
  switch (pointed.kind) {
    case 'since':
      return `It pointed to ${site} from ${pointed.at} s on`;
    case 'elsewhere':
      return `It pointed to ${pointed.site} before that`;
    case 'lost':
      return `It pointed to ${site} at ${pointed.at} s, then couldn't tell`;
    case 'never':
      return `It never pointed to ${site}`;
  }
}

const count = (n: number) => n.toLocaleString('en-US');
const outOf = (n: number, all: number) => `${count(n)} of ${count(all)}${all ? ` (${Math.round((n / all) * 100)}%)` : ''}`;

function HowGood({ chances }: { chances: SiteChances }) {
  const { rounds, right, counting, sure, sureRight } = chances.test;
  return (
    <details>
      <summary>How good is this?</summary>
      <p>At 20 s it was right in {outOf(right, rounds)} rounds.</p>
      <p>Counting players near each site was right in {outOf(counting, rounds)}.</p>
      <p>When it named a site, it was right in {outOf(sureRight, sure)}.</p>
      <p>It was built from {count(chances.learned)} rounds on this map. For this match, it used only rounds from other matches.</p>
    </details>
  );
}
