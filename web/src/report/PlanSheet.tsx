import { useEffect, useLayoutEffect, useRef } from 'react';
import { createPortal } from 'react-dom';
import type { PlanLine } from '../data/types';
import { NOTICE } from '../ui/notice';

export interface SheetPart {
  heading: string;
  /** Said if the lines are a draft that the coach has not accepted. */
  mark: string | null;
  lines: PlanLine[];
  our: string;
}

interface Props {
  title: string;
  stands: string;
  madeUp: boolean;
  /** False until everything on the page is loaded. */
  ready: boolean;
  parts: SheetPart[];
  empty: string;
  onTooLong: (tooLong: boolean) => void;
}

/** In points. Smaller text is hard to read on paper. */
const SIZES = [12, 11.5, 11, 10.5, 10, 9.5, 9];

/** Shrink the text until the page is enough. If it never is, let it run onto a second page, so nothing is cut off. */
function fit(sheet: HTMLElement): boolean {
  delete sheet.dataset.long;
  for (const size of SIZES) {
    sheet.style.fontSize = `${size}pt`;
    if (sheet.scrollHeight <= sheet.clientHeight) return false;
  }
  sheet.dataset.long = '';
  return true;
}

/** The printed page. It is the only thing that prints, and never shows on the screen. */
export function PlanSheet({ title, stands, madeUp, ready, parts, empty, onTooLong }: Props) {
  const sheet = useRef<HTMLElement>(null);
  const check = () => sheet.current && onTooLong(fit(sheet.current));
  useLayoutEffect(() => void check());
  useEffect(() => {
    // The app's font is wider or narrower than the one shown until it has loaded.
    void document.fonts?.ready.then(check);
    window.addEventListener('beforeprint', check);
    return () => window.removeEventListener('beforeprint', check);
  }, []);
  return createPortal(
    <article className="plan-sheet" aria-hidden ref={sheet}>
      <h1>{title}</h1>
      <p className="sheet-kind">Player plan</p>
      {madeUp && <p>Made-up match</p>}
      <p>{stands}</p>
      {!ready && <p>The plan is not loaded. Go back to the page, then print it again.</p>}
      {ready && parts.map(({ heading, mark, lines, our }) => (
        <section key={heading}>
          <h2>{heading}</h2>
          {mark && <p className="sheet-mark">{mark}</p>}
          {!lines.length && <p>{empty}</p>}
          <ul>
            {lines.map((line, i) => <li key={i}><b>{line.label}:</b> {line.text}</li>)}
          </ul>
          {our && (
            <div className="sheet-ours">
              <h3>Our plan</h3>
              <p>{our}</p>
            </div>
          )}
        </section>
      ))}
      <footer>
        <p>Seconds count from the moment the barriers drop. These are counts from past games, not a forecast.</p>
        <p>Match data is provided by GRID. {NOTICE}</p>
      </footer>
    </article>,
    document.body,
  );
}
