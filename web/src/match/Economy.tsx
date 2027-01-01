import { type CSSProperties, useState } from 'react';
import type { Match, Round } from '../data/types';
import { BUY } from '../data/words';
import { Sign } from '../replay/Teams';
import { Choice } from '../ui/parts';
import { toRound } from '../ui/route';
import { openAll } from './names';
import { NEW_HALF } from './RoundStrip';
import './economy.css';

/** From this loadout on, a round counts as a gun round. The importer uses the same number. */
const GUN = 10_000;
/** Pixels from no money to the top of the chart. */
const HEIGHT = 200;
/** A tip is wider than this many rounds, so in a short overtime it opens to the left. */
const SHORT = 8;

type View = 'loadout' | 'money' | 'both';
const VIEWS = [
  { value: 'loadout' as const, label: 'Loadout' },
  { value: 'money' as const, label: 'Money left' },
  { value: 'both' as const, label: 'Both together' },
];
const ABOUT: Record<View, string> = {
  loadout: 'What each team carried when the barriers dropped. From 10,000, the dashed line, it counts as a gun round.',
  money: 'What each team had left when the barriers dropped.',
  both: 'What each team carried and what it had left, added up.',
};

const shown = (n: number) => n.toLocaleString('en-US');
const shapeOf = (n: number) => (n ? 'two' : 'one');

/** What both teams had in every round, and how the rounds went for each kind of buy. */
export function Economy({ match, order }: { match: Match; order: string[] }) {
  const [view, setView] = useState<View>('loadout');
  const teams = order.flatMap((id) => match.teams.find((t) => t.id === id) ?? []);
  const valueOf = (round: Round, team: string) => {
    const { loadout = 0, money = 0 } = round.teams[team] ?? {};
    return (view === 'money' ? 0 : loadout) + (view === 'loadout' ? 0 : money);
  };
  const values = match.rounds.flatMap((r) => teams.map((t) => valueOf(r, t.id)));
  const top = Math.ceil(Math.max(GUN, ...values) / 5000) * 5000;
  const step = top > 40_000 ? 20_000 : 10_000;
  const ticks = Array.from({ length: Math.floor(top / step) + 1 }, (_, i) => i * step);
  const y = (value: number) => Math.round(HEIGHT * 10 * (1 - value / top)) / 10;

  // Money starts over at halftime and in overtime, so no line runs across.
  const halves: Round[][] = [];
  for (const round of match.rounds) {
    if (!halves.length || NEW_HALF.includes(round.n)) halves.push([]);
    halves.at(-1)?.push(round);
  }
  return (
    <section>
      <div className="section-head">
        <h2>Economy</h2>
        <Choice label="What to show" options={VIEWS} value={view} onChange={setView} />
      </div>
      <p className="hint">{ABOUT[view]}</p>
      <p className="economy-teams">
        {teams.map((t, n) => (
          <span key={t.id}>
            <Sign shape={shapeOf(n)} />
            {t.name} <span className="hint">{shown(Math.round(match.rounds.reduce((sum, r) => sum + valueOf(r, t.id), 0) / match.rounds.length))} on average</span>
          </span>
        ))}
      </p>
      <div className="economy">
        {halves.map((rounds, part) => (
          <div key={rounds[0]?.n} className="half" style={{ flexGrow: rounds.length }}>
            <div className="axis" aria-hidden="true">
              {ticks.map((tick) => (
                <span key={tick} style={{ top: y(tick) }}>
                  {tick ? `${tick / 1000}k` : 0}
                </span>
              ))}
              <span style={{ top: HEIGHT + 36 }}>Won by</span>
            </div>
            <div className={`plot${part && rounds.length < SHORT ? ' short' : ''}`} style={{ gridTemplateColumns: `repeat(${rounds.length}, minmax(0, 1fr))` }}>
              <svg viewBox={`0 0 ${rounds.length} ${HEIGHT}`} height={HEIGHT} preserveAspectRatio="none" aria-hidden="true">
                {ticks.map((tick) => (
                  <path key={tick} className={view === 'loadout' && tick === GUN ? 'gun' : 'tick'} d={`M0 ${y(tick)}H${rounds.length}`} />
                ))}
                {teams.map((t, n) => (
                  <path key={t.id} className={shapeOf(n)} d={`M${rounds.map((r, i) => `${i + 0.5} ${y(valueOf(r, t.id))}`).join('L')}`} />
                ))}
              </svg>
              {rounds.map((round, i) => {
                const middle = `${((i + 0.5) / rounds.length) * 100}%`;
                return (
                  <a key={round.n} href={toRound(match.id, round.n)} aria-label={tell(round, teams)}>
                    {teams.map((t, n) => (
                      <span key={t.id} className="mark" style={{ left: middle, top: y(valueOf(round, t.id)) }}>
                        <Sign shape={shapeOf(n)} />
                      </span>
                    ))}
                    <span>{round.n}</span>
                    <Sign shape={shapeOf(teams.findIndex((t) => t.id === round.winner))} />
                    <Tip round={round} teams={teams} style={{ '--at': middle } as CSSProperties} />
                  </a>
                );
              })}
            </div>
          </div>
        ))}
      </div>
      <Buys match={match} teams={teams} />
    </section>
  );
}

type Teams = Match['teams'];
const nameIn = (teams: Teams, id: string) => teams.find((t) => t.id === id)?.name ?? 'Nobody';

const tell = (round: Round, teams: Teams) =>
  [`Round ${round.n}. ${nameIn(teams, round.winner)} won.`, ...teams.map((t) => {
    const has = round.teams[t.id];
    return has ? `${t.name}: ${BUY[has.buy].toLowerCase()}, loadout ${shown(has.loadout)}, ${shown(has.money)} left.` : '';
  })].join(' ');

/** Shows with the pointer or the keyboard. The link's own text says the same. */
function Tip({ round, teams, style }: { round: Round; teams: Teams; style: CSSProperties }) {
  return (
    <span className="tip-box" style={style} aria-hidden="true">
      <b>
        Round {round.n}: {nameIn(teams, round.winner)} won
      </b>
      <span />
      <span>Loadout</span>
      <span>Left</span>
      {teams.map((t, n) => {
        const has = round.teams[t.id];
        return has && [
          <span key="buy"><Sign shape={shapeOf(n)} /> {BUY[has.buy]}</span>,
          <span key="loadout">{shown(has.loadout)}</span>,
          <span key="money">{shown(has.money)}</span>,
        ];
      })}
    </span>
  );
}

function Buys({ match, teams }: { match: Match; teams: Teams }) {
  const [one, two] = teams;
  if (!one || !two) return null;
  const bought = (buys: string) => match.rounds.filter((r) => `${r.teams[one.id]?.buy} ${r.teams[two.id]?.buy}` === buys);
  const rows: [string, Round[]][] = [
    ['Both had a gun round', bought('gun gun')],
    [`Only ${one.name} had a gun round`, bought('gun low')],
    [`Only ${two.name} had a gun round`, bought('low gun')],
    ['Both bought low', bought('low low')],
    ['Pistol rounds', bought('pistol pistol')],
  ];
  const open = (rounds: Round[]) => (rounds.length ? <a href={openAll(match, rounds.map((r) => r.n))}>{rounds.length}</a> : 0);
  return (
    <div className="scroll">
      <table className="economy-buys">
        <thead>
          <tr>
            <th scope="col">What they bought</th>
            <th scope="col">Rounds</th>
            <th scope="col">{one.name} won</th>
            <th scope="col">{two.name} won</th>
          </tr>
        </thead>
        <tbody>
          {rows.map(([name, rounds]) => (
            <tr key={name}>
              <th scope="row">{name}</th>
              <td>{open(rounds)}</td>
              {[one, two].map((t) => (
                <td key={t.id}>{open(rounds.filter((r) => r.winner === t.id))}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
