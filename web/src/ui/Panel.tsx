import { type KeyboardEvent, type MouseEvent, type ReactNode, useEffect, useId, useRef } from 'react';
import { createPortal } from 'react-dom';
import '../tips/beaten.css';

/** A panel over the page, closed with its button, with Escape, by a click beside it, or by following a link. */
export function Panel({ title, onClose, children }: { title: string; onClose: (followedLink: boolean) => void; children: ReactNode }) {
  const box = useRef<HTMLDialogElement>(null);
  const heading = useId();
  const followed = useRef(false);
  // The browser keeps the keyboard inside, closes it with Escape, and goes back to the button afterwards.
  useEffect(() => box.current?.showModal(), []);
  return createPortal(
    <dialog
      ref={box} className="beaten" aria-labelledby={heading} onClose={() => onClose(followed.current)}
      // The replay behind it listens to the same keys.
      onKeyDown={(e: KeyboardEvent) => e.stopPropagation()}
      onClick={(e: MouseEvent) => {
        // The dialog itself is only hit beside its content. A link leads away from it.
        followed.current = e.target instanceof Element && !!e.target.closest('a');
        if (e.target === box.current || followed.current) box.current?.close();
      }}
    >
      <div>
        <header>
          <h2 id={heading}>{title}</h2>
          <button type="button" onClick={() => box.current?.close()}>Close</button>
        </header>
        {children}
      </div>
    </dialog>,
    document.body,
  );
}
