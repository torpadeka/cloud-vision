"""Does a map hold up on games it was not built from? Features turn on only if it does."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import shapely
from scipy import ndimage
from shapely import Polygon

from .areas import BETWEEN, Areas, Ground, find_sites, learn, site_of
from .positions import Positions, Round
from .shape import CELL, Shape, build, on_ground

HELD_BACK = 0.2
CLOSE = 30.0
"""cm. Standing and crouching differ by about 20 cm, so this is as good as it gets."""
ON_FLOOR = 0.90
WITHIN = 0.93
OLDER = 0.7
"""Areas are learned on the oldest games and tested on the newest, like in real use."""
BETTER = 0.10
"""Areas have to beat the most common site by this much."""
FEWEST_ROUNDS = 30
"""A result from fewer rounds is luck."""
USED = 0.25
"""An area counts as used if players were there in this share of the games."""
EITHER_SIDE = 8
"""Games needed before and after a day to say that an area came or went."""
ROOM = 15
"""Square meters. Smaller changes are players who happened not to go there."""


@dataclass(frozen=True)
class HeightCheck:
    games: int
    """Games held back for the test."""
    on_floor: float
    """Share of unseen positions where the map has a measured height."""
    within: float
    """Share of those that are at most 30 cm off."""
    own_square: float
    """Like `on_floor`, but without help from the squares around it. Only reported, so sparse maps don't look better than they are."""

    @property
    def passed(self) -> bool:
        return self.on_floor >= ON_FLOOR and self.within >= WITHIN

    def why_2d(self, games: int) -> str | None:
        """Why the map isn't shown in 3D, for the app's pages."""
        if self.on_floor < ON_FLOOR:
            return f"Only {games} {'match' if games == 1 else 'matches'} on this map. That is too few for 3D."
        return None if self.passed else "The heights don't fit newer matches well enough for 3D."


def heights(positions: Positions) -> HeightCheck:
    """Build the map from 80% of the games, and compare it with players' real heights in the rest."""
    games = positions.used
    order = np.random.default_rng(0).permutation(games).tolist()
    held = set(order[: max(1, round(len(order) * HELD_BACK))])
    rest = positions.only(set(order) - held)
    if len(rest.casts) == 0:
        return HeightCheck(len(held), 0.0, 0.0, 0.0)
    made = build(rest.casts, rest.seen)
    unseen = positions.only(held).casts
    unseen = unseen[on_ground(unseen)]
    if len(unseen) == 0:
        return HeightCheck(len(held), 0.0, 0.0, 0.0)
    off = misses(made, unseen)
    known = ~np.isnan(off)
    return HeightCheck(
        len(held),
        float(known.mean()),
        float((off[known] <= CLOSE).mean()) if known.any() else 0.0,
        float((~np.isnan(misses(made, unseen, around=False))).mean()),
    )


def misses(made: Shape, spots: np.ndarray, around: bool = True) -> np.ndarray:
    """How far each 3D position is from the closest floor in its square, or nan where none was measured.

    If nobody stood in that square before, the squares around it count, unless `around` is off.
    """
    levels = _levels(made)
    size = made.floor.shape
    at = np.floor((spots[:, :2] - made.origin) / CELL).astype(int)
    best = np.full(len(spots), np.nan)
    beside = [(a, b) for a in (-1, 0, 1) for b in (-1, 0, 1) if (a, b) != (0, 0)]
    for ring in ([(0, 0)], beside) if around else ([(0, 0)],):
        open_ = np.isnan(best)
        found = np.full((len(spots), len(ring) * len(levels)), np.nan)
        for n, (a, b) in enumerate(ring):
            i, j = at[:, 0] + a, at[:, 1] + b
            ok = (i >= 0) & (i < size[0]) & (j >= 0) & (j < size[1]) & open_
            for m, level in enumerate(levels):
                found[ok, n * len(levels) + m] = np.abs(level[i[ok], j[ok]] - spots[ok, 2])
        some = open_ & ~np.isnan(found).all(axis=1)
        best[some] = np.nanmin(found[some], axis=1)
    return best


def _levels(made: Shape) -> list[np.ndarray]:
    """Measured floor, second floor and box tops, each on the map's squares."""
    floor = np.where(made.guessed == 0, made.floor, np.nan)
    upper = np.full(floor.shape, np.nan)
    if len(made.upper):
        upper[tuple(made.upper[:, :2].astype(int).T)] = made.upper[:, 2]
    tops = np.full(floor.shape, np.nan)
    i, j = np.mgrid[: floor.shape[0], : floor.shape[1]]
    x, y = made.origin[0] + (i + 0.5) * CELL, made.origin[1] + (j + 0.5) * CELL
    for box in made.boxes:
        tops[shapely.contains_xy(Polygon(box.corners), x, y)] = box.top
    return [floor, upper, tops]


@dataclass(frozen=True)
class AreaCheck:
    rounds: int
    """Later rounds where at least three attackers stood in one area and the spike was planted."""
    hit: float
    """How often it was planted at that area's site."""
    base: float
    """How often it would have been right to always say the most common site."""
    learned: float
    """The same as `hit` for learned areas, also on a map with hand-drawn ones."""

    @property
    def passed(self) -> bool:
        return self.rounds >= FEWEST_ROUNDS and self.hit >= self.base + BETTER


def areas(map_name: str, positions: Positions, made: Shape) -> AreaCheck:
    """Learn the areas from the oldest 70% of games, and see where teams went in the newest 30%."""
    games = sorted({r.game for r in positions.rounds})
    cut = games[int(len(games) * OLDER)] if games else 0
    older = [r for r in positions.rounds if r.game < cut]
    later = [r for r in positions.rounds if r.game >= cut and r.gun and len(r.attack) == 5 and r.plant]
    sites = find_sites(map_name, older)
    if len(sites) < 2 or not later:
        return AreaCheck(0, 0.0, 0.0, 0.0)
    learned = learn(map_name, older, sites, Ground(made))
    planted = [site_of(sites, r.plant) for r in later]
    base = max(planted.count(s.name) for s in sites) / len(planted)
    used, hit = _hits(learned, later, planted)
    # Without a name, the areas are always the learned ones, even on Haven.
    _, plain = _hits(Areas("", learned.sites, learned.origin, learned.walk, learned.attack), later, planted)
    return AreaCheck(used, hit, base, plain)


def areas_on(found: Areas, unseen: list[Round]) -> AreaCheck:
    """Test finished areas on rounds of games that the map was not built from."""
    later = [r for r in unseen if r.gun and len(r.attack) == 5 and r.plant]
    if len(found.sites) < 2 or not later:
        return AreaCheck(0, 0.0, 0.0, 0.0)
    planted = [site_of(found.sites, r.plant) for r in later]
    used, hit = _hits(found, later, planted)
    return AreaCheck(used, hit, max(planted.count(s) for s in found.names) / len(planted), hit)


def _hits(found: Areas, rounds: list[Round], planted: list[str | None]) -> tuple[int, float]:
    right = [
        site == planted[n]
        for n, r in enumerate(rounds)
        if (site := direction([found.of("attack", *spot) for spot in r.attack], found.names))
    ]
    return len(right), float(np.mean(right)) if right else 0.0


def direction(places: list[str], sites: list[str]) -> str | None:
    """The site at least three of five attackers lean to."""
    for site in sites:
        if site != BETWEEN and places.count(site) >= 3:
            return site
    return None


def changed(positions: Positions) -> float:
    """Square meters where the floor is at another height in newer games. A new map version shows up here."""
    ground = positions.casts[on_ground(positions.casts)]
    games = positions.used
    if len(games) < 10:
        return 0.0
    middle = games[len(games) // 2]
    halves = []
    for part in (ground[ground[:, 6] < middle], ground[ground[:, 6] >= middle]):
        squares: dict[tuple[int, int], list[float]] = {}
        for i, j, z in zip(*np.floor(part[:, :2] / CELL).astype(int).T.tolist(), part[:, 2].tolist(), strict=True):
            squares.setdefault((i, j), []).append(z)
        halves.append(squares)
    older, newer = halves
    both = [s for s in older.keys() & newer.keys() if len(older[s]) >= 3 and len(newer[s]) >= 3]
    moved = [s for s in both if np.abs(np.median(newer[s]) - np.array(older[s])).min() > 50 and np.abs(np.median(older[s]) - np.array(newer[s])).min() > 50]
    return len(moved) * (CELL / 100) ** 2


def moved(positions: Positions) -> tuple[int, str | None]:
    """The largest area, in square meters, that players used only before or only after some day, and the last day before it.

    `changed` compares heights where players stood in both halves. It can't see a room that was added or removed.
    """
    games = sorted({int(g) for g in np.unique(positions.seen[:, 2])})
    if len(games) < 2 * EITHER_SIDE:
        return 0, None
    at = np.floor(positions.seen[:, :2] / 100).astype(int)
    at -= at.min(axis=0)
    been = np.zeros((len(games), *(at.max(axis=0) + 1)), bool)
    been[(np.searchsorted(games, positions.seen[:, 2]), *at.T)] = True
    times = np.concatenate([np.zeros((1, *been.shape[1:]), int), np.cumsum([ndimage.binary_dilation(b) for b in been], axis=0)])
    days = [positions.games[g].date for g in games]
    clearest, largest, last = 0.0, 0, None
    for cut in range(EITHER_SIDE, len(games) - EITHER_SIDE + 1):
        if days[cut] == days[cut - 1]:
            continue
        before, after = times[cut] / cut, (times[-1] - times[cut]) / (len(games) - cut)
        for one, other in ((before, after), (after, before)):
            parts, count = ndimage.label((one >= USED) & (other == 0))
            size, use = np.bincount(parts.ravel(), minlength=count + 1), np.bincount(parts.ravel(), one.ravel(), minlength=count + 1)
            # A split a few games too early or late also fits, but then the area was used in a smaller share of the games.
            use[0], use[size < ROOM] = 0, 0
            if use.max() > clearest:
                clearest, largest, last = float(use.max()), int(size[use.argmax()]), days[cut - 1]
    return largest, last
