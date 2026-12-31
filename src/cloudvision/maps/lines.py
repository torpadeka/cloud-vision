"""The fewest straight lines that still follow a measured edge.

An edge is cut into stretches. Each stretch becomes one line, upright or level if possible. A line
costs something, and so does every bit of area between the line and the edge. The cheapest
combination wins, so a corner is only drawn if it is really there.
"""

from __future__ import annotations

import numpy as np
import shapely
from shapely import LineString, Polygon

SAMPLE = 50
"""cm between two samples of the edge."""
WAYS = np.arange(0, 360, 5)
"""Degrees. The directions in which a line can go."""
PRICE = np.select([WAYS % 90 == 0, WAYS % 45 == 0], [0.7e4, 1.4e4], 2.2e4)
"""Square cm. A line is only added if it saves at least this much area."""
TURN = 25
"""Degrees. Two lines that meet differ at least this much."""
SHARP = 3e4
"""Square cm. The price of a corner sharper than about 80 degrees. Rooms rarely have one, noise often does."""


def ring(points, limit: float, price: float = 1.0) -> Polygon | None:
    """A closed edge. None if fewer than three lines fit."""
    around = np.asarray(points, float)
    if np.allclose(around[0], around[-1]):
        around = around[:-1]
    around = _dense(np.vstack([around, around[:1]]))[:-1]
    if len(around) < 6:
        return None
    # Any start is a corner in the result, so the second try starts at a corner of the first.
    around = np.roll(around, -int(np.argmin(around.sum(axis=1))), axis=0)
    for _ in range(2):
        cuts, lines = _fit(np.vstack([around, around[:1]]), limit, price)
        if len(lines) < 3:
            return None
        around = np.roll(around, -cuts[len(cuts) // 2], axis=0)
    cuts, lines = _fit(np.vstack([around, around[:1]]), limit, price)
    if len(lines) > 3 and _apart(lines[0][1], lines[-1][1]) < TURN:
        lines = lines[:-1]
    corners = [_meet(a, b) for a, b in zip(lines, lines[1:] + lines[:1], strict=True)]
    if len(corners) < 3 or any(c is None for c in corners):
        return None
    made = Polygon(corners)
    return made if made.is_valid and made.area > 0 else None


def arc(points, limit: float, beyond: float = 0.0, price: float = 1.0, walls: list | None = None) -> LineString:
    """An open edge. Both ends go on a bit, so that they reach the next line."""
    dense = _dense(np.asarray(points, float))
    if len(dense) < 3:
        return LineString(points)
    _, lines = _fit(dense, limit, price)
    if walls:
        lines = [_onto(line, walls) for line in lines]
    corners = [c for a, b in zip(lines, lines[1:], strict=False) if (c := _meet(a, b)) is not None]
    first, last = _foot(dense[0], lines[0]), _foot(dense[-1], lines[-1])
    made = [first, *corners, last]
    for end, to in ((0, 1), (-1, -2)):
        step = made[end] - made[to]
        if (length := np.hypot(*step)) > 1:
            made[end] = made[end] + step / length * beyond
    return LineString(made)


def walls_of(area) -> list[tuple[int, float, float, float]]:
    """Upright and level walls: 0 or 1 for the axis they keep, its value, and where they start and end."""
    found = []
    for part in shapely.get_parts(shapely.get_rings(area)):
        p = np.array(part.coords)
        for a, b in zip(p[:-1], p[1:], strict=True):
            for axis in (0, 1):
                if abs(a[axis] - b[axis]) < 1 and abs(a[1 - axis] - b[1 - axis]) >= 100:
                    found.append((axis, float(a[axis]), *sorted((float(a[1 - axis]), float(b[1 - axis])))))
    return found


def _onto(line, walls, near: float = 60):
    """A border that runs almost along a wall continues that wall."""
    middle, way, low, high = line
    if way % 90:
        return line
    axis = 1 if way == 0 else 0
    close = [abs(w[1] - middle[axis]) for w in walls if w[0] == axis and w[2] < high + 300 and w[3] > low - 300]
    values = [w[1] for w in walls if w[0] == axis and w[2] < high + 300 and w[3] > low - 300]
    if not close or min(close) > near:
        return line
    moved = middle.copy()
    moved[axis] = values[int(np.argmin(close))]
    return moved, way, low, high


def _dense(points: np.ndarray) -> np.ndarray:
    line = LineString(points)
    count = max(int(round(line.length / SAMPLE)), 2)
    return shapely.get_coordinates(line.interpolate(np.linspace(0, 1, count + 1), normalized=True))


def _fit(points: np.ndarray, limit: float, price: float):
    """Where to cut, and one line (a point on it, its direction, its start and end along it) per stretch."""
    center = points.mean(axis=0)
    middles = (points[1:] + points[:-1]) / 2 - center
    share = np.hypot(*(points[1:] - points[:-1]).T).mean() / SAMPLE
    ways = np.radians(WAYS)
    off = middles @ np.stack([-np.sin(ways), np.cos(ways)])
    n, w = off.shape
    one, two = np.vstack([np.zeros((1, w)), off.cumsum(axis=0)]), np.vstack([np.zeros((1, w)), (off**2).cumsum(axis=0)])
    best, enter = np.full((n + 1, w), np.inf), np.full((n + 1, w), np.inf)
    came, before = np.zeros((n + 1, w), int), np.full((n + 1, w), -1)
    enter[0] = 0
    apart = np.abs(WAYS[:, None] - WAYS[None])
    apart = np.minimum(apart, 360 - apart)
    corner = np.where((apart < TURN) | (apart > 180 - TURN), np.inf, np.where(apart > 100, SHARP, 0)) * 1.0
    ahead = (points - center) @ np.stack([np.cos(ways), np.sin(ways)])
    for j in range(1, n + 1):
        start = max(0, j - 700)
        back = off[start:j][::-1]
        wide = (np.maximum.accumulate(back) - np.minimum.accumulate(back))[::-1]
        length = np.arange(j - start, 0, -1)[:, None]
        area = np.maximum(two[j] - two[start:j] - (one[j] - one[start:j]) ** 2 / length, 0) * share
        cost = enter[start:j] + np.where((wide / 2 <= limit) & (ahead[j] > ahead[start:j]), area, np.inf)
        pick = cost.argmin(axis=0)
        best[j], came[j] = cost[pick, np.arange(w)] + PRICE * price, pick + start
        options = corner + best[j]
        before[j], enter[j] = options.argmin(axis=1), options.min(axis=1)
    cuts, lines, j, d = [], [], n, int(best[n].argmin())
    while j > 0:
        i = came[j, d]
        part = middles[i:j]
        middle, way = part.mean(axis=0), float(WAYS[d] % 180)
        if WAYS[d] % 45 and len(part) > 4:
            turn = np.linalg.svd(part - middle, full_matrices=False)[2][0]
            free = float(np.degrees(np.arctan2(turn[1], turn[0])) % 180)
            way = free if _apart(free, way) <= 5 else way
        along = (part + center) @ [np.cos(np.radians(way)), np.sin(np.radians(way))]
        lines.append((middle + center, way, float(along.min()), float(along.max())))
        cuts.append(int(i))
        d, j = int(before[i, d]), i
    return cuts[::-1], lines[::-1]


def _apart(a: float, b: float) -> float:
    gap = abs(a - b) % 180
    return min(gap, 180 - gap)


def _way(line) -> np.ndarray:
    return np.array([np.cos(np.radians(line[1])), np.sin(np.radians(line[1]))])


def _meet(one, two) -> np.ndarray | None:
    a, b = _way(one), _way(two)
    cross = a[0] * b[1] - a[1] * b[0]
    if abs(cross) < 0.2:
        return None
    gap = two[0] - one[0]
    return one[0] + a * (gap[0] * b[1] - gap[1] * b[0]) / cross


def _foot(point: np.ndarray, line) -> np.ndarray:
    way = _way(line)
    return line[0] + way * np.dot(point - line[0], way)
