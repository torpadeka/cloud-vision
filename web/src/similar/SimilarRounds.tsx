import { useState } from 'react';
import { loadSimilar, loadSimilarPlans } from '../data/load';
import type { NearRound, Side, Similar, SimilarTest } from '../data/types';
import { agentName, count, day } from '../data/words';
import { splitRound } from '../lineups/LineupsPage';
import { EARLY } from '../match/Plans';
import { useCounts } from '../match/useCounts';
import type { Selection } from '../replay/selection';
import { Panel } from '../ui/Panel';
import { toRound, toRounds, writeList } from '../ui/route';
import '../tips/beaten.css';

export type Asked =
  | { of: 'plan'; team: string; side: Side; plan: string; /** The plan was read from these. */ games: string[] }
  | { of: 'round'; match: string; round: string; team: string; name: string };

/** A button, and the panel with the rounds in which other teams stood in nearly the same places. */
export function SimilarRounds({ asked, onOpen }: { asked: Asked; onOpen?: () => void }) {
  const [open, setOpen] = useState(false);
  // The replay has little room, and a second line would push players out of view.
  const text = asked.of === 'plan' ? 'Find similar rounds of other teams' : 'Find similar rounds';
  return (
    <>
      <button
        type="button" className="link similar-rounds" aria-haspopup="dialog"
        aria-label={`${text}: ${asked.of === 'plan' ? asked.plan : `this round, ${asked.name}`}`}
        onClick={() => {
          onOpen?.();
          setOpen(true);
        }}
      >
        {text}
      </button>
      {open && <Rounds asked={asked} onClose={() => setOpen(false)} />}
    </>
  );
}

/** Takes what was asked as text, so that it names one load. */
async function find(key: string) {
  const asked = JSON.parse(key) as Asked;
  if (asked.of === 'plan') {
    const { why, test, plans } = await loadSimilarPlans(asked.team, asked.games);
    return { why, test, similar: plans.find((p) => p.side === asked.side && p.plan === asked.plan) };
  }
  const { why, test, rounds } = await loadSimilar(asked.match);
  return { why, test, similar: rounds.find((r) => r.team === asked.team && r.from === asked.round) };
}

function Rounds({ asked, onClose }: { asked: Asked; onClose: () => void }) {
  const found = useCounts(JSON.stringify(asked), find);
  return (
    <Panel title={asked.of === 'plan' ? `Rounds like "${asked.plan}"` : 'Rounds like this one'} onClose={onClose}>
      {found === undefined && <p role="status">Looking through the rounds. The first time on a map this can take a few seconds.</p>}
      {found === null && <p role="status">The rounds could not be loaded. Check that CloudVision is still running.</p>}
      {found && (found.why ? <p>{found.why}</p> : found.similar ? <Found similar={found.similar} test={found.test} asked={asked} /> : <p>{NOTHING[asked.of]}</p>)}
    </Panel>
  );
}

const NOTHING: Record<Asked['of'], string> = {
  plan: 'There is no round of this plan to compare in these games.',
  round: "This round can't be compared. It has to be a gun round in which all five players were seen.",
};

function Found({ similar, test, asked }: { similar: Similar & { side: Side }; test: SimilarTest | null; asked: Asked }) {
  const { from, closest, closestLost, teams, usual, lost, won, side } = similar;
  const shown = [...lost, ...won].map((near) => near.round);
  return (
    <>
      {asked.of === 'plan' && (
        <p>
          Compared with their most typical round of this plan: <a href={toRoundAt(from, { kind: 'team', id: asked.team })}>Round {splitRound(from).n}</a>.
        </p>
      )}
      {closest ? (
        <>
          <p>
            <b>Lost {closestLost} of the {count(closest, 'closest round')}, by {count(teams, 'team')}.</b>{' '}
            {!!usual.rounds && `Usually, teams lose ${percent(usual.lost, usual.rounds)} of gun rounds on ${side} on this map (${usual.lost.toLocaleString('en-US')} of ${usual.rounds.toLocaleString('en-US')}).`}
          </p>
          <List kind="lost" rounds={lost} list={shown} />
          <List kind="won" rounds={won} list={shown} />
          {!!shown.length && (
            <p className="similar-all">
              <a href={toRounds([from, ...shown], EARLY)}>
                {shown.length === 1 ? 'Open it together with the round it is compared to' : `Open all ${shown.length} together with the round they are compared to`}
              </a>
            </p>
          )}
        </>
      ) : <p>There are no rounds of other teams on this map to compare with.</p>}
      <p className="hint">
        This compares where the five players stood {EARLY} seconds into a round, or where they died before that. Every game with this team is left out, and only gun rounds count.
        It shows what others did and doesn't predict anything.
      </p>
      {test && !!test.rounds && (
        <p className="hint">
          On this map, the 15 closest attack rounds agreed on the plant site {percent(test.agree, test.rounds)} of the time. Always naming {test.site} would be right {percent(test.base, test.rounds)} of the time.
          {side === 'defense' && ' Only attack rounds were tested.'}
        </p>
      )}
    </>
  );
}

function List({ kind, rounds, list }: { kind: 'lost' | 'won'; rounds: NearRound[]; list: string[] }) {
  return (
    <section>
      <h3>{rounds.length > 1 ? `The ${rounds.length} closest ${kind} rounds` : rounds.length ? `The closest ${kind} round` : `Closest ${kind} rounds`}</h3>
      {!rounds.length && <p className="hint">There is no {kind} round to show.</p>}
      <ul className="beaten-rounds">
        {rounds.map(({ round, apart, date, teams }) => (
          <li key={round}>
            <a href={toRoundAt(round, teams[0] && { kind: 'team', id: teams[0].id }, list)}>Round {splitRound(round).n}</a>{' '}
            <span>on {day(date)}, {teams.map((t) => t.name).join(' against ')}</span>
            <small>{apart.toFixed(1)} m apart per player on average</small>
            {teams.map((t) => <small key={t.id}>{t.name}: {t.agents.map(agentName).join(', ')}</small>)}
          </li>
        ))}
      </ul>
    </section>
  );
}

const percent = (part: number, of: number) => `${Math.round((100 * part) / of)}%`;

/** At the moment the places were compared. With a list, the next round is the next one of it. */
function toRoundAt(id: string, selected: Selection | undefined, list: string[] = []): string {
  const { game, n } = splitRound(id);
  return toRound(game, n, { t: EARLY, selected, list: list.length > 1 ? writeList(list) : undefined });
}
