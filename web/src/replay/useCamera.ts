import { type KeyboardEvent as Key, type MouseEvent, type PointerEvent, type RefObject, useCallback, useEffect, useMemo, useRef, useState } from 'react';
import type { Spot } from '../data/types';
import { type Bounds, type Camera, fit, MAX_ZOOM, moved, showing, type View, zoomed } from './view';

/** One press of a button or a key. */
const STEP = 1.6;
/** Pixels that the arrow keys move the map. */
const PAN = 80;
/** Pixels. A hand that shakes while it clicks does not drag the map. */
const SLACK = 4;

type Point = [left: number, top: number];
const ARROWS: Record<string, Point> = { ArrowLeft: [PAN, 0], ArrowRight: [-PAN, 0], ArrowUp: [0, PAN], ArrowDown: [0, -PAN] };

const middle = (points: Point[]): Point => [points.reduce((sum, p) => sum + p[0], 0) / points.length, points.reduce((sum, p) => sum + p[1], 0) / points.length];
const apart = ([a, b]: Point[]) => (a && b ? Math.hypot(a[0] - b[0], a[1] - b[1]) : 0);

/** The part of the map that is shown, and every way to change it: wheel, pinch, drag, keys and buttons. */
export function useCamera(box: RefObject<HTMLDivElement | null>, bounds: Bounds, { width, height }: { width: number; height: number }) {
  const [camera, setCamera] = useState<Camera | null>(null);
  const view = useMemo(() => fit(bounds, width, height, camera), [bounds, width, height, camera]);
  // Several changes can come before the next picture, so each starts from the one before it.
  const change = useCallback((next: (view: View) => Camera | null) => setCamera((now) => next(fit(bounds, width, height, now))), [bounds, width, height]);

  const zoomIn = useCallback(() => change((v) => zoomed(v, STEP)), [change]);
  const zoomOut = useCallback(() => change((v) => zoomed(v, 1 / STEP)), [change]);
  const whole = useCallback(() => setCamera(null), []);
  const reveal = useCallback((spots: Spot[]) => change((v) => showing(v, spots)), [change]);

  useEffect(() => {
    const stage = box.current;
    if (!stage) return;
    const wheel = (e: WheelEvent) => {
      // Where the page itself scrolls, the wheel keeps doing that. A pinch on a trackpad arrives with Ctrl.
      const page = document.documentElement;
      if (!e.ctrlKey && page.scrollHeight > page.clientHeight + 1) return;
      e.preventDefault();
      const pixels = e.deltaMode ? e.deltaY * 16 : e.deltaY;
      const { left, top } = stage.getBoundingClientRect();
      change((v) => zoomed(v, Math.exp(-pixels * (e.ctrlKey ? 0.01 : 0.002)), [e.clientX - left, e.clientY - top]));
    };
    // React's own listener can't stop the page from zooming too.
    stage.addEventListener('wheel', wheel, { passive: false });
    return () => stage.removeEventListener('wheel', wheel);
  }, [box, change]);

  useEffect(() => {
    const press = (e: KeyboardEvent) => {
      if (e.defaultPrevented || e.ctrlKey || e.metaKey || e.altKey) return;
      if (e.target instanceof Element && e.target.closest('input:not([type=range]), select, textarea')) return;
      // With two maps on a page, the keys belong to the one with the focus, or else to the first.
      const map = (e.target instanceof Element && e.target.closest('.stage')) || document.querySelector('.stage');
      if (map !== box.current) return;
      if (e.key === '+' || e.key === '=') zoomIn();
      else if (e.key === '-') zoomOut();
      else if (e.key === '0') whole();
      else return;
      e.preventDefault();
    };
    window.addEventListener('keydown', press);
    return () => window.removeEventListener('keydown', press);
  }, [box, zoomIn, zoomOut, whole]);

  const fingers = useRef(new Map<number, Point>());
  const from = useRef<Point>([0, 0]);
  const dragged = useRef(false);
  const [dragging, setDragging] = useState(false);

  const lift = (e: PointerEvent) => {
    fingers.current.delete(e.pointerId);
    if (!fingers.current.size) setDragging(false);
  };
  const handlers = {
    onPointerDown(e: PointerEvent) {
      if (!fingers.current.size) {
        from.current = [e.clientX, e.clientY];
        dragged.current = false;
      }
      if (e.button !== 0 || (e.target instanceof Element && e.target.closest('button'))) return;
      fingers.current.set(e.pointerId, [e.clientX, e.clientY]);
    },
    onPointerMove(e: PointerEvent) {
      const { current: down } = fingers;
      if (!down.has(e.pointerId)) return;
      const before = [...down.values()];
      if (before.length === 1 && !dragged.current) {
        if (view.zoom === 1 || Math.hypot(e.clientX - from.current[0], e.clientY - from.current[1]) < SLACK) return;
      }
      if (!dragged.current) {
        dragged.current = true;
        setDragging(true);
      }
      // Keeps the drag going outside the map. Not earlier, because then no mark would get its click.
      e.currentTarget.setPointerCapture?.(e.pointerId);
      down.set(e.pointerId, [e.clientX, e.clientY]);
      const after = [...down.values()];
      const [was, is] = [middle(before), middle(after)];
      const grown = apart(before) ? apart(after) / apart(before) : 1;
      const { left, top } = e.currentTarget.getBoundingClientRect();
      change((v) => {
        const camera = moved(v, is[0] - was[0], is[1] - was[1]);
        return grown === 1 ? camera : zoomed(fit(bounds, width, height, camera), grown, [is[0] - left, is[1] - top]);
      });
    },
    onPointerUp: lift,
    onPointerCancel: lift,
    /** The click at the end of a drag was not meant for the mark under it. */
    onClickCapture(e: MouseEvent) {
      if (dragged.current && e.detail > 0) e.stopPropagation();
      dragged.current = false;
    },
    /** Only the keyboard focuses the map. After a click, the arrow keys still move the time. */
    onMouseDown: (e: MouseEvent) => e.preventDefault(),
    onKeyDown(e: Key) {
      const way = ARROWS[e.key];
      if (!way || e.target !== e.currentTarget || view.zoom === 1 || e.shiftKey || e.ctrlKey || e.metaKey || e.altKey) return;
      e.preventDefault();
      change((v) => moved(v, ...way));
    },
  };
  return { view, dragging, handlers, reveal, zoomIn: view.zoom < MAX_ZOOM ? zoomIn : null, zoomOut: view.zoom > 1 ? zoomOut : null, whole: view.zoom > 1 ? whole : null };
}
