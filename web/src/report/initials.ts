/**
 * The letter on each player's mark, by player ID. It comes from the name and not from the agent like in the replay,
 * because a player can have another agent in another game. Players who share the first letter get a second one of their
 * own, so "edith" and "evv" become "Ed" and "Ev". Over several games there can be ten players or more.
 */
export function initials(names: Record<string, string>): Record<string, string> {
  const plain = Object.entries(names).map(([id, name]) => ({ id, name, text: name.replace(/\P{L}/gu, '').toLowerCase() || '?' }));
  const found: Record<string, string> = {};
  const taken = new Set<string>();
  // The shortest name has the fewest letters to choose from.
  for (const { id, text } of plain.sort((a, b) => a.text.length - b.text.length || a.name.localeCompare(b.name) || a.id.localeCompare(b.id))) {
    const first = text.charAt(0);
    const alone = plain.filter((p) => p.text.startsWith(first)).length === 1;
    // "nicky" and "nicky1" have the same letters. Then one of them gets any letter that is free.
    const choices = alone ? [first] : [...text.slice(1), ...'xzqjkvwybcdfghlmnprstaeiou'].map((letter) => first + letter);
    const mine = choices.find((c) => !taken.has(c)) ?? first;
    taken.add(mine);
    found[id] = mine.charAt(0).toUpperCase() + mine.slice(1);
  }
  return found;
}
