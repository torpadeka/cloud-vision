/**
 * A list of rounds is a list of round IDs, such as "2748743-1:7" for round 7 of that game. Facts and
 * reports use the same IDs. In the address, the rounds of one game share its ID: "2748743-1:2,7;2748743-2:3".
 */
export const roundId = (match: string, n: number) => `${match}:${n}`;

export function splitId(id: string): { match: string; n: number } {
  const at = id.lastIndexOf(':');
  return { match: id.slice(0, at), n: Number(id.slice(at + 1)) };
}

/** Games stay in the order they come in. Inside a game, the rounds are in order. */
export function writeList(ids: string[]): string {
  const games = new Map<string, Set<number>>();
  for (const { match, n } of ids.map(splitId)) games.set(match, (games.get(match) ?? new Set()).add(n));
  return [...games].map(([match, rounds]) => `${encodeURIComponent(match)}:${[...rounds].sort((a, b) => a - b).join(',')}`).join(';');
}

/** What can't be read is left out, because links get cut and mistyped. */
export function readList(text: string): string[] {
  const ids = text.split(';').flatMap((part) => {
    const [, match, rounds] = /^([^:]+):(\d+(?:,\d+)*),?$/.exec(part) ?? [];
    if (!match || !rounds) return [];
    try {
      const game = decodeURIComponent(match);
      return rounds.split(',').map((n) => roundId(game, Number(n)));
    } catch {
      return [];
    }
  });
  return [...new Set(ids)];
}
