import { useEffect, useState } from 'react';
import { loadPlaybook } from '../data/load';
import type { Lineups, Playbook } from '../data/types';
import type { Played } from '../lineups/asked';
import { type LineupsState, useLineups } from '../lineups/useLineups';

interface Ready {
  step: 'ready';
  lineups: Lineups;
  playbook: Playbook;
  failed: { id: string; why: string }[];
}
type State = Exclude<LineupsState, { step: 'ready' }> | Ready;

/** The lineups and the playbook of the same games. New games are imported with the lineups, so the playbook comes second. */
export function useReport(team: string, games: Played[], canImport: boolean, onImported: () => void): { state: State; /** The last report, to show until the new one is there. */ last: Ready | null; /** Names by game ID, also of games that were left out again. */ players: Record<string, string>; tryAgain: () => void } {
  const { state: first, tryAgain } = useLineups(team, games, canImport, onImported);
  const [found, setFound] = useState<{ lineups: Lineups; playbook: Playbook | null } | null>(null);
  const [last, setLast] = useState<Ready | null>(null);
  const [players, setPlayers] = useState<Record<string, string>>({});
  useEffect(() => {
    if (first.step !== 'ready') return;
    let wanted = true;
    const { lineups, failed } = first;
    loadPlaybook(team, lineups.games).then(
      (playbook) => {
        if (!wanted) return;
        setFound({ lineups, playbook });
        setPlayers((old) => ({ ...old, ...Object.fromEntries(playbook.games.map((g) => [g.id, g.players.map((p) => p.name).join(', ')])) }));
        setLast({ step: 'ready', lineups, playbook, failed });
      },
      () => wanted && setFound({ lineups, playbook: null }),
    );
    return () => {
      wanted = false;
    };
  }, [first, team]);

  if (first.step !== 'ready') return { state: first, last, players, tryAgain };
  if (found?.lineups !== first.lineups) return { state: { step: 'counting' }, last, players, tryAgain };
  if (!found.playbook) return { state: { step: 'failed', problem: 'The plans of these games could not be loaded. Check that CloudVision is still running.' }, last, players, tryAgain };
  return { state: { step: 'ready', lineups: found.lineups, playbook: found.playbook, failed: first.failed }, last, players, tryAgain };
}
