import { useMemo } from 'react';
import type { Catalog, Playbook } from '../data/types';
import { count, day, mapName } from '../data/words';
import { gamesOf, type Played, usualGames, writeAsked as writeLineups } from '../lineups/asked';
import { Games } from '../lineups/LineupsPage';
import { choices } from '../matches/filter';
import { Choice, MadeUpLabel, Message, ProgressBar } from '../ui/parts';
import { replaceAddress, toLineups, toMatch, toScouting } from '../ui/route';
import { type Asked, mapLabel, mapsOf, readAsked, writeAsked } from './asked';
import { Habits } from './Habits';
import { initials } from './initials';
import { SIDES } from './open';
import { PlayerPlan } from './PlayerPlan';
import { Plays } from './Plays';
import { useReport } from './useReport';
import './report.css';

interface Props {
  /** What is chosen, see `readAsked`. */
  query: string;
  catalog: Catalog;
  canImport: boolean;
  onImported: () => void;
}

/** A report about any team on any map: what they did in the chosen games, never what they will do. */
export function ReportPage({ query, catalog, canImport, onImported }: Props) {
  const asked = useMemo(() => readAsked(query), [query]);
  // A link can open a tip. After any choice on the page, nobody asked for it anymore.
  const change = (part: Partial<Asked>) => replaceAddress(toScouting(writeAsked({ ...asked, tip: undefined, ...part })));
  const teams = useMemo(() => [{ label: 'Teams', teams: choices(catalog, false).teams }, { label: 'Made-up teams', teams: choices(catalog, true).teams }].filter((g) => g.teams.length), [catalog]);
  const maps = useMemo(() => (asked.team ? mapsOf(catalog, asked.team, canImport) : []), [catalog, asked.team, canImport]);
  const team = asked.team && teams.some((g) => g.teams.some((t) => t.id === asked.team)) ? asked.team : undefined;
  const name = team ? catalog.teams[team]?.name ?? catalog.series.flatMap((s) => s.teams).find((t) => t.id === team)?.name ?? team : '';
  const mapFile = asked.map ?? maps[0]?.mapFile;
  const known = maps.find((m) => m.mapFile === mapFile);
  const map = known?.map ?? catalog.series.flatMap((s) => s.games).find((g) => g.mapFile === mapFile)?.map ?? mapFile ?? '';
  const madeUp = catalog.series.some((s) => s.madeUp && s.teams.some((t) => t.id === team));
  return (
    <div className="lineups report">
      <header>
        <div>
          <h1>{team ? `${name}${map && ` on ${mapName(map)}`}` : 'Scout an opponent'}</h1>
          {madeUp && <MadeUpLabel />}
        </div>
      </header>
      {/* The menus stay when the team or the map changes, so the keyboard doesn't lose its place. */}
      <div className="report-body">
        <div className="filters report-setup">
          <label>
            Team
            {/* Another team has other games and plans. */}
            <select value={team ?? ''} onChange={(e) => replaceAddress(toScouting(writeAsked({ team: e.target.value, map: asked.map, side: asked.side, view: asked.view })))}>
              {!team && <option value="">Choose a team</option>}
              {teams.length === 1 ? teams[0]!.teams.map(option) : teams.map((g) => <optgroup key={g.label} label={g.label}>{g.teams.map(option)}</optgroup>)}
            </select>
          </label>
          {team && mapFile && (
            <label>
              Map
              <select value={mapFile} onChange={(e) => change({ map: e.target.value, games: undefined, plan: undefined })}>
                {!known && <option value={mapFile}>{mapLabel(mapFile, map)}, no games</option>}
                {maps.map((m) => <option key={m.mapFile} value={m.mapFile}>{mapLabel(m.mapFile, m.map)}, {count(m.games, 'game')}</option>)}
              </select>
            </label>
          )}
        </div>
        {!team && <Message title="Choose a team to scout">{asked.team ? 'The team in this link is not in the match list. ' : ''}The report shows what they did over several games on one map: their plans, lineups, utility and Operator.</Message>}
        {team && !known && (
          <Message title={`No games of ${name}${map && ` on ${mapName(map)}`}`} action={maps[0] && <button type="button" className="go" onClick={() => change({ map: maps[0]!.mapFile, games: undefined, plan: undefined })}>Open {mapLabel(maps[0].mapFile, maps[0].map)}</button>}>
            {maps.length ? 'Open a map they played.' : 'None of their games can be opened here.'}
          </Message>
        )}
        {team && known && <Opened key={`${team} ${known.mapFile}`} {...{ team, name, map, madeUp, asked, catalog, canImport, onImported, onChange: change }} mapFile={known.mapFile} />}
      </div>
    </div>
  );
}

const VIEWS = [{ value: 'report' as const, label: 'Report' }, { value: 'plan' as const, label: 'Player plan' }];
const option = ({ id, label }: { id: string; label: string }) => <option key={id} value={id}>{label}</option>;

interface OpenedProps extends Omit<Props, 'query'> {
  team: string;
  name: string;
  map: string;
  mapFile: string;
  madeUp: boolean;
  asked: Asked;
  onChange: (part: Partial<Asked>) => void;
}

function Opened({ team, name, map, mapFile, madeUp, asked, catalog, canImport, onImported, onChange }: OpenedProps) {
  const all = useMemo(() => gamesOf(catalog, team, mapFile, canImport), [catalog, team, mapFile, canImport]);
  const usual = useMemo(() => usualGames(all, all[0]?.game.id ?? ''), [all]);
  const chosen = all.filter((played) => (asked.games ?? usual).includes(played.game.id));
  const { state, last, players, tryAgain } = useReport(team, chosen, canImport, onImported);
  const enough = chosen.length >= 2;
  const shown = state.step === 'ready' ? state : state.step === 'counting' ? last : null;
  const side = asked.side ?? 'attack';
  const games = <Games all={all} chosen={chosen} usual={usual} team={team} players={players} onChoose={(ids) => onChange({ games: ids })} />;
  if (!enough) {
    return (
      <>
        {games}
        <Message
          title="A report needs at least 2 games"
          action={all.length >= 2 ? <button type="button" className="go" onClick={() => onChange({ games: undefined })}>Use {count(usual.length, 'game')}</button> : all[0] && <a className="go" href={toMatch(all[0].game.id)}>Open that match</a>}
        >
          {all.length >= 2 ? 'Choose more games to see what the team repeats.' : `${name} has only one game on ${mapName(map)} here.`}
        </Message>
      </>
    );
  }
  return (
    <>
      {games}
      <div>
        {state.step === 'counting' && !shown && <p role="status" className="hint">Reading {count(chosen.length, 'game')}…</p>}
        {state.step === 'importing' && (
          <Message title={`Reading ${count(state.games, 'game')} for the first time`}>
            <p>Next time they open right away.</p>
            <ProgressBar share={state.progress} label="Importing the games" />
          </Message>
        )}
        {state.step === 'failed' && <Message title="The report could not be opened" action={<button type="button" className="go" onClick={tryAgain}>Try again</button>}>{state.problem}</Message>}
        {shown && (
          <div aria-busy={shown !== state}>
            <Counted playbook={shown.playbook} chosen={chosen} />
            {!!shown.failed.length && (
              <p className="note" role="status">
                {count(shown.failed.length, 'game')} could not be read, so the counts use the other {shown.playbook.games.length}. {shown.failed[0]?.why}{' '}
                <button type="button" className="link" onClick={tryAgain}>Try again</button>
              </p>
            )}
            <Choice label="View" options={VIEWS} value={asked.view ?? 'report'} onChange={(view) => onChange({ view: view === 'plan' ? view : undefined })} />
            {asked.view === 'plan'
              ? <PlayerPlan {...{ team, name, map, mapFile, madeUp, chosen, canImport }} games={shown.lineups.games} />
              : <Report {...{ name, map, mapFile, madeUp, side, asked, onChange, all, chosen }} newest={(asked.games ? all.find(({ game }) => game.ready) : all[0])?.game.id ?? chosen[0]!.game.id} playbook={shown.playbook} lineups={shown.lineups} />}
          </div>
        )}
      </div>
    </>
  );
}

/** What the report stands on, and who played in it. */
function Counted({ playbook, chosen }: { playbook: Playbook; chosen: Played[] }) {
  const { attack, defense } = playbook.sides;
  const counted = chosen.filter(({ game }) => playbook.games.some((g) => g.id === game.id));
  const [newest, oldest] = [counted[0], counted[counted.length - 1]];
  const played = new Map<string, { name: string; games: number }>();
  // The latest game comes last, so its names win.
  for (const { players } of playbook.games) for (const { id, name } of players) played.set(id, { name, games: (played.get(id)?.games ?? 0) + 1 });
  const five = [...played.values()].sort((a, b) => b.games - a.games);
  const total = playbook.games.length;
  return (
    <div className="scout-counted">
      <p>
        <b>{count(attack.rounds.length + defense.rounds.length, 'round')} from {count(total, 'game')}</b>: {defense.rounds.length} on defense and {attack.rounds.length} on attack
        {newest && oldest && `, played from ${day(oldest.series.date)} to ${day(newest.series.date)}`}.
      </p>
      <p className="hint">
        {five.every((p) => p.games === total)
          ? `${five.map((p) => p.name).join(', ')} played in all of them.`
          : `They didn't play with the same five every time: ${five.map((p) => `${p.name} ${p.games} of ${total}`).join(', ')}.`}
      </p>
    </div>
  );
}

interface ReportProps extends Pick<OpenedProps, 'name' | 'map' | 'mapFile' | 'madeUp' | 'asked' | 'onChange'> {
  side: 'attack' | 'defense';
  playbook: Playbook;
  lineups: Parameters<typeof Habits>[0]['lineups'];
  all: Played[];
  chosen: Played[];
  /** Their latest game on this map that was read, chosen or not. */
  newest: string;
}

function Report({ playbook, lineups, side, asked, all, chosen, newest, onChange, ...rest }: ReportProps) {
  // The latest name of a player counts.
  const names = useMemo(() => Object.fromEntries(playbook.games.flatMap((g) => g.players.map((p) => [p.id, p.name]))) as Record<string, string>, [playbook]);
  const signs = useMemo(() => initials(names), [names]);
  const nameOf = (player: string) => names[player] ?? 'Someone';
  const latest = playbook.games[playbook.games.length - 1]!.id;
  const games = asked.games && chosen.map(({ game }) => game.id);
  const toLineup = (open?: string, spot?: number) => toLineups(chosen[0]?.game.id ?? latest, writeLineups({ team: playbook.team, side, open, spot, games }));
  const { why } = playbook.plans;
  return (
    <>
      {why ? (
        <>
          <Choice label="Side" options={SIDES} value={side} onChange={(value) => onChange({ side: value })} />
          <p className="note">{why} The report has everything else: rounds, what changed, lineups, utility and the Operator.</p>
        </>
      ) : (
        <Plays {...rest} {...{ playbook, lineups, side, nameOf, onChange }} letters={signs} chosen={asked.plan} withTip={asked.tip} game={newest} ownChoice={!!asked.games} />
      )}
      <Habits {...{ playbook, lineups, side, all, nameOf, toLineup }} />
      <p className="hint scout-end">This report says what they did in these games, not what they will do next.</p>
    </>
  );
}
