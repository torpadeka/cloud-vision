import { type ReactNode, useEffect, useMemo, useState } from 'react';
import { abilityOf } from '../data/abilities';
import { loadMap } from '../data/load';
import type { EarlySign, Lineups, PlanRounds, Playbook, PlaybookPlans, Side, Spot } from '../data/types';
import { count, HOW, mapName } from '../data/words';
import { placeOf, whenOf } from '../lineups/words';
import { EARLY, explain } from '../match/Plans';
import { RIOT_NOTICE } from '../replay/MapBack';
import { useFlatMap } from '../replay/useFlatMap';
import { SimilarRounds } from '../similar/SimilarRounds';
import { HowBeaten } from '../tips/HowBeaten';
import { Choice } from '../ui/parts';
import { ON, Open, SIDES } from './open';
import { PlanMap } from './PlanMap';
import '../match/operator.css';
import '../replay/replay.css';

type Plan = PlaybookPlans['plans'][number];

interface Props {
  name: string;
  map: string;
  mapFile: string;
  madeUp: boolean;
  lineups: Lineups;
  playbook: Playbook;
  side: Side;
  chosen: string | undefined;
  /** Show how the chosen plan was beaten right away. */
  withTip?: boolean;
  /** Their latest game on this map, and if other games than the usual ones are chosen. */
  game: string;
  ownChoice: boolean;
  letters: Record<string, string>;
  nameOf: (player: string) => string;
  onChange: (part: { side?: Side; plan?: string }) => void;
}

/** The plans of one side: where they stood on the map, and what followed, next to the same plan of the teams they faced. */
export function Plays({ name, map, mapFile, madeUp, lineups, playbook, side, chosen, withTip, game, ownChoice, letters, nameOf, onChange }: Props) {
  const flat = useFlatMap(mapFile, madeUp);
  const outline = useOutline(mapFile);
  const [all, setAll] = useState(false);
  const group = playbook.plans.groups.find((g) => g.side === side);
  const plan = group?.plans.find((p) => p.name === chosen) ?? group?.plans[0];
  const often = useMemo(() => plan?.spots.filter((s) => s.rounds.length > 1) ?? [], [plan]);
  const once = (plan?.spots.length ?? 0) - often.length;
  // A place they stood in once says little, and with many rounds these hide the others.
  const spots = all || !often.length ? plan?.spots ?? [] : often;
  const unseen = playbook.sides[side].buys.gun.rounds.length - (group?.rounds ?? 0);
  return (
    <>
      <div className="lineup-board scout-board">
        {flat && outline ? <PlanMap map={map} flat={flat} outline={outline} side={side} spots={spots} team={playbook.team} rounds={plan?.rounds.length ?? 0} letters={letters} nameOf={nameOf} /> : <p role="status">Opening the map…</p>}
        <div className="lineup-panel">
          <Choice label="Side" options={SIDES} value={side} onChange={(value) => onChange({ side: value, plan: undefined })} />
          {!plan && <p className="hint">No gun rounds {ON[side]} where all five players were seen.</p>}
          {group && plan && (
            <>
              <div className="scout-plans">
                {group.plans.map((p) => (
                  <button key={p.name} type="button" aria-pressed={p === plan} onClick={() => onChange({ side, plan: p.name })}>
                    <b>{p.name}</b> <span>{p.rounds.length} of {count(group.rounds, 'round')}, won {p.won.length}</span>
                  </button>
                ))}
              </div>
              <p className="hint">
                Where they stood {EARLY} seconds into these gun rounds, or where they died before that. A letter is a player, and the number behind it is how many rounds they were there.
                A number alone is that many players close together. Where players crowd, their marks are moved by up to 4 m.
              </p>
              <ul className="scout-players">
                {[...new Set(plan.spots.map((s) => s.player))].map((p) => <li key={p}><b>{letters[p]}</b> {nameOf(p)}</li>)}
              </ul>
              {!!often.length && once > 0 && (
                <label className="scout-once"><input type="checkbox" checked={all} onChange={() => setAll(!all)} /> Show {count(once, 'place')} where they stood only once</label>
              )}
            </>
          )}
        </div>
      </div>
      {flat?.minimap && (
        <details className="scout-notice">
          <summary>The minimap belongs to Riot Games</summary>
          <p>{RIOT_NOTICE}</p>
        </details>
      )}
      {group && plan && (
        <>
          <OnePlan plan={plan} group={group} name={name} team={playbook.team} map={map}>
            <Signs signs={lineups.plans.groups.find((g) => g.side === side)?.plans.find((p) => p.name === plan.name)?.signs ?? []} lineups={lineups} side={side} nameOf={nameOf} />
            <p><HowBeaten key={plan.name} game={game} team={playbook.team} side={side} buy="gun" plan={plan.name} ownChoice={ownChoice} latest startOpen={withTip && plan.name === chosen} onDone={withTip ? () => onChange({}) : undefined} /><SimilarRounds asked={{ of: 'plan', team: playbook.team, side, plan: plan.name, games: playbook.games.map((g) => g.id) }} /></p>
          </OnePlan>
          <AllPlans group={group} team={playbook.team} name={name} />
          <div className="scout-notes">
            {unseen > 0 && <p className="hint">{count(unseen, 'gun round is', 'gun rounds are')} not in here, because not all five players were seen.</p>}
            <p className="hint">{explain(map, lineups.plans.sites, 'in these games')}</p>
          </div>
        </>
      )}
    </>
  );
}

/** Where the floor is. From the map file, because most real maps have only Riot's minimap to look at. Null while it loads. */
function useOutline(mapFile: string): Spot[][] | null {
  const [found, setFound] = useState<{ mapFile: string; outline: Spot[][] } | null>(null);
  useEffect(() => {
    let wanted = true;
    const show = (outline: Spot[][]) => wanted && setFound({ mapFile, outline });
    // Without it, marks still move apart, but nothing says where the walls are.
    loadMap(mapFile).then((map) => show(map.outline), () => show([]));
    return () => {
      wanted = false;
    };
  }, [mapFile]);
  return found?.mapFile === mapFile ? found.outline : null;
}

/** What followed one plan, next to the same plan of the teams they faced. */
function OnePlan({ plan, group, name, team, map, children }: { plan: Plan; group: PlaybookPlans; name: string; team: string; map: string; children: ReactNode }) {
  const sites = [...new Set([...plan.plants, ...plan.faced.plants].map((p) => p.site))].sort();
  const both = [{ of: plan as PlanRounds, total: group.rounds, who: { kind: 'team' as const, id: team }, whose: name }, { of: plan.faced, total: group.facedRounds, who: undefined, whose: 'the teams they faced' }];
  const planted = (of: PlanRounds) => of.plants.reduce((sum, p) => sum + p.rounds.length, 0);
  return (
    <section aria-labelledby="one-plan">
      <h2 id="one-plan">{plan.name}</h2>
      {plan.rounds.length < 3 && <p className="hint">They did this only once or twice.</p>}
      <div className="scroll">
        <table className="scout-plan" aria-labelledby="one-plan">
          <thead>
            <tr><th scope="col">Gun rounds on {mapName(map)}</th><th scope="col">{name}</th><th scope="col">Teams they faced</th></tr>
          </thead>
          <tbody>
            <tr>
              <th scope="row">Did this</th>
              {both.map(({ of, total, who, whose }) => <td key={whose}><Open ids={of.rounds} t={EARLY} who={who}>{of.rounds.length} of {count(total, 'round')}</Open></td>)}
            </tr>
            <tr>
              <th scope="row">Won</th>
              {both.map(({ of, who, whose }) => <td key={whose}>{of.rounds.length ? <Open ids={of.won} t={EARLY} who={who}>{of.won.length} of {of.rounds.length}</Open> : <None />}</td>)}
            </tr>
            {sites.map((site) => (
              <tr key={site}>
                <th scope="row">{group.side === 'attack' ? `Planted on ${site}` : `The attackers planted on ${site}`}</th>
                {both.map(({ of, who, whose }) => {
                  const plant = of.plants.find((p) => p.site === site);
                  if (!of.rounds.length) return <td key={whose}><None /></td>;
                  return <td key={whose}><Open ids={plant?.rounds ?? []} t={EARLY} who={who}>{plant?.rounds.length ?? 0} of {of.rounds.length}</Open>{plant && <small>{plantedAt(plant)}</small>}</td>;
                })}
              </tr>
            ))}
            <tr>
              <th scope="row">No plant</th>
              {both.map(({ of, who, whose }) => <td key={whose}>{of.rounds.length ? <Open ids={of.noPlant} t={EARLY} who={who}>{of.noPlant.length} of {of.rounds.length}</Open> : <None />}</td>)}
            </tr>
            {both.some(({ of }) => of.siteUnknown.length) && (
              <tr>
                <th scope="row">Planted, site not recorded</th>
                {both.map(({ of, who, whose }) => <td key={whose}>{of.rounds.length ? <Open ids={of.siteUnknown} t={EARLY} who={who}>{of.siteUnknown.length} of {of.rounds.length}</Open> : <None />}</td>)}
              </tr>
            )}
            {plan.elsewhere && (
              <tr>
                <th scope="row">Planted on another site than {plan.name.slice(-1)}</th>
                {both.map(({ of, who, whose }) => <td key={whose}>{planted(of) ? <Open ids={of.elsewhere ?? []} t={EARLY} who={who}>{of.elsewhere?.length ?? 0} of {count(planted(of), 'plant')}</Open> : <None />}</td>)}
              </tr>
            )}
          </tbody>
        </table>
      </div>
      <p className="scout-lost">
        {plan.lost.length ? 'How they lost: ' : 'They lost none of these rounds.'}
        {plan.lost.map(({ reason, rounds }, i) => (
          <span key={reason}>{i > 0 && ', '}{HOW[reason].toLowerCase()} in <Open ids={rounds} t={EARLY} who={{ kind: 'team', id: team }}>{count(rounds.length, 'round')}</Open></span>
        ))}
        {!!plan.lost.length && '.'}
      </p>
      {children}
    </section>
  );
}

const None = () => <span className="hint">None to count</span>;

/** The middle of all times, so at least half of them came no later. */
const plantedAt = ({ rounds, t }: { rounds: string[]; t: number }) => (rounds.length === 1 ? `${Math.round(t)} s into the round` : `half of them within ${Math.ceil(t)} s`);

function Signs({ signs, lineups, side, nameOf }: { signs: EarlySign[]; lineups: Lineups; side: Side; nameOf: (player: string) => string }) {
  const who = { kind: 'team' as const, id: lineups.team };
  return (
    <>
      <h3>Early signs</h3>
      {!signs.length && <p className="hint">No lineup came before this plan often enough: at least 4 times, and in at least 60% of its rounds.</p>}
      <ul className="plain">
        {signs.map((sign) => {
          const spot = lineups.abilities.find((a) => a.side === side && a.player === sign.player && a.agent === sign.agent && a.ability === sign.ability)?.spots[sign.spot - 1];
          if (!spot) return null;
          return (
            <li key={`${sign.player} ${sign.agent} ${sign.ability} ${sign.spot}`}>
              {nameOf(sign.player)} used {abilityOf(sign.ability).name} ({placeOf(spot).replace(/^A place/, 'a place')}) in <Open ids={sign.rounds} t={EARLY} who={who}>{count(sign.rounds.length, 'gun round')}</Open>, and they played this plan in{' '}
              <Open ids={sign.followed} t={EARLY} who={who}>{sign.followed.length} of them</Open>.{' '}
              <span className="hint">
                Usually {whenOf(spot.t).replace(/^As/, 'as')}.
                {!!sign.late.length && ` In ${sign.late.length} of the ${sign.rounds.length} it came after ${EARLY} seconds, too late to be a warning.`}
              </span>
            </li>
          );
        })}
      </ul>
    </>
  );
}

function AllPlans({ group, team, name }: { group: PlaybookPlans; team: string; name: string }) {
  const who = { kind: 'team' as const, id: team };
  return (
    <section>
      <h2 id="all-plans">All plans {ON[group.side]}</h2>
      <div className="scroll">
        <table aria-labelledby="all-plans">
          <thead>
            <tr><th scope="col">Plan in gun rounds</th><th scope="col">{name}</th><th scope="col">Won</th><th scope="col">Teams they faced</th><th scope="col">Won</th></tr>
          </thead>
          <tbody>
            {group.plans.map((p) => (
              <tr key={p.name}>
                <th scope="row">{p.name}</th>
                <td><Open ids={p.rounds} t={EARLY} who={who}>{p.rounds.length} of {count(group.rounds, 'round')}</Open>{p.rounds.length < 3 && <small>only once or twice</small>}</td>
                <td><Open ids={p.won} t={EARLY} who={who}>{p.won.length}</Open></td>
                <td><Open ids={p.faced.rounds} t={EARLY}>{p.faced.rounds.length} of {count(group.facedRounds, 'round')}</Open></td>
                <td><Open ids={p.faced.won} t={EARLY}>{p.faced.won.length}</Open></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}
