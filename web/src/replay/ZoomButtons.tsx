interface Props {
  zoomIn: (() => void) | null;
  zoomOut: (() => void) | null;
  whole: (() => void) | null;
}

/** An action that does nothing right now is null. Its button stays, so the keyboard doesn't lose its place. */
export function ZoomButtons({ zoomIn, zoomOut, whole }: Props) {
  return (
    <div className="zoom" role="group" aria-label="Zoom">
      <Press label="Zoom in" act={zoomIn} d="M6 12h12M12 6v12" />
      <Press label="Zoom out" act={zoomOut} d="M6 12h12" />
      <Press label="Show the whole map" act={whole} d="M5 9.5V5h4.5M14.5 5H19v4.5M19 14.5V19h-4.5M9.5 19H5v-4.5" />
    </div>
  );
}

function Press({ label, act, d }: { label: string; act: (() => void) | null; d: string }) {
  return (
    <button type="button" aria-label={label} title={label} aria-disabled={!act} onClick={act ?? undefined}>
      <svg width="20" height="20" viewBox="0 0 24 24" aria-hidden="true">
        <path d={d} />
      </svg>
    </button>
  );
}
