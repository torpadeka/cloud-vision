import type { Catalog, Status } from '../data/types';

/** Without a server, and with nothing but made-up matches, this is the public demo. Its first screen says that they are all made up, so that has to be true. */
export const isDemo = (catalog: Catalog, status: Status | null) => !status && catalog.series.every((s) => s.madeUp);
