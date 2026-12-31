"""Straight walls from a jagged edge.

The edge of the known floor follows small squares, so a diagonal wall looks like stairs.
Walls are straight, so each stretch of edge becomes one line, and never moves further than
`LIMIT` from where it was measured.
"""

from __future__ import annotations

from dataclasses import dataclass
from itertools import pairwise

import numpy as np
import shapely
from shapely import LinearRing, MultiPolygon, Polygon

LIMIT = 50.0
"""cm. A straightened wall stays this close to the measured edge."""
CORNER = 36.0
"""cm. A stretch of edge that strays less than this from a line counts as one wall."""
TURN = 18.0
"""Degrees. Walls this close to a multiple of 45 degrees are turned to it, if the limit allows."""


def polygons(mask: np.ndarray, origin: tuple[float, float], cell: float) -> MultiPolygon:
    """The exact outline of all marked squares, with holes."""
    boxes = []
    for i, row in enumerate(mask):
        edge = np.flatnonzero(np.diff(np.concatenate([[0], row.astype(np.int8), [0]])))
        for a, b in edge.reshape(-1, 2):
            boxes.append((origin[0] + i * cell, origin[1] + a * cell, origin[0] + (i + 1) * cell, origin[1] + b * cell))
    union = shapely.union_all(shapely.box(*np.array(boxes, float).reshape(-1, 4).T))
    return union if isinstance(union, MultiPolygon) else MultiPolygon([union] if union.area else [])


def straighten(shape: MultiPolygon, smallest_hole: float = 0.5e4, corner: float = CORNER, limit: float = LIMIT) -> MultiPolygon:
    """Straight walls for every outline and hole. Holes smaller than this (in square cm) are noise."""
    done = []
    for one in shape.geoms:
        outside = Polygon(_ring(one.exterior, corner, limit))
        holes = [Polygon(_ring(h, corner, limit)) for h in one.interiors if Polygon(h).area >= smallest_hole]
        done.append(outside.difference(shapely.union_all(holes)) if holes else outside)
    union = shapely.union_all(done)
    parts = shapely.get_parts(union)
    return MultiPolygon([p for p in parts if p.geom_type == "Polygon" and p.area > 0])


@dataclass
class _Wall:
    """One stretch of edge as a line: a point on it, its direction, and how long the stretch is."""

    middle: np.ndarray
    angle: float
    length: float
    start: np.ndarray
    end: np.ndarray

    @property
    def way(self) -> np.ndarray:
        return np.array([np.cos(self.angle), np.sin(self.angle)])

    def foot(self, point: np.ndarray) -> np.ndarray:
        """The closest place on this line."""
        return self.middle + self.way * np.dot(point - self.middle, self.way)

    def meets(self, other: _Wall) -> np.ndarray | None:
        a, b = self.way, other.way
        cross = a[0] * b[1] - a[1] * b[0]
        if abs(cross) < np.sin(np.radians(20)):
            return None
        gap = other.middle - self.middle
        return self.middle + a * (gap[0] * b[1] - gap[1] * b[0]) / cross


def _ring(ring: LinearRing, corner: float, limit: float) -> LinearRing:
    points = np.array(ring.coords)[:-1]
    corners = _corners(points, corner)
    if len(corners) < 3:
        return ring
    walls = _join([_fit(points, a, b, corner) for a, b in zip(corners, corners[1:] + corners[:1], strict=True)], corner)
    for candidate in (_connect(walls, limit), points[corners]):
        if len(candidate) >= 3:
            made = LinearRing(candidate)
            if made.is_valid and made.is_simple and _strays(made, ring) <= limit:
                return made
    return LinearRing(shapely.simplify(ring, corner / 2, preserve_topology=True).coords)


def _corners(points: np.ndarray, corner: float) -> list[int]:
    """Where the edge really turns (Douglas-Peucker on a closed line)."""
    first = int(np.argmin(points.sum(axis=1)))
    furthest = int(np.argmax(np.hypot(*(points - points[first]).T)))
    a, b = sorted((first, furthest))
    n = len(points)
    keep = {a, b}
    todo = [(a, b), (b, a + n)]
    while todo:
        s, e = todo.pop()
        if e - s < 2:
            continue
        between = points[np.arange(s + 1, e) % n]
        off = _distance(between, points[s % n], points[e % n])
        worst = int(off.argmax())
        if off[worst] > corner:
            middle = s + 1 + worst
            keep.add(middle % n)
            todo += [(s, middle), (middle, e)]
    return sorted(keep)


def _distance(points: np.ndarray, a: np.ndarray, b: np.ndarray) -> np.ndarray:
    line = b - a
    length = np.hypot(*line)
    if length == 0:
        return np.hypot(*(points - a).T)
    along = np.clip((points - a) @ line / length**2, 0, 1)
    return np.hypot(*(points - a - along[:, None] * line).T)


def _fit(points: np.ndarray, a: int, b: int, corner: float) -> _Wall:
    """The line through the middle of the stairs between two corners."""
    n = len(points)
    part = points[np.arange(a, b + 1 if b > a else b + n + 1) % n]
    middles, weights = (part[1:] + part[:-1]) / 2, np.hypot(*(part[1:] - part[:-1]).T)
    middle = np.average(middles, axis=0, weights=weights)
    chord = part[-1] - part[0]
    length, angle = float(np.hypot(*chord)), float(np.arctan2(chord[1], chord[0]))
    near = np.round(angle / (np.pi / 4)) * (np.pi / 4)
    turn = abs(angle - near)
    if turn <= np.radians(TURN) and length / 2 * np.sin(turn) <= corner:
        angle = float(near)
    return _Wall(middle, angle, length, part[0], part[-1])


def _join(walls: list[_Wall], corner: float) -> list[_Wall]:
    """Neighboring stretches that lie on one line become one wall."""
    changed = True
    while changed and len(walls) > 3:
        changed = False
        for k in range(len(walls)):
            one, two = walls[k], walls[(k + 1) % len(walls)]
            turn = abs((one.angle - two.angle + np.pi) % (2 * np.pi) - np.pi)
            offset = abs(np.dot(two.middle - one.middle, [-one.way[1], one.way[0]]))
            if turn < 0.02 and offset <= corner * 0.7:
                total = one.length + two.length
                middle = (one.middle * one.length + two.middle * two.length) / total
                merged = _Wall(middle, one.angle, total, one.start, two.end)
                rest = [w for i, w in enumerate(walls) if i not in (k, (k + 1) % len(walls))]
                walls = [*rest, merged] if (k + 1) % len(walls) == 0 else [*walls[:k], merged, *walls[k + 2 :]]
                changed = True
                break
    return walls


def _connect(walls: list[_Wall], limit: float) -> np.ndarray:
    """Walls meet at a corner. Parallel walls get a short step between them."""
    points: list[np.ndarray] = []
    for one, two in pairwise([*walls, walls[0]]):
        corner = one.meets(two)
        if corner is not None and np.hypot(*(corner - one.end)) <= limit * 1.4:
            points.append(corner)
        else:
            points += [one.foot(one.end), two.foot(two.start)]
    return np.array(points)


def _strays(made: LinearRing, measured: LinearRing) -> float:
    return shapely.hausdorff_distance(shapely.segmentize(made, 20), shapely.segmentize(measured, 20))
