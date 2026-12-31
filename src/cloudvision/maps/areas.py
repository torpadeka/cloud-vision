"""Plant sites, the part of a map that belongs to each site, and walking distance."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import shapely
from scipy import ndimage
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components, dijkstra
from scipy.spatial import cKDTree
from shapely import MultiPolygon

from .positions import Round
from .shape import CELL, LOOSE, Shape
from .versions import map_of

BETWEEN = "between"
"""A place that says nothing about which site a team goes to."""

SITES: dict[str, dict[str, tuple[int, int]]] = {
    # GRID records plants but not the letter of the site. These are the letters, by GRID's x and y in meters.
    "abyss": {"A": (47, -4), "B": (-55, -10)},
    "ascent": {"A": (55, -68), "B": (-39, -72)},
    "bind": {"A": (105, 18), "B": (111, -49)},
    "breeze": {"A": (50, 66), "B": (74, -48)},
    "corrode": {"A": (39, -24), "B": (-37, -16)},
    "foundry": {"A": (24, -30), "B": (24, 31)},
    "fracture": {"A": (81, 36), "B": (81, -53)},
    "haven": {"A": (64, -93), "B": (17, -91), "C": (-25, -92)},
    "icebox": {"A": (-73, 34), "B": (13, 12)},
    "lotus": {"A": (76, 60), "B": (66, 5), "C": (63, -49)},
    "pearl": {"A": (74, 45), "B": (65, -42)},
    "split": {"A": (73, -71), "B": (-23, -69)},
    "summit": {"A": (75, 111), "B": (88, 16)},
    "sunset": {"A": (24, 36), "B": (9, -46)},
}
SAME_SITE = 10e2
"""cm. Plants closer than this to each other are on one site. Different sites are at least 40 m apart."""
SMALLEST_SITE = 0.08
"""Share of all plants. Fewer are recording errors."""
LABEL_REACH = 25e2

LIFT = 1.15
"""An attacker's spot belongs to a site if players there plant at it this much more often than usual."""
SMOOTH = 4
"""Squares. A spot also learns from the 2 m around it."""
CLOSER = 5.0
"""Meters. A defender belongs to a site that is at least this much closer on foot than the next one."""
CLIMB = 120
"""cm. Players can't jump up more than about this."""


@dataclass(frozen=True)
class Site:
    name: str
    pos: tuple[float, float]


def find_sites(map_name: str, rounds: list[Round]) -> list[Site]:
    """Group the plants of all rounds, and give each group its letter."""
    plants = np.array([r.plant for r in rounds if r.plant], float).reshape(-1, 2)
    if len(plants) < 3:
        return []
    group = _group(plants)
    sizes = np.bincount(group)
    known = SITES.get(map_of(map_name), {})
    sites = []
    for number, g in enumerate(np.argsort(-sizes, kind="stable").tolist(), 1):
        if sizes[g] < max(3, SMALLEST_SITE * len(plants)):
            continue
        middle = np.median(plants[group == g], axis=0)
        far = {name: float(np.hypot(*(np.array(at) * 100 - middle))) for name, at in known.items()}
        name = min(far, key=far.get) if far and min(far.values()) <= LABEL_REACH else f"Site {number}"
        sites.append(Site(name, (float(middle[0]), float(middle[1]))))
    return sorted(sites, key=lambda s: s.name)


def _group(plants: np.ndarray) -> np.ndarray:
    pairs = cKDTree(plants).query_pairs(SAME_SITE, output_type="ndarray")
    graph = coo_matrix((np.ones(len(pairs)), tuple(pairs.T)), shape=(len(plants), len(plants)))
    return connected_components(graph, directed=False)[1]


def site_of(sites: list[Site], plant: tuple[float, float] | None) -> str | None:
    """The site a spike was planted on."""
    if not plant or not sites:
        return None
    return min(sites, key=lambda s: np.hypot(s.pos[0] - plant[0], s.pos[1] - plant[1])).name


def haven(x: float, y: float) -> str:
    """The hand-drawn parts of Haven from the prototype. The first match counts."""
    right, down = (y * 0.000075 + 1.09345) * 1000, (x * -0.000075 + 0.642728) * 1000
    if 273 <= right <= 474 and 423 <= down <= 575:
        return "B"
    if (down > 575 and right <= 551) or down > 673:
        return "C"
    if (
        (right > 425 and down < 340)
        or (right >= 213 and down < 290)
        or (446 <= right <= 585 and down < 423)
        or (585 <= right <= 795 and down < 470 and not (right < 725 and down > 427))
    ):
        return "A"
    return "Mid" if 475 <= right <= 800 else "other"


class Ground:
    """The floor as a net of squares that can be walked. Used for every distance on foot."""

    def __init__(self, shape: Shape):
        self.shape = shape
        rows, cols = shape.floor.shape
        a, b = np.mgrid[:rows, :cols]
        self._x, self._y = shape.origin[0] + (a + 0.5) * CELL, shape.origin[1] + (b + 0.5) * CELL
        shapely.prepare(shape.outline)
        self.open = ~np.isnan(shape.floor) & shapely.contains_xy(shape.outline, self._x, self._y)
        self._net = self._links(shape.outline)
        far, nearest = ndimage.distance_transform_edt(~self.open, return_indices=True)
        self._nearest = nearest

    def _links(self, edge: MultiPolygon) -> coo_matrix:
        """Meters between neighboring squares. A wall between them breaks the link, a high step up makes it costly."""
        ids = np.arange(self.open.size).reshape(self.open.shape)
        starts, ends, costs = [], [], []
        for da, db, meters in ((1, 0, 0.5), (0, 1, 0.5), (1, 1, 0.7071), (1, -1, 0.7071)):
            one = np.s_[: ids.shape[0] - da, max(0, -db) : ids.shape[1] - max(0, db)]
            two = np.s_[da:, max(0, db) : ids.shape[1] - max(0, -db)]
            both = self.open[one] & self.open[two]
            lines = shapely.linestrings(np.stack([
                np.column_stack([self._x[one][both], self._y[one][both]]),
                np.column_stack([self._x[two][both], self._y[two][both]]),
            ], axis=1))
            free = shapely.contains(edge, lines)
            p, q = ids[one][both][free], ids[two][both][free]
            rise = (self.shape.floor[two] - self.shape.floor[one])[both][free]
            loose = ((self.shape.guessed[one] > LOOSE) | (self.shape.guessed[two] > LOOSE))[both][free]
            for s, e, up in ((p, q, rise), (q, p, -rise)):
                starts.append(s)
                ends.append(e)
                costs.append(np.where((up > CLIMB) & ~loose, meters + 20.0, meters))
        size = self.open.size
        return coo_matrix((np.concatenate(costs), (np.concatenate(starts), np.concatenate(ends))), shape=(size, size)).tocsr()

    def square(self, x: float, y: float) -> tuple[int, int]:
        """The closest square that can be walked on."""
        i, j = self.shape.square(x, y)
        i, j = min(max(i, 0), self.open.shape[0] - 1), min(max(j, 0), self.open.shape[1] - 1)
        return int(self._nearest[0][i, j]), int(self._nearest[1][i, j])

    def to(self, x: float, y: float) -> np.ndarray:
        """Meters on foot from every square to this place. Infinite where there is no way."""
        i, j = self.square(x, y)
        far = dijkstra(self._net.T, indices=i * self.open.shape[1] + j)
        return self._everywhere(far.reshape(self.open.shape))

    def closest(self, places: list[tuple[float, float]]) -> np.ndarray:
        """For every square, the number of the place that is closest on foot, there or back.

        Some places in the public list lie on top of a high block, like Haven's B Site. Only the
        way down from there is short, and a player at its foot is still on B Site.
        """
        spots = [self.square(*p) for p in places]
        ids = [i * self.open.shape[1] + j for i, j in spots]
        there, _, to = dijkstra(self._net.T, indices=ids, min_only=True, return_predecessors=True)
        back, _, since = dijkstra(self._net, indices=ids, min_only=True, return_predecessors=True)
        source = np.where(back < there, since, to)
        number = {s: n for n, s in reversed(list(enumerate(ids)))}
        found = np.array([number.get(s, -1) for s in source.tolist()]).reshape(self.open.shape)
        return self._everywhere(found)

    def _everywhere(self, value: np.ndarray) -> np.ndarray:
        """Squares along a wall take over the value of the closest square that can be walked on."""
        return value[tuple(self._nearest)]


@dataclass
class Areas:
    """Which site a player's place belongs to. Attackers and defenders are read differently."""

    map: str
    sites: list[Site]
    origin: tuple[float, float]
    walk: np.ndarray
    """Meters on foot to each site, for every square."""
    attack: np.ndarray
    """Number of the site for every square, or -1 for between."""

    @property
    def names(self) -> list[str]:
        return [s.name for s in self.sites]

    def of(self, side: str, x: float, y: float) -> str:
        if self.map == "haven":
            return haven(x, y)
        if side == "attack":
            number = int(self.attack[self._square(x, y)])
            return self.names[number] if number >= 0 else BETWEEN
        return self.nearest_site(x, y)

    def meters(self, x: float, y: float) -> np.ndarray:
        """How far it is on foot to each site."""
        return self.walk[(slice(None), *self._square(x, y))]

    def _square(self, x: float, y: float) -> tuple[int, int]:
        """The square of this place. Places outside the map count as its edge."""
        i, j = int((x - self.origin[0]) // CELL), int((y - self.origin[1]) // CELL)
        return min(max(i, 0), self.attack.shape[0] - 1), min(max(j, 0), self.attack.shape[1] - 1)

    def nearest_site(self, x: float, y: float) -> str:
        far = self.meters(x, y)
        order = np.argsort(far, kind="stable")
        if len(far) > 1 and not far[order[1]] - far[order[0]] >= CLOSER:
            return BETWEEN
        return self.names[int(order[0])]


def learn(map_name: str, rounds: list[Round], sites: list[Site], ground: Ground) -> Areas:
    """Work out the areas from where attackers stood early in a round and where the spike went later."""
    size = ground.open.shape
    times = np.zeros((len(sites), *size))
    number = {s.name: n for n, s in enumerate(sites)}
    for r in rounds:
        site = site_of(sites, r.plant)
        if site is not None:
            for spot in r.attack:
                times[(number[site], *ground.square(*spot))] += 1
    attack = np.full(size, -1, np.int8)
    if times.sum() > 0:
        usual = (times.sum(axis=(1, 2)) / times.sum())[:, None, None]
        # Count players in the 2 m around a spot. Twelve average ones are added, so a few players prove nothing.
        around = np.stack([ndimage.gaussian_filter(t, SMOOTH) for t in times]) * 2 * np.pi * SMOOTH**2 * 2
        lift = np.divide((around + 12 * usual) / (around.sum(axis=0) + 12), usual, out=np.zeros_like(around), where=usual > 0)
        attack = np.where(lift.max(axis=0) >= LIFT, lift.argmax(axis=0), -1).astype(np.int8)
    walk = np.stack([ground.to(*s.pos) for s in sites]) if sites else np.zeros((0, *size))
    return Areas(map_name, sites, ground.shape.origin, walk, attack)
