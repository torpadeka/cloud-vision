// @vitest-environment jsdom
import { cleanup, render, screen } from '@testing-library/react';
import { afterEach, expect, it } from 'vitest';
import { match, round } from '../testing';
import { RoundStrip } from './RoundStrip';

afterEach(cleanup);
const won = (winners: string) => match({ rounds: [...winners].map((winner, i) => round(i + 1, { winner })) });

it('shows who was ahead after every round, with the score at the largest lead of each team', () => {
  render(<RoundStrip match={won('1122222')} order={['1', '2']} lead />);
  const links = screen.getAllByRole('link');
  const bar = (n: number) => links[n - 1]?.querySelector<HTMLElement>('.lead b');
  // Two up and three down make five levels.
  expect([bar(1)?.className, bar(1)?.style.top, bar(1)?.style.height]).toEqual(['one', '20%', '20%']);
  expect([bar(2)?.style.top, bar(2)?.style.height]).toEqual(['0%', '40%']);
  expect(bar(4), 'nobody is ahead at 2:2').toBeNull();
  expect([bar(7)?.className, bar(7)?.style.top, bar(7)?.style.height]).toEqual(['two', '40%', '60%']);
  expect([...document.querySelectorAll('.lead em')].map((e) => e.textContent)).toEqual(['2:0', '2:5']);
  expect(links[6]?.getAttribute('aria-label')).toMatch(/ 2:5 after it\.$/);
});

it('names a lead that was reached twice only once', () => {
  render(<RoundStrip match={won('1212')} order={['1', '2']} lead />);
  expect([...document.querySelectorAll('.lead em')].map((e) => e.textContent)).toEqual(['1:0']);
});

it('stays as it was in the replay', () => {
  render(<RoundStrip match={won('12')} order={['1', '2']} />);
  expect(document.querySelector('.lead')).toBeNull();
  expect(screen.getAllByRole('link')[0]?.getAttribute('aria-label')).not.toMatch(/after it/);
});
