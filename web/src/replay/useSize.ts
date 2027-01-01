import { useLayoutEffect, useRef, useState } from 'react';

/** The size of an element in pixels, also after the window changes. */
export function useSize() {
  const box = useRef<HTMLDivElement>(null);
  const [size, setSize] = useState({ width: 800, height: 600 });
  useLayoutEffect(() => {
    const measure = () => {
      const { clientWidth: width, clientHeight: height } = box.current ?? {};
      if (width && height) setSize({ width, height });
    };
    measure();
    if (!box.current || typeof ResizeObserver === 'undefined') return;
    const watcher = new ResizeObserver(measure);
    watcher.observe(box.current);
    return () => watcher.disconnect();
  }, []);
  return { box, size };
}
