"""The shape of a map from recorded positions: floor heights, upper floors, boxes and the outline.

All numbers are GRID's centimeters. On the drawing, GRID's x points up and y points right.
The map is cut into squares. Square (i, j) starts at `origin + (i, j) * CELL`.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import shapely
from scipy import ndimage
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from shapely import MultiPolygon, Polygon

from . import outline

CELL = 50
FINE = 25
"""The outline is measured on smaller squares than the floor."""
STEP = 45
"""Neighboring squares up to this far apart in height are one slope. Bigger steps are ledges."""
APART = 60
"""Heights in one square further apart than this are two levels."""
HEADROOM = 170
"""A second floor closer than this above the first is impossible, because nobody could stand below it."""
FLOOR_SIZE = 40
"""Connected squares needed for a floor. Smaller raised groups are boxes."""
SMALLEST_ISLAND = 50e4
"""Square cm. Smaller separate areas are stray positions."""
ARM = 5
"""Small squares. Floor up to about 2.5 m wide is an arm, and it needs one position per square meter to stay."""
SMALLEST_ARM = 5
"""Square meters. Smaller pieces are the corners of rooms."""
SMALLEST_STEP = 6
"""A raised or sunken patch of fewer squares is a recording error, not a ledge."""
FLAT = 5
"""Heights this close together are one flat floor."""
LOOSE = 2
"""Heights copied from further away than this many squares are evened out, and never form a ledge."""
RARE = 1.6
"""Positions per visited small square. Where players come by less often, gaps say nothing about walls."""
BODY = 40
"""A player's middle stays at least this far away from a wall or a box."""
REACH = 100
"""A position this far outside the outline still gets the nearest floor."""


@dataclass
class Box:
    """Something solid that players stand on, such as a crate."""

    corners: np.ndarray
    top: float
    base: float


@dataclass
class Shape:
    origin: tuple[float, float]
    floor: np.ndarray
    """Height of each square, or nan where there is no floor."""
    guessed: np.ndarray
    """0 if the height was measured, otherwise how many squares away it was copied from."""
    upper: np.ndarray
    """i, j and height of every square of a second floor."""
    boxes: list[Box]
    outline: MultiPolygon
    ledges: np.ndarray
    """x and y of both ends, then the upper and the lower height."""
    _above: dict[tuple[int, int], list[float]] = field(default_factory=dict, repr=False)

    def __post_init__(self) -> None:
        for i, j, z in self.upper:
            self._above.setdefault((int(i), int(j)), []).append(float(z))

    def square(self, x: float, y: float) -> tuple[int, int]:
        return int((x - self.origin[0]) // CELL), int((y - self.origin[1]) // CELL)

    def height(self, x: float, y: float, last: float | None = None) -> tuple[float, bool] | None:
        """Floor height here, and whether it is a guess.

        With two floors on one spot, `last` (the player's height a moment ago) picks the closer
        one. Without it, the lower floor is used. None means there is no floor nearby.
        """
        i, j = self.square(x, y)
        spot = self._nearest(x, y) if not self._inside(i, j) or np.isnan(self.floor[i, j]) else (i, j)
        if spot is None:
            return None
        found = [(float(self.floor[spot]), bool(self.guessed[spot]))]
        found += [(z, False) for z in self._above.get(spot, ())]
        for box in self.boxes:
            area = Polygon(box.corners)
            if shapely.contains_xy(area, x, y):
                found.append((float(box.top), False))
                if last is None and shapely.contains_xy(area.buffer(-BODY), x, y):
                    return found[-1]  # too far inside to stand next to it
        return found[0] if last is None else min(found, key=lambda f: abs(f[0] - last))

    def _inside(self, i: int, j: int) -> bool:
        return 0 <= i < self.floor.shape[0] and 0 <= j < self.floor.shape[1]

    def _nearest(self, x: float, y: float) -> tuple[int, int] | None:
        i, j = self.square(x, y)
        reach = REACH // CELL + 1
        best, spot = REACH, None
        for a in range(i - reach, i + reach + 1):
            for b in range(j - reach, j + reach + 1):
                if self._inside(a, b) and not np.isnan(self.floor[a, b]):
                    left, low = self.origin[0] + a * CELL, self.origin[1] + b * CELL
                    gap = np.hypot(max(left - x, 0, x - left - CELL), max(low - y, 0, y - low - CELL))
                    if gap <= best:
                        best, spot = gap, (a, b)
        return spot


def on_ground(casts: np.ndarray) -> np.ndarray:
    """Players who are not jumping, falling or flying.

    The game records no vertical speed for a walking player, not even on a ramp. Measured on
    four maps, 98 to 99% of these positions are within 30 cm of the floor, and only 8 to 16% of
    the others are.
    """
    return np.abs(casts[:, 5]) < 5


def build(casts: np.ndarray, seen: np.ndarray) -> Shape:
    """Build a map from 3D positions (x, y, z, speeds, game) and 2D positions (x, y, game)."""
    casts = casts[on_ground(casts)]
    origin, size = _frame(casts)
    mask = _known(np.concatenate([casts[:, :2], seen[:, :2]]), origin, size)
    edge = outline.straighten(outline.polygons(mask, origin, FINE))

    inside = _touched(edge, origin, size)
    main, small = _floors(casts, origin, inside)
    floor, above = _split(main, size)
    floor, raised = _adopt(floor, small, inside)
    floor, measured = _clean(floor, ~np.isnan(floor), inside)
    floor, guessed = _fill(floor, measured, inside)
    floor = _even(floor)
    boxes, plates = _boxes(raised, floor, measured, origin)
    upper = [(i, j, z) for (i, j), z in above.items() if z - floor[i, j] > HEADROOM]
    upper = np.array(sorted(upper + plates), float).reshape(-1, 3)
    return Shape(origin, floor, guessed, upper, boxes, edge, _ledges(floor, guessed, origin))


def _frame(casts: np.ndarray) -> tuple[tuple[float, float], tuple[int, int]]:
    """Where the squares start, and how many there are. A few stray positions don't stretch the map."""
    low = np.floor((np.percentile(casts[:, :2], 0.01, axis=0) - 500) / CELL) * CELL
    high = np.percentile(casts[:, :2], 99.99, axis=0) + 500
    size = np.ceil((high - low) / CELL).astype(int)
    return (float(low[0]), float(low[1])), (int(size[0]), int(size[1]))


def _known(spots: np.ndarray, origin: tuple[float, float], size: tuple[int, int]) -> np.ndarray:
    """Small squares where a body fits. Players can't get closer to a wall than about 50 cm."""
    grid = (size[0] * CELL // FINE, size[1] * CELL // FINE)
    at = np.floor((spots - origin) / FINE).astype(int)
    at = at[((at >= 0) & (at < grid)).all(axis=1)]
    times = np.zeros(grid, np.int32)
    np.add.at(times, tuple(at.T), 1)
    mask = times > 0
    # Next to busy squares, a gap of 1 m is a wall. Next to rarely visited ones, nobody happened to go there.
    around = _disk(6).astype(np.int32)
    rare = ndimage.convolve(times, around, mode="constant") < RARE * ndimage.convolve(mask.astype(np.int32), around, mode="constant")
    known = ndimage.binary_closing(mask, _disk(2)) | (ndimage.binary_closing(mask, _disk(6)) & rare)
    mask = _without_arms(ndimage.binary_dilation(known, _disk(2)), times)
    parts, count = ndimage.label(mask)
    area = np.bincount(parts.ravel(), minlength=count + 1) * FINE**2
    area[0] = 0
    return (area >= SMALLEST_ISLAND)[parts]


def _without_arms(mask: np.ndarray, times: np.ndarray) -> np.ndarray:
    """Drop thin arms where hardly anyone stood, such as players falling off the edge of Abyss."""
    parts, count = ndimage.label(mask & ~ndimage.binary_opening(mask, _disk(ARM)))
    area = np.bincount(parts.ravel(), minlength=count + 1) * (FINE / 100) ** 2
    stood = np.bincount(parts.ravel(), times.ravel(), minlength=count + 1)
    drop = (area >= SMALLEST_ARM) & (stood < area)
    drop[0] = False
    return mask & ~drop[parts]


def _disk(radius: int) -> np.ndarray:
    a, b = np.mgrid[-radius : radius + 1, -radius : radius + 1]
    return np.hypot(a, b) <= radius + 0.3


Square = tuple[int, int]
Levels = dict[Square, dict[float, int]]
"""For every square, the heights players stood at and how often."""


@dataclass
class Patch:
    """A small group of connected levels: a box, or a piece of floor where few players came by."""

    squares: list[tuple[int, int, float]]
    proven: bool
    """At least 4 positions from 3 different games."""


def _floors(casts: np.ndarray, origin: tuple[float, float], inside: np.ndarray) -> tuple[Levels, list[Patch]]:
    """Sort all levels into floors and small groups."""
    level, i, j, z, count = _levels(casts, origin)
    group = _connect(i, j, z)
    size = np.bincount(group)
    used = level >= 0
    pairs = np.unique(np.column_stack([group[level[used]], casts[used, 6].astype(np.int64)]), axis=0)
    games = np.bincount(pairs[:, 0], minlength=len(size))
    times = np.bincount(group, weights=count, minlength=len(size))
    enough = min(FLOOR_SIZE, int(size.max(initial=1)))  # with very few games, the biggest piece is the floor
    main: Levels = {}
    small: dict[int, Patch] = {}
    for a, b, h, g, n in zip(i.tolist(), j.tolist(), z.tolist(), group.tolist(), count.tolist(), strict=True):
        if not (0 <= a < inside.shape[0] and 0 <= b < inside.shape[1] and inside[a, b]):
            continue
        if size[g] >= enough:
            main.setdefault((a, b), {})[h] = n
        else:
            small.setdefault(g, Patch([], bool(times[g] >= 4 and games[g] >= 3))).squares.append((a, b, h))
    return main, list(small.values())


def _adopt(floor: np.ndarray, small: list[Patch], inside: np.ndarray) -> tuple[np.ndarray, list[Patch]]:
    """Add small groups that fit the floor around them. Returns the raised ones, which may be boxes."""
    todo = sorted(small, key=lambda p: -len(p.squares))
    for _ in range(4):
        full, _ = _fill(floor, ~np.isnan(floor) & inside, inside)
        left = []
        for patch in todo:
            rise = float(np.median([z - full[i, j] for i, j, z in patch.squares]))
            # Nobody can stand below the floor, so a proven lower patch shows where the floor really is.
            if abs(rise) <= STEP or (rise < 0 and patch.proven):
                for i, j, z in patch.squares:
                    if np.isnan(floor[i, j]) or z < floor[i, j]:
                        floor[i, j] = z
            else:
                left.append(patch)
        if len(left) == len(todo):
            break
        todo = left
    return floor, [p for p in todo if p.proven]


def _levels(casts: np.ndarray, origin: tuple[float, float]) -> tuple[np.ndarray, ...]:
    """The heights players stood at in each square: the usual one, and others that are well proven.

    Returns the level each position belongs to (-1 for none), then square, height and number
    of positions for each level.
    """
    at = np.floor((casts[:, :2] - origin) / CELL).astype(np.int64)
    order = np.lexsort((casts[:, 2], at[:, 1], at[:, 0]))
    at, casts = at[order], casts[order]
    z = casts[:, 2].astype(float)
    new = np.ones(len(z), bool)
    new[1:] = (np.diff(at, axis=0) != 0).any(axis=1) | (np.diff(z) > APART)
    start = np.flatnonzero(new)
    count = np.diff(np.append(start, len(z)))
    middle = (z[start + (count - 1) // 2] + z[start + count // 2]) / 2
    level = np.cumsum(new) - 1

    still = (np.abs(casts[:, 5]) < 1) & (np.abs(z - middle[level]) <= 25)
    times = np.bincount(level[still], minlength=len(start))
    games = np.bincount(np.unique(np.column_stack([level[still], casts[still, 6].astype(np.int64)]), axis=0)[:, 0], minlength=len(start))
    proven = (times >= 4) & (games >= 3)

    i, j = at[start].T
    # The level with the most samples in its square is the floor there.
    rank = np.lexsort((-count, j, i))
    first = np.ones(len(rank), bool)
    first[1:] = (np.diff(i[rank]) != 0) | (np.diff(j[rank]) != 0)
    usual = np.zeros(len(rank), bool)
    usual[rank[first]] = True
    keep = usual | proven
    number = np.where(keep, np.cumsum(keep) - 1, -1)
    belongs = np.empty(len(z), np.int64)
    belongs[order] = number[level]
    return belongs, i[keep], j[keep], middle[keep], count[keep]


def _split(main: Levels, size: Square) -> tuple[np.ndarray, dict[Square, float]]:
    """The floor of each square, and the second floor above it where there is one.

    A ledge that runs through a square also gives it two heights. That is not a second floor,
    so the square goes to the side where players stood more often.
    """
    floor = np.full(size, np.nan)
    twice = np.zeros(size, bool)
    for spot, heights in main.items():
        floor[spot] = min(heights)
        twice[spot] = max(heights) - min(heights) > APART
    parts, count = ndimage.label(twice, np.ones((3, 3)))
    core = np.unique(parts[ndimage.binary_erosion(twice, np.ones((3, 3)))])
    single = np.where(twice, np.nan, floor)
    above = {}
    for part in range(1, count + 1):
        spots = [tuple(s) for s in np.argwhere(parts == part).tolist()]
        # Along a ledge, every square touches the upper floor on one side and the lower one on the other.
        border = np.mean([_beside(single, spot, max(main[spot])) and _beside(single, spot, min(main[spot])) for spot in spots])
        real = part in core or border <= 0.8
        for spot in spots:
            low, high = min(main[spot]), max(main[spot])
            if real and high - low > HEADROOM:
                above[spot] = high
            else:
                floor[spot] = max(main[spot], key=main[spot].get)
    return floor, above


def _beside(floor: np.ndarray, spot: Square, z: float) -> bool:
    """Is there floor at this height right next to this square?"""
    i, j = spot
    near = floor[max(i - 1, 0) : i + 2, max(j - 1, 0) : j + 2]
    return bool((np.abs(near - z) <= STEP).any())


def _clean(floor: np.ndarray, measured: np.ndarray, inside: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Drop patches too small to be real, and take the notches out of ledges."""
    measured = measured & inside
    full, _ = _fill(floor, measured, inside)
    group = terraces(full)
    small = np.bincount(group[inside], minlength=group.max() + 1) < SMALLEST_STEP
    measured &= ~small[group]
    full, _ = _fill(floor, measured, inside)
    smooth = ndimage.generic_filter(full, _middle, size=3, mode="constant", cval=np.nan)
    beside_step = np.nanmax(_steps(full), axis=0) > STEP
    return np.where(inside & beside_step & (np.abs(smooth - full) > STEP), smooth, full), measured


def _even(floor: np.ndarray) -> np.ndarray:
    """Take out the small dents that crouching players leave, about 20 cm deep.

    Only where most of the 2.5 m around a square is flat. Ramps, stairs and ledges stay as measured.
    """
    around = np.lib.stride_tricks.sliding_window_view(np.pad(floor, 2, constant_values=np.nan), (5, 5))
    inside = ~np.isnan(floor)
    near, own = around[inside].reshape(-1, 25), floor[inside]
    near = np.where(np.abs(near - own[:, None]) <= STEP, near, np.nan)
    usual = np.nanmedian(near, axis=1)
    flat = (np.abs(near - usual[:, None]) <= FLAT).sum(axis=1) >= 0.6 * (~np.isnan(near)).sum(axis=1)
    evened = floor.copy()
    evened[inside] = np.where(flat, usual, own)
    return evened


def _middle(window: np.ndarray) -> float:
    known = np.sort(window[~np.isnan(window)])
    return known[len(known) // 2] if len(known) else np.nan


def _steps(floor: np.ndarray) -> np.ndarray:
    """The height difference of every square to its four neighbors. No neighbor counts as no step."""
    wide = np.pad(floor, 1, constant_values=np.nan)
    sides = [wide[2:, 1:-1], wide[:-2, 1:-1], wide[1:-1, 2:], wide[1:-1, :-2]]
    return np.nan_to_num(np.abs(np.stack(sides) - floor), nan=0.0)


def terraces(floor: np.ndarray) -> np.ndarray:
    """Number the parts of the floor that can be crossed without a ledge."""
    ids = np.arange(floor.size).reshape(floor.shape)
    links = []
    for one, two in ((np.s_[1:, :], np.s_[:-1, :]), (np.s_[:, 1:], np.s_[:, :-1])):
        near = np.abs(floor[one] - floor[two]) <= STEP
        links.append(np.column_stack([ids[one][near], ids[two][near]]))
    rows, cols = np.concatenate(links).T
    graph = coo_matrix((np.ones(len(rows)), (rows, cols)), shape=(floor.size, floor.size))
    return connected_components(graph, directed=False)[1].reshape(floor.shape)


def _connect(i: np.ndarray, j: np.ndarray, z: np.ndarray) -> np.ndarray:
    """Number the groups of levels that touch each other without a big step."""
    here: dict[tuple[int, int], list[int]] = {}
    for n, spot in enumerate(zip(i.tolist(), j.tolist(), strict=True)):
        here.setdefault(spot, []).append(n)
    pairs = [
        (n, m)
        for (a, b), ones in here.items()
        for spot in ((a + 1, b), (a, b + 1), (a + 1, b + 1), (a - 1, b + 1))
        for m in here.get(spot, ())
        for n in ones
        if abs(z[n] - z[m]) <= APART
    ]
    rows, cols = np.array(pairs, int).reshape(-1, 2).T
    return connected_components(coo_matrix((np.ones(len(rows)), (rows, cols)), shape=(len(z), len(z))), directed=False)[1]


def _touched(edge: MultiPolygon, origin: tuple[float, float], size: tuple[int, int]) -> np.ndarray:
    """Every square that has at least a little of the map in it."""
    a, b = np.mgrid[: size[0], : size[1]]
    x, y = origin[0] + a * CELL, origin[1] + b * CELL
    squares = shapely.box(x, y, x + CELL, y + CELL)
    shapely.prepare(edge)
    found = shapely.intersects(edge, squares)
    partly = found & ~shapely.contains_properly(edge, squares)
    found[partly] = shapely.area(shapely.intersection(edge, squares[partly])) > 0.02 * CELL**2
    return found


def _fill(floor: np.ndarray, measured: np.ndarray, inside: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Give every square inside the outline a height, copied from the nearest measured one.

    Far from any measured square, the copied heights are evened out. Otherwise two of them
    would meet in a cliff that nobody has ever seen.
    """
    far, nearest = ndimage.distance_transform_edt(~measured, return_indices=True)
    filled = np.where(inside, floor[tuple(nearest)], np.nan)
    loose = inside & (far > LOOSE)
    if loose.any():
        weight = ndimage.convolve(inside.astype(float), np.ones((3, 3)), mode="constant")
        for _ in range(150):
            total = ndimage.convolve(np.where(inside, filled, 0.0), np.ones((3, 3)), mode="constant")
            filled[loose] = total[loose] / weight[loose]
    guessed = np.where(inside & ~measured, np.clip(np.ceil(far), 1, 9), 0).astype(np.int8)
    return filled, guessed


def _boxes(raised: list[Patch], floor: np.ndarray, measured: np.ndarray, origin: tuple[float, float]) -> tuple[list[Box], list]:
    """Small raised groups are boxes. If players also walk below them, they are thin plates instead."""
    boxes, plates = [], []
    for squares in _merge([p.squares for p in raised]):
        top = float(np.median([z for *_, z in squares]))
        if top - float(np.median([floor[i, j] for i, j, _ in squares])) <= STEP:
            continue
        low = np.array([measured[i, j] and top - floor[i, j] > HEADROOM for i, j, _ in squares])
        if low.mean() > 0.5:
            if len(squares) >= SMALLEST_STEP:
                plates += squares
            continue
        height = np.full(floor.shape, np.nan)
        for i, j, z in squares:
            height[i, j] = z
        walked = measured & (top - floor > STEP) & np.isnan(height)
        boxes += _blocks(height, walked, floor, origin)
    return boxes, plates


def _merge(groups: list) -> list[list[tuple[int, int, float]]]:
    """Join groups at the same height that are at most one square apart. Nobody stands on every part of a box."""
    tops = [np.median([z for *_, z in g]) for g in groups]
    near: dict[Square, set[int]] = {}
    for n, group in enumerate(groups):
        for i, j, _ in group:
            for a in range(-1, 2):
                for b in range(-1, 2):
                    near.setdefault((i + a, j + b), set()).add(n)
    links = {(a, b) for ones in near.values() for a in ones for b in ones if a < b and abs(tops[a] - tops[b]) <= 30}
    rows, cols = np.array(sorted(links), int).reshape(-1, 2).T
    joined = connected_components(coo_matrix((np.ones(len(rows)), (rows, cols)), shape=(len(groups), len(groups))), directed=False)[1]
    merged: dict[int, list] = {}
    for n, group in zip(joined.tolist(), groups, strict=True):
        merged.setdefault(n, []).extend(group)
    return list(merged.values())


def _blocks(height: np.ndarray, walked: np.ndarray, floor: np.ndarray, origin: tuple[float, float]) -> list[Box]:
    """Cover the squares somebody stood on with as few plain rectangles as possible.

    Squares nobody visited may belong to a box. Squares where players walked past below may not.
    """
    seen = ~np.isnan(height)
    rows, cols = np.nonzero(seen)
    i0, i1, j0, j1 = rows.min(), rows.max() + 1, cols.min(), cols.max() + 1
    part = np.s_[i0:i1, j0:j1]
    turned = _turned(seen[part], (origin[0] + i0 * CELL, origin[1] + j0 * CELL))
    if turned is not None:
        return [Box(turned, float(np.nanmedian(height[part])), float(floor[part][seen[part]].min()))]
    worth = np.where(seen[part], 1.0, np.where(walked[part], -2.0, -0.35))
    boxes = []
    while True:
        best, (a0, a1, b0, b1) = _best_rectangle(worth)
        if best < 2.5:
            return boxes
        spot = np.s_[i0 + a0 : i0 + a1, j0 + b0 : j0 + b1]
        low, left = origin[0] + (i0 + a0) * CELL, origin[1] + (j0 + b0) * CELL
        high, right = origin[0] + (i0 + a1) * CELL, origin[1] + (j0 + b1) * CELL
        corners = np.array([(low, left), (high, left), (high, right), (low, right)])
        boxes.append(Box(corners, float(np.nanmedian(height[spot])), float(np.nanmin(floor[spot]))))
        worth[a0:a1, b0:b1] = -2.0


def _best_rectangle(worth: np.ndarray) -> tuple[float, tuple[int, int, int, int]]:
    """The rectangle with the highest sum."""
    total = np.pad(worth.cumsum(axis=0).cumsum(axis=1), ((1, 0), (1, 0)))
    best, spot = -np.inf, (0, 0, 0, 0)
    for a0 in range(worth.shape[0]):
        for a1 in range(a0 + 1, worth.shape[0] + 1):
            row = total[a1] - total[a0]
            gain = row[None, :] - row[:, None]  # end minus start
            gain[np.tril_indices(len(row))] = -np.inf
            b0, b1 = np.unravel_index(int(gain.argmax()), gain.shape)
            if gain[b0, b1] > best + 1e-9:
                best, spot = float(gain[b0, b1]), (a0, a1, int(b0), int(b1))
    return best, spot


def _turned(seen: np.ndarray, corner: tuple[float, float]) -> np.ndarray | None:
    """A rotated rectangle, if the squares clearly form one."""
    solid = ndimage.binary_closing(np.pad(seen, 2), np.ones((3, 3)))[2:-2, 2:-2]
    parts = outline.polygons(solid, corner, CELL).geoms
    if len(parts) != 1 or solid.sum() < 6:
        return None
    around = Polygon(parts[0].exterior)
    with np.errstate(divide="ignore", invalid="ignore"):  # shapely divides by zero on upright boxes, the result is right
        turned = shapely.minimum_rotated_rectangle(around)
    fits, plain = around.area / turned.area, around.area / shapely.box(*around.bounds).area
    return np.array(turned.exterior.coords)[:-1] if fits >= 0.8 and fits > plain + 0.1 else None


def _ledges(floor: np.ndarray, guessed: np.ndarray, origin: tuple[float, float]) -> np.ndarray:
    """The faces between neighboring squares with a big step, joined into longer lines."""
    faces = []
    for turn in (False, True):
        z, g = (floor.T, guessed.T) if turn else (floor, guessed)
        step = np.abs(z[1:] - z[:-1])
        rows, cols = np.nonzero((step > STEP) & (g[1:] <= LOOSE) & (g[:-1] <= LOOSE))
        for a, b in zip(rows.tolist(), cols.tolist(), strict=True):
            high, low = sorted((float(z[a, b]), float(z[a + 1, b])), reverse=True)
            last = faces[-1] if faces else None
            if last and last[0] == turn and last[1] == a and last[3] == b and abs(last[4] - high) <= 15 and abs(last[5] - low) <= 15:
                last[3] = b + 1
            else:
                faces.append([turn, a, b, b + 1, high, low])
    lines = []
    for turn, a, b0, b1, high, low in faces:
        ends = [(a + 1, b0), (a + 1, b1)]
        (i0, j0), (i1, j1) = [(j, i) for i, j in ends] if turn else ends
        lines.append((origin[0] + i0 * CELL, origin[1] + j0 * CELL, origin[0] + i1 * CELL, origin[1] + j1 * CELL, high, low))
    return np.array(lines, float).reshape(-1, 6)
