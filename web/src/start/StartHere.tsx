import type { ReactNode } from 'react';
import { loadStart } from '../data/load';
import type { Catalog, Start } from '../data/types';
import { count, mapName } from '../data/words';
import { useCounts } from '../match/useCounts';
import { writeAsked } from '../report/asked';
import { toMatch, toRound, toScouting } from '../ui/route';
import { VIDEO } from './video';
import './start.css';

const load = () => loadStart();

/** The first screen of the public demo: what this is, and four things to try. Every link opens at its moment. */
export function StartHere({ catalog, video = VIDEO }: { catalog: Catalog; video?: string }) {
  const start = useCounts('start', load);
  return (
    <div className="start">
      <h1>Start here</h1>
      <p className="start-what">CloudVision helps VALORANT coaches review a match and prepare for the next opponent. It shows what a team did, how often, and the rounds to watch for it.</p>
      <p className="note">
        <b>All matches here are made up.</b> Teams, players and rounds are invented, because the real match data may not be published.{' '}
        {video ? <a href={video} target="_blank" rel="noreferrer">Watch the video with real matches</a> : 'A video with real matches follows.'}
      </p>
      {start && <Links start={start} catalog={catalog} />}
    </div>
  );
}

function Links({ start: { round, throw: thrown, summary, tip }, catalog }: { start: Start; catalog: Catalog }) {
  const steps: { title: string; href: string; text: ReactNode }[] = [];
  if (round) steps.push({ title: 'Watch a round', href: toRound(round.match, round.n, { t: round.t }), text: `The round with the biggest swing: ${round.text} The chance comes from ${count(round.learned, 'round')} of other matches.` });
  if (thrown) {
    steps.push({
      title: 'Open a throw in 3D', href: toRound(thrown.match, thrown.n, { t: thrown.t, cast: thrown.cast }),
      text: `${thrown.ability} by ${thrown.player}, which hurt ${count(thrown.hurt, 'opponent')}. Stand where they stood and look along their aim.`,
    });
  }
  if (summary) {
    const series = catalog.series.find((s) => s.games.some((g) => g.id === summary.match));
    steps.push({ title: 'Read a match summary', href: toMatch(summary.match), text: `${series ? `${series.teams.map((t) => t.name).join(' against ')}: ` : ''}rounds to watch, players, economy, plans and utility.` });
  }
  if (tip) {
    steps.push({
      title: 'See how a plan was beaten', href: toScouting(writeAsked({ team: tip.team, map: tip.map, side: tip.side, plan: tip.plan, tip: true })),
      text: `${tip.name} played "${tip.plan}" on ${mapName(tip.map)} and lost ${tip.beaten} of ${count(tip.beaten + tip.worked, 'gun round')} with it. See what the other teams did, and what to test in practice.`,
    });
  }
  return (
    <ol className="start-steps" aria-label="Four things to try">
      {steps.map(({ title, href, text }, i) => (
        <li key={title}>
          <a href={href}>
            <span aria-hidden="true">{i + 1}</span>
            <b>{title}</b>
            <small>{text}</small>
          </a>
        </li>
      ))}
    </ol>
  );
}
