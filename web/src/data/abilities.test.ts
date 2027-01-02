import { describe, expect, it } from 'vitest';
import { SHAPES } from '../replay/CastMark';
import list from '../../../src/cloudvision/abilities.json';
import { abilityOf, toolName } from './abilities';

describe('abilities', () => {
  it('have their name, agent and type', () => {
    expect(abilityOf('toxic-screen')).toEqual({ name: 'Toxic Screen', agent: 'viper', type: 'wall', landing: 'estimated_line' });
    expect(abilityOf('zero-point').name).toBe('ZERO/point');
  });

  it('get a readable name and the type "other" when they are new', () => {
    expect(abilityOf('moon-beam')).toEqual({ name: 'Moon Beam', agent: null, type: 'other', landing: 'unknown' });
    expect(abilityOf('constructor').name).toBe('Constructor');
    expect(abilityOf(null)).toEqual({ name: 'Unknown ability', agent: null, type: 'other', landing: 'unknown' });
  });

  it('are named with their agent when they killed someone', () => {
    expect(['blade-storm', 'overdrive', 'vandal'].map(toolName)).toEqual(['Blade Storm (Jett)', 'Overdrive (Neon)', 'Vandal']);
  });

  it('have one shape of our own per type', () => {
    const types = [...new Set(Object.values(list).map((a) => a.type))].sort();
    expect(types).toEqual(Object.keys(SHAPES).sort());
    expect(new Set(Object.values(SHAPES)).size).toBe(types.length);
  });
});
