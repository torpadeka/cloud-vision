"""A clean drawing of a map: straight walls, flat surfaces, ramps and the blocks that matter.

Only the picture gets simpler. Heights, positions and tests keep using the measured shape.
Everything is in GRID's centimeters.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

import numpy as np
import shapely
import shapely.affinity
from scipy import ndimage
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from shapely import MultiPolygon, Polygon

from . import lines, outline
from .shape import CELL, STEP, Shape, terraces

SMALL = 200
"""cm. A notch, bump or gap has to be at least this long to be drawn."""
CORNER, LIMIT = 70.0, 110.0
"""cm. How far a clean wall may stray from the measured one, on a stretch and at a corner."""
PILLAR = 3e4
"""Square cm. Smaller holes in the floor are left out, unless they are walls."""

SLOPE = 0.16
"""Rise per length. Steeper ground is a ramp or stairs."""
RISE = 70
"""cm. A ramp climbs at least this much."""
BAND = 45
"""cm. A level floor holds everything this close to its most common height."""
SAME = 35
"""cm. Neighboring floors this close in height are one floor."""
SURFACE = 12e4
"""Square cm. Smaller surfaces join the one next to them."""
RAMP_SIZE = 5e4
"""Square cm."""
BORDER = 150
"""cm. How much the border between two surfaces is straightened."""
ISLAND = 60e4
"""Square cm. A larger raised place is a floor of its own, not a block."""
BLOCK_SIZE, BLOCK_HEIGHT = 3e4, 90
"""Square cm and cm. Smaller or lower things to stand on are left out."""


@dataclass(frozen=True)
class Surface:
    kind: Literal["floor", "ramp", "block", "below"]
    area: Polygon
    height: float
    """In the middle of the area."""
    slope: tuple[float, float] = (0.0, 0.0)
    """Rise per cm along x and y. Only ramps have one."""

    def at(self, x, y):
        """The height at a position, or at many."""
        middle = self.area.centroid
        return self.height + (x - middle.x) * self.slope[0] + (y - middle.y) * self.slope[1]


@dataclass(frozen=True)
class Drawing:
    outline: MultiPolygon
    surfaces: list[Surface]
    """Floors and ramps cover the whole outline, always with the highest floor. Blocks stand on top.
    `below` is where players can also walk underneath, with the height down there."""


def simplify(shape: Shape) -> Drawing:
    edge = clean_outline(shape)
    top, passages = top_floor(shape, edge)
    floor, raised = _without_blocks(top)
    grounds = _grounds(shape, floor, edge)
    return Drawing(edge, [*grounds, *_blocks(shape, raised, edge, grounds), *passages])


# Walls


def clean_outline(shape: Shape) -> MultiPolygon:
    """Straight walls without small notches. Never joins two rooms or closes a way through."""
    edge = _drop_spurs(shape.outline, shape)
    edge = _fill_notches(edge)
    edge = _cut_bumps(edge)
    walls = [Polygon(h) for p in _polygons(edge) for h in p.interiors if _matters(Polygon(h))]
    outside = shapely.union_all([_straight(Polygon(p.exterior)) for p in _polygons(edge)])
    return _keep_narrow(_whole(outside.difference(shapely.union_all([_straight(w) for w in walls]))), edge)


def _keep_narrow(made: MultiPolygon, edge: MultiPolygon) -> MultiPolygon:
    """Bring back thin walls and doors that got lost, because they are narrower than what a line may stray."""
    walls = _polygons(edge.buffer(75, join_style="mitre").buffer(-75, join_style="mitre").difference(edge))
    doors = _polygons(edge.difference(edge.buffer(-75, join_style="mitre").buffer(75, join_style="mitre")))
    closed = [_box(p, 0.6) or p for w in walls for p in _polygons(w.intersection(made)) if _length(p) >= 150 and p.area > 0.4e4]
    opened = [_box(p, 0.6) or p for d in doors for p in _polygons(d.difference(made)) if _length(p) >= 150 and p.area > 0.4e4]
    return _whole(made.difference(shapely.union_all(closed)).union(shapely.union_all(opened).buffer(5, join_style="mitre")))


def _straight(area: Polygon) -> Polygon:
    """Few straight lines around it. A thin wall could shrink to nothing. Then it becomes a rectangle, or stays as measured."""
    made = lines.ring(area.exterior.coords, LIMIT)
    box = _box(area, 0.8)
    for found in (made, box):
        if found is not None and 0.8 * area.area <= found.area <= 1.25 * area.area and _length(found) >= 0.9 * _length(area):
            return found
    return max(_polygons(outline.straighten(MultiPolygon([area]), 0, CORNER, LIMIT)), key=lambda p: p.area, default=area)


def _box(area: Polygon, share: float) -> Polygon | None:
    """The rectangle that this nearly is, upright if possible, with the same size."""
    for box in (shapely.box(*area.bounds), _turned_box(area)):
        if box.area and area.area >= share * box.area:
            scale = np.sqrt(area.area / box.area)
            return shapely.affinity.scale(box, scale, scale)
    return None


def _matters(hole: Polygon) -> bool:
    return hole.area >= PILLAR or _length(hole) >= SMALL


def _length(area) -> float:
    """The longer side of the smallest rectangle around it."""
    box = _turned_box(area)
    if box.geom_type != "Polygon" or box.is_empty:
        return float(box.length)
    corners = np.array(box.exterior.coords)
    return float(np.hypot(*np.diff(corners[:3], axis=0).T).max())


def _turned_box(area) -> Polygon:
    with np.errstate(divide="ignore", invalid="ignore"):  # shapely divides by zero on upright boxes, the result is right
        return shapely.minimum_rotated_rectangle(area)


def _drop_spurs(edge: MultiPolygon, shape: Shape) -> MultiPolygon:
    """Leave out narrow dead ends where nobody ever used an ability. On Abyss, players fall off there."""
    wide = edge.buffer(-150, join_style="mitre").buffer(150, join_style="mitre")
    i, j = np.nonzero(shape.guessed == 0)
    known = ~np.isnan(shape.floor[i, j])
    measured = shapely.points(shape.origin[0] + (i[known] + 0.5) * CELL, shape.origin[1] + (j[known] + 0.5) * CELL)
    tree = shapely.STRtree(measured)
    drop = [p for p in _polygons(edge.difference(wide)) if _leads_nowhere(p, wide) and len(tree.query(p, "contains")) * CELL**2 < 0.1 * p.area]
    return _whole(edge.difference(shapely.union_all(drop).buffer(1)))


def _fill_notches(edge: MultiPolygon) -> MultiPolygon:
    """Close small gaps in walls. A gap with floor on two sides is a wall between two rooms, so it stays."""
    closed = edge.buffer(75, join_style="mitre").buffer(-75, join_style="mitre")
    fill = [p for p in _polygons(closed.difference(edge)) if _length(p) < SMALL and _dead_end(p, edge)]
    return _whole(shapely.union_all([edge, *(p.buffer(1) for p in fill)]))


def _cut_bumps(edge: MultiPolygon) -> MultiPolygon:
    """Take off small corners that stick out. A narrow piece between two rooms is a door, so it stays."""
    opened = edge.buffer(-75, join_style="mitre").buffer(75, join_style="mitre")
    cut = [p for p in _polygons(edge.difference(opened)) if _length(p) < SMALL and _dead_end(p, opened)]
    return _whole(edge.difference(shapely.union_all(cut).buffer(1)))


def _leads_nowhere(piece: Polygon, rest) -> bool:
    """It ends, or comes back to the same floor. A door joins two floors that don't meet nearby."""
    return _dead_end(piece, rest) or (
        _length(piece.buffer(5).intersection(rest)) < 800 and len(_polygons(piece.buffer(300).intersection(rest))) == 1
    )


def _dead_end(piece: Polygon, rest) -> bool:
    return len([p for p in _polygons(piece.buffer(5).intersection(rest)) if p.area > 0]) <= 1


def _polygons(area) -> list[Polygon]:
    return [p for p in shapely.get_parts(area) if p.geom_type == "Polygon" and p.area > 1]


def _whole(area) -> MultiPolygon:
    return MultiPolygon(_polygons(area))


# Floors and ramps


def _middles(shape: Shape) -> tuple[np.ndarray, np.ndarray]:
    i, j = np.mgrid[: shape.floor.shape[0], : shape.floor.shape[1]]
    return shape.origin[0] + (i + 0.5) * CELL, shape.origin[1] + (j + 0.5) * CELL


def _without_blocks(floor: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """The floor with raised islands taken out, and the heights of those islands."""
    floor, raised = floor.copy(), np.full(floor.shape, np.nan)
    inside = ~np.isnan(floor)
    group = terraces(floor)
    sizes = np.bincount(group[inside], minlength=group.max() + 1)
    for g in np.flatnonzero((sizes > 0) & (sizes * CELL**2 < ISLAND)):
        spot = group == g
        rim = ndimage.binary_dilation(spot, np.ones((3, 3))) & inside & ~spot
        if rim.any() and (floor[rim] < np.median(floor[spot]) - STEP).mean() > 0.8:
            raised[spot] = floor[spot]
    floor[~np.isnan(raised)] = np.nan
    return np.where(inside, _nearest(floor), np.nan), raised


def _nearest(values: np.ndarray, missing: np.ndarray | None = None) -> np.ndarray:
    """Fill gaps from the closest known square."""
    missing = np.isnan(values) if missing is None else missing
    return values[tuple(ndimage.distance_transform_edt(missing, return_distances=False, return_indices=True))]


def _tilt(floor: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """The slope of the 2.5 m around every square (rise per cm along both axes), and whether it is an even slope."""
    around = np.lib.stride_tricks.sliding_window_view(np.pad(floor, 2, constant_values=np.nan), (5, 5)).reshape(*floor.shape, 25)
    a, b = (np.mgrid[-2:3, -2:3] * CELL).reshape(2, 25)
    rise = np.nan_to_num(around - floor[..., None], nan=np.inf)
    use = (np.abs(rise) <= 42 * np.maximum(np.abs(a), np.abs(b)) / CELL + 8).astype(float)
    z = np.where(use > 0, rise, 0.0)
    basis = np.stack([a, b, np.ones(25)]).astype(float)
    left = np.einsum("...n,in,jn->...ij", use, basis, basis) + np.eye(3) * 1e-6
    plane = np.linalg.solve(left, np.einsum("...n,in->...i", z, basis)[..., None])[..., 0]
    off = np.sqrt((use * (z - plane @ basis) ** 2).sum(axis=-1) / np.maximum(use.sum(axis=-1), 1))
    return plane[..., :2], (use.sum(axis=-1) >= 10) & (off <= 14)


def _ramps(floor: np.ndarray, inside: np.ndarray, measured: np.ndarray) -> np.ndarray:
    """Number the ramps and stairs, 0 for everything else. One ramp climbs in one direction, and is not a guess."""
    tilt, even = _tilt(floor)
    steep = inside & even & (np.hypot(*np.moveaxis(tilt, -1, 0)) >= SLOPE)
    steep = ndimage.binary_opening(ndimage.binary_closing(steep, np.ones((3, 3))) & inside, np.ones((3, 3)))
    way = np.arctan2(tilt[..., 1], tilt[..., 0])
    ids = np.arange(floor.size).reshape(floor.shape)
    links = []
    for one, two in ((np.s_[1:, :], np.s_[:-1, :]), (np.s_[:, 1:], np.s_[:, :-1])):
        turn = np.abs((way[one] - way[two] + np.pi) % (2 * np.pi) - np.pi)
        near = steep[one] & steep[two] & (turn < np.radians(35)) & (np.abs(floor[one] - floor[two]) <= STEP)
        links.append(np.column_stack([ids[one][near], ids[two][near]]))
    rows, cols = np.concatenate(links).T
    group = connected_components(coo_matrix((np.ones(len(rows)), (rows, cols)), shape=(floor.size,) * 2), directed=False)[1].reshape(floor.shape)
    found = np.zeros(floor.shape, int)
    for g in np.unique(group[steep]):
        spot = steep & (group == g)
        low, high = np.percentile(floor[spot], [5, 95])
        if spot.sum() * CELL**2 >= RAMP_SIZE and high - low >= RISE and measured[spot].mean() >= 0.5:
            found[spot] = found.max() + 1
    return found


def _label(floor: np.ndarray, inside: np.ndarray, measured: np.ndarray) -> tuple[np.ndarray, int]:
    """Number every surface. Ramps come first, up to the number returned."""
    label = _ramps(floor, inside, measured)
    ramps = int(label.max())
    label = _levels(label, floor, inside)
    while (pair := _to_join(label, floor, ramps)) is not None:
        label[label == pair[0]] = pair[1]
    label = _compact(label, ramps)
    # Rounder borders: each square goes with most of the squares around it.
    votes = np.stack([ndimage.uniform_filter((label == n).astype(float), 5) for n in range(1, label.max() + 1)])
    return np.where(inside, votes.argmax(axis=0) + 1, 0), ramps


def _levels(label: np.ndarray, floor: np.ndarray, inside: np.ndarray) -> np.ndarray:
    """Number the level floors. Each takes the squares around its most common height."""
    label, open_ = label.copy(), inside & (label == 0)
    while open_.any():
        steps = np.floor(floor[open_] / 20).astype(int)
        usual = (np.bincount(steps - steps.min()).argmax() + steps.min() + 0.5) * 20
        parts, count = ndimage.label(open_ & (np.abs(floor - usual) <= BAND))
        label[parts > 0] = parts[parts > 0] + label.max()
        open_ &= parts == 0
    return label


def _compact(label: np.ndarray, ramps: int) -> np.ndarray:
    known = np.unique(label[label > ramps])
    return np.where(label > ramps, np.searchsorted(known, label) + ramps + 1, label)


def _to_join(label: np.ndarray, floor: np.ndarray, ramps: int) -> tuple[int, int] | None:
    """The next surface that should become part of its neighbor: too small, or at the same height."""
    top = label.max() + 1
    size = np.bincount(label.ravel(), minlength=top) * CELL**2
    height = ndimage.median(floor, label, np.arange(top))
    pairs = []
    for one, two in ((np.s_[1:, :], np.s_[:-1, :]), (np.s_[:, 1:], np.s_[:, :-1])):
        a, b, step = label[one], label[two], np.abs(floor[one] - floor[two])
        differ = (a != b) & (a > 0) & (b > 0)
        pairs.append(np.column_stack([a[differ], b[differ], step[differ]]))
    pairs = np.concatenate(pairs)
    if not len(pairs):
        return None
    border: dict[tuple[int, int], list[float]] = {}
    for a, b, step in pairs.tolist():
        border.setdefault((int(min(a, b)), int(max(a, b))), []).append(step)
    best = None
    for (a, b), steps in border.items():
        if a <= ramps and b <= ramps:
            continue
        small, large = (a, b) if a > ramps and (b <= ramps or size[a] < size[b]) else (b, a)
        apart = float(np.median(steps))
        gap = abs(height[a] - height[b]) if large > ramps else np.inf
        tiny = size[small] < (SURFACE if apart < 150 else SURFACE / 2)
        if tiny or (gap < SAME and apart < SAME):
            worth = (size[small] if tiny else 1e12 + gap, apart / len(steps))
            if best is None or worth < best[0]:
                best = (worth, (small, large))
    return best[1] if best else None


def _grounds(shape: Shape, floor: np.ndarray, edge: MultiPolygon) -> list[Surface]:
    """Floors and ramps, without gaps between them."""
    label, ramps = _label(floor, ~np.isnan(floor), shape.guessed == 0)
    beyond = 6  # squares past the walls, so that the clean outline is covered everywhere
    wide = np.pad(label, beyond)
    wide = _nearest(wide, wide == 0)
    origin = (shape.origin[0] - beyond * CELL, shape.origin[1] - beyond * CELL)
    numbers = np.unique(wide)
    areas = _straight_borders(wide, numbers, origin, lines.walls_of(edge))
    x, y = _middles(shape)
    found = []
    for n, area in zip(numbers.tolist(), areas, strict=True):
        spot = label == n
        for part in _polygons(shapely.intersection(area, edge)):
            here = spot & shapely.contains_xy(part, x, y)
            here = here if here.sum() >= 12 else spot
            found.append(_surface(part, x[here], y[here], floor[here], ramp=n <= ramps))
    return found


def _straight_borders(label: np.ndarray, numbers: np.ndarray, origin: tuple[float, float], walls: list) -> list:
    """The area of every surface. Where two of them meet, there is one straight line instead of the edges of squares."""
    areas = [outline.polygons(label == n, origin, CELL) for n in numbers]
    frame = shapely.box(origin[0], origin[1], origin[0] + label.shape[0] * CELL, origin[1] + label.shape[1] * CELL)
    borders = shapely.union_all([a.boundary for a in areas]).difference(frame.boundary.buffer(1))
    drawn = [frame.exterior]
    for part in shapely.get_parts(shapely.line_merge(borders)):
        closed = part.is_ring and lines.ring(part.coords, BORDER)
        if closed:
            drawn.append(closed.exterior)
            continue
        made = lines.arc(part.coords, BORDER, beyond=2 * BORDER, walls=walls)
        ends = shapely.get_coordinates(part)[[0, -1]]
        # Short links to where the borders really meet, so that no surface stays open.
        drawn += [made, *(shapely.shortest_line(shapely.Point(end), made) for end in ends)]
    faces = [f for f in shapely.get_parts(shapely.polygonize([*shapely.get_parts(shapely.union_all(drawn))])) if f.area > 1]
    i, j = np.mgrid[: label.shape[0], : label.shape[1]]
    middles = shapely.points(origin[0] + (i.ravel() + 0.5) * CELL, origin[1] + (j.ravel() + 0.5) * CELL)
    face, square = shapely.STRtree(middles).query(faces, "contains")
    votes = np.zeros((len(faces), label.max() + 1))
    np.add.at(votes, (face, label.ravel()[square]), 1)
    belongs = votes.argmax(axis=1)
    # A sliver between two lines goes to the larger surface next to it.
    order = sorted(range(len(faces)), key=lambda f: faces[f].area)
    for f in order:
        if faces[f].area >= RAMP_SIZE and votes[f].any():
            break
        shared = np.zeros(votes.shape[1])
        for g in range(len(faces)):
            if g != f and faces[g].area > faces[f].area and faces[f].intersects(faces[g]):
                shared[belongs[g]] += faces[f].boundary.intersection(faces[g].boundary).length
        if shared.any():
            belongs[f] = shared.argmax()
    return [shapely.union_all([faces[f] for f in np.flatnonzero(belongs == n)]) for n in numbers]


def _surface(area: Polygon, x: np.ndarray, y: np.ndarray, z: np.ndarray, ramp: bool) -> Surface:
    """A plane through the measured heights. Floors stay level, unless they clearly lean."""
    middle = area.centroid
    basis = np.column_stack([x - middle.x, y - middle.y, np.ones(len(x))])
    plane = np.linalg.lstsq(basis, z, rcond=None)[0]
    level = float(np.median(z))
    leans = np.abs(z - basis @ plane).mean() < 0.6 * np.abs(z - level).mean() and np.abs(z - level).mean() > 15
    if ramp or leans:
        steep, way = np.hypot(*plane[:2]), np.arctan2(plane[1], plane[0])
        straight = np.round(way / (np.pi / 2)) * (np.pi / 2)
        way = straight if abs(way - straight) <= np.radians(20) else way  # stairs run along the walls
        return Surface("ramp" if ramp else "floor", area, float(plane[2]), (float(steep * np.cos(way)), float(steep * np.sin(way))))
    return Surface("floor", area, level)


# Things on top


def _blocks(shape: Shape, raised: np.ndarray, edge: MultiPolygon, grounds: list[Surface]) -> list[Surface]:
    """Big things that stand in the way. Pieces that touch at about the same height are one block."""
    parts, count = ndimage.label(~np.isnan(raised))
    pieces = [(outline.polygons(parts == n, shape.origin, CELL), float(np.median(raised[parts == n]))) for n in range(1, count + 1)]
    pieces += [(Polygon(b.corners), float(b.top)) for b in shape.boxes]
    pieces.sort(key=lambda p: -p[0].area)
    merged: list[tuple] = []
    for area, top in pieces:
        for k, (other, height) in enumerate(merged):
            if abs(top - height) <= SAME and other.distance(area) <= 60:
                merged[k] = (shapely.union(other.buffer(30, join_style="mitre"), area.buffer(30, join_style="mitre")).buffer(-30, join_style="mitre"), height)
                break
        else:
            merged.append((area, top))
    found = []
    for area, top in merged:
        for part in _polygons(shapely.intersection(_plain(area), edge)):
            middle = part.centroid
            below = next((s.at(middle.x, middle.y) for s in grounds if s.area.contains(middle)), top)
            if part.area >= BLOCK_SIZE and top - below >= BLOCK_HEIGHT:
                found.append(Surface("block", part, top))
    return sorted(found, key=lambda s: s.height)


def top_floor(shape: Shape, edge: MultiPolygon) -> tuple[np.ndarray, list[Surface]]:
    """The highest floor of every square, and the passages below it."""
    if not len(shape.upper):
        return shape.floor, []
    height = np.full(shape.floor.shape, np.nan)
    for i, j, z in sorted(shape.upper.tolist(), key=lambda u: u[2]):
        height[int(i), int(j)] = z
    parts, count = ndimage.label(ndimage.binary_closing(~np.isnan(height), np.ones((3, 3))) & ~np.isnan(shape.floor), np.ones((3, 3)))
    top, found = shape.floor.copy(), []
    for n in range(1, count + 1):
        spot = parts == n
        if spot.sum() * CELL**2 < SURFACE:
            continue
        # Nobody stands right at a wall, so a narrow strip is missing there. The floor goes up to the wall.
        to_wall = ndimage.binary_closing(np.pad(spot | np.isnan(shape.floor), 3, constant_values=True), np.ones((5, 5)))[3:-3, 3:-3]
        spot |= to_wall & ndimage.binary_dilation(spot, np.ones((3, 3)), iterations=2) & ~np.isnan(shape.floor)
        top[spot] = _nearest(np.where(spot, height, np.nan))[spot]
        for area in _polygons(shapely.intersection(_plain(outline.polygons(spot, shape.origin, CELL)), edge)):
            if area.area >= SURFACE / 2:
                found.append(Surface("below", area, float(np.median(shape.floor[spot]))))
    return top, found


def _plain(area) -> Polygon:
    """A rectangle if it nearly is one, otherwise a shape with few corners."""
    whole = max(_polygons(area), key=lambda p: p.area)
    whole = Polygon(whole.exterior)
    return _box(whole, 0.7) or lines.ring(whole.exterior.coords, LIMIT) or whole.simplify(80)
