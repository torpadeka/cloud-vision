import { expect, it } from 'vitest';
import { initials } from './initials';

const of = (...names: string[]) => initials(Object.fromEntries(names.map((name) => [name, name])));

it('uses one letter, and two for players who share the first one', () => {
  expect(of('edith', 'evv', 'Jazzyk1ns', 'melya')).toEqual({ edith: 'Ed', evv: 'Ev', Jazzyk1ns: 'J', melya: 'M' });
});

it('never gives two players the same letters', () => {
  for (const names of [['nicky', 'nicky1'], ['ya', 'yay', 'yaya'], ['mimi', 'miyara', 'miNt', 'miauu', 'Morita'], ['amy', 'Akita', 'Adora', 'ary', 'Aria2', 'Anita', 'Anva'], ['x', 'X1', 'xx'], ['1', '22'], ['Camii', 'ChloeZerA', 'CHURRITOS']]) {
    const found = Object.values(of(...names));
    expect(new Set(found).size, `${names}: ${found}`).toBe(names.length);
  }
});
