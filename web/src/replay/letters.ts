import type { Player } from '../data/types';

/**
 * The letter on each player's mark, by player ID. It is the first letter of the agent. If two agents
 * of a team share it, a second letter tells them apart: Sova and Sage become "So" and "Sa".
 */
export function letters(players: Player[]): Record<string, string> {
  const found: Record<string, string> = {};
  const plain = (p: Player) => p.agent.replace(/[^a-z]/gi, '');
  for (const player of players) {
    const agent = plain(player);
    const same = players.filter((p) => p.team === player.team && plain(p)[0] === agent[0]).map(plain);
    const at = [...agent].findIndex((_, i) => i > 0 && new Set(same.map((a) => a[i])).size === same.length);
    found[player.id] = (agent.charAt(0) || '?').toUpperCase() + (same.length > 1 && at > 0 ? agent[at] : '');
  }
  return found;
}
