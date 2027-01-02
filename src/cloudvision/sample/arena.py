"""The ground the made-up matches are played on: where players can walk and what they can see.

`foundry()` is our own made-up map. `from_file()` turns the finished file of a real map into an `Arena`,
so the matches of the public demo can be played on a map that the judges know.
"""

from __future__ import annotations

import heapq
from dataclasses import dataclass
from functools import cache
from pathlib import Path

import numpy as np

from ..store import read_json

CELL = 1.0
"""Meters between two points a player can stand on."""
SIGHT = 42.0
"""Meters. Fights further away than this don't happen on a map this small."""
STEP_UP = 0.6
JUMP_UP = 1.7
CORNER = (-5000.0, -5000.0)
"""Where our own drawing starts on GRID's x and y, in centimeters."""
SPAWNS = {"haven": {"attack": (15, -20), "defense": (32, -133)}}
"""Where the teams start on real maps, by GRID's x and y in meters. The middle of where they stood at the start of rounds in 60 matches."""
Levels = dict[tuple[int, int], list[tuple[float, bool]]]
"""The heights to stand on in each cell, and if that is a box."""


@dataclass(frozen=True)
class Patch:
    """A flat or sloped piece of floor. Right and up are meters on the drawing."""

    corners: tuple[tuple[float, float], ...]
    height: tuple[float, float, float]  # start, per meter to the right, per meter up
    box: bool = False


def room(right0: float, up0: float, right1: float, up1: float, z: float = 0.0, cut: float = 0.0, box: bool = False) -> Patch:
    """A flat room, optionally with its corners cut off."""
    r0, u0, r1, u1, c = right0, up0, right1, up1, cut
    corners = ((r0 + c, u0), (r1 - c, u0), (r1, u0 + c), (r1, u1 - c), (r1 - c, u1), (r0 + c, u1), (r0, u1 - c), (r0, u0 + c))
    return Patch(corners if c else ((r0, u0), (r1, u0), (r1, u1), (r0, u1)), (z, 0.0, 0.0), box)


def ramp(right0: float, up0: float, right1: float, up1: float, z0: float, z1: float, along: str) -> Patch:
    """A sloped corridor, from z0 at its left or lower end to z1 at the other."""
    corners = ((right0, up0), (right1, up0), (right1, up1), (right0, up1))
    if along == "right":
        slope = (z1 - z0) / (right1 - right0)
        return Patch(corners, (z0 - slope * right0, slope, 0.0))
    slope = (z1 - z0) / (up1 - up0)
    return Patch(corners, (z0 - slope * up0, 0.0, slope))


class Arena:
    """Points to stand on, the ways between them, and lines of sight. All in meters."""

    def __init__(
        self, name: str, levels: Levels, sites: dict[str, tuple[float, float]], spawns: dict[str, tuple[float, float]],
        patches: list[Patch] | None = None, corner: tuple[float, float] = CORNER,
    ):
        self.name, self.corner = name, corner
        self.patches = patches or []
        """What the map was drawn from. A real map has none."""
        self.points = np.array([[(c + 0.5) * CELL, (r + 0.5) * CELL, z] for (c, r), hs in levels.items() for z, _ in hs])
        self._index: dict[tuple[int, int], list[int]] = {}
        boxes = []
        for i, (cell, box) in enumerate((cell, b) for cell, hs in levels.items() for _, b in hs):
            self._index.setdefault(cell, []).append(i)
            boxes.append(box)
        self.size = tuple(int(n) + 2 for n in (self.points[:, :2].max(axis=0) / CELL))
        self._solid = np.ones(self.size, bool)
        for cell, ids in self._index.items():
            self._solid[cell] = any(boxes[i] for i in ids)
        self.ways = self._connect(boxes)
        self.sites = {s: self.closest(*at) for s, at in sites.items()}
        self.spawns = {s: self.closest(*at) for s, at in spawns.items()}

    def _connect(self, boxes: list[bool]) -> list[list[tuple[int, float]]]:
        """Join neighboring points. Paths keep a little away from walls, like players do."""
        ways: list[list[tuple[int, float]]] = [[] for _ in self.points]
        for (c, r), ids in self._index.items():
            crowded = sum((c + dc, r + dr) not in self._index for dc in (-1, 0, 1) for dr in (-1, 0, 1))
            for dc, dr in ((1, 0), (0, 1), (1, 1), (1, -1)):
                if dc and dr and not ((c + dc, r) in self._index and (c, r + dr) in self._index):
                    continue
                for i in ids:
                    for j in self._index.get((c + dc, r + dr), ()):
                        rise = abs(self.points[i][2] - self.points[j][2])
                        hop = boxes[i] or boxes[j]
                        if rise <= (JUMP_UP if hop else STEP_UP):
                            cost = (1.414 if dc and dr else 1.0) * CELL * (1.5 if crowded else 1.0) + (2.5 if hop else 0.0)
                            ways[i].append((j, cost))
                            ways[j].append((i, cost))
        return ways

    def closest(self, right: float, up: float, z: float | None = None) -> int:
        """The point to stand on that is closest to this place."""
        gap = np.hypot(self.points[:, 0] - right, self.points[:, 1] - up)
        if z is not None:
            gap = gap + np.abs(self.points[:, 2] - z)
        return int(gap.argmin())

    @cache  # noqa: B019 - an arena lives as long as the program
    def ways_to(self, target: int, avoid: frozenset[int] = frozenset()) -> tuple[np.ndarray, np.ndarray]:
        """Walking distance from every point to this one, and the next point on the way."""
        far = [np.inf] * len(self.points)
        step = [target] * len(self.points)
        far[target] = 0.0
        todo = [(0.0, target)]
        while todo:
            d, i = heapq.heappop(todo)
            if d > far[i]:
                continue
            for j, cost in self.ways[i]:
                if d + cost < far[j] and j not in avoid:
                    far[j], step[j] = d + cost, i
                    heapq.heappush(todo, (d + cost, j))
        return np.array(far), np.array(step)

    def route(self, start: int, target: int, avoid: frozenset[int] = frozenset()) -> list[int]:
        """All points passed on the way from one point to another. Avoids an area if there is another way."""
        far, step = self.ways_to(target, avoid)
        if np.isinf(far[start]):
            _, step = self.ways_to(target)
        way = [start]
        while way[-1] != target:
            way.append(int(step[way[-1]]))
        return way

    def path(self, start: int, target: int) -> np.ndarray:
        """The way from one point to another as a line with rounded corners."""
        line = self.points[self.route(start, target)]
        if len(line) > 4:
            wide = np.vstack([line[:1], line[:1], line, line[-1:], line[-1:]])
            line = np.vstack([line[:1], sum(wide[k : k + len(line)] for k in range(5))[1:-1] / 5, line[-1:]])
        return line

    def sees(self, one: np.ndarray, other: np.ndarray) -> np.ndarray:
        """For each pair of places: is the straight line between them free of walls and boxes?"""
        steps = np.linspace(0.0, 1.0, 50)[1:-1, None, None]
        line = one[None, :, :2] + (other - one)[None, :, :2] * steps
        reach = np.hypot(*(other - one)[:, :2].T)
        cells = np.clip((line / CELL).astype(int), 0, np.array(self.size) - 1)
        blocked = self._solid[cells[..., 0], cells[..., 1]]
        # A player on a box or right behind it can still see over its edge.
        along = steps[:, :, 0] * reach
        blocked &= (along > 1.5) & (reach - along > 1.5)
        return ~blocked.any(axis=0) & (reach < SIGHT)

    def around(self, point: int, nearest: float, furthest: float) -> list[int]:
        """Points within this walking distance."""
        far, _ = self.ways_to(point)
        return [int(i) for i in np.flatnonzero((far >= nearest) & (far <= furthest))]

    @property
    def bounds(self) -> tuple[float, float, float, float]:
        low, high = self.points[:, :2].min(axis=0) - 5, self.points[:, :2].max(axis=0) + 5
        return (*low.tolist(), *high.tolist())


def drawn(name: str, patches: list[Patch], sites: dict[str, tuple[float, float]], spawns: dict[str, tuple[float, float]]) -> Arena:
    """A map from our own drawing."""
    levels: Levels = {}
    for patch in patches:
        for cell, z in _cells(patch):
            here = levels.setdefault(cell, [])
            if patch.box:
                here[:] = [(h, b) for h, b in here if h > z]  # nobody stands inside a box
                here.append((z, True))
            elif all(abs(z - h) > STEP_UP for h, _ in here):
                here.append((z, False))
    return Arena(name, levels, sites, spawns, patches)


@cache
def from_file(path: Path) -> Arena:
    """A finished map file as the ground to play on. Upper floors over other floors are left out, and so is ground that nobody can walk to."""
    file = read_json(path)
    rows, columns = file["size"]
    x0, y0 = file["origin"]
    each = round(CELL * 100 / file["cell"])
    floor = np.array([np.nan if z is None else z for z in file["floor"]], float).reshape(rows, columns)
    levels: Levels = {}
    for r in range(rows // each):
        for c in range(columns // each):
            squares = floor[r * each : (r + 1) * each, c * each : (c + 1) * each]
            known = squares[~np.isnan(squares)]
            if len(known) > squares.size / 2:
                levels[c, r] = [(float(np.median(known)) / 100, False)]

    def on_drawing(x: float, y: float) -> tuple[float, float]:
        return (y - y0) / 100, (x - x0) / 100

    sites = {s["name"]: on_drawing(*s["pos"]) for s in file["sites"]}
    spawns = {side: on_drawing(x * 100, y * 100) for side, (x, y) in SPAWNS[file["map"]].items()}
    whole = Arena(file["map"], levels, sites, spawns, corner=(x0, y0))
    far, _ = whole.ways_to(whole.spawns["attack"])
    reached = {(int(right / CELL), int(up / CELL)) for right, up, _ in whole.points[np.isfinite(far)]}
    return Arena(file["map"], {cell: here for cell, here in levels.items() if cell in reached}, sites, spawns, corner=(x0, y0))


def _cells(patch: Patch):
    """All cells whose center lies in the patch, with their height."""
    xs, ys = zip(*patch.corners, strict=True)
    start, right, up = patch.height
    for c in range(int(min(xs) // CELL), int(max(xs) // CELL) + 1):
        for r in range(int(min(ys) // CELL), int(max(ys) // CELL) + 1):
            x, y = (c + 0.5) * CELL, (r + 0.5) * CELL
            turns = [(x2 - x1) * (y - y1) - (y2 - y1) * (x - x1) for (x1, y1), (x2, y2) in zip(patch.corners, patch.corners[1:] + patch.corners[:1], strict=True)]
            if min(turns) >= 0:
                yield (c, r), start + right * x + up * y


NAMES: dict[str, dict[str, tuple[float, float]]] = {
    "foundry": {
        "Attacker Spawn": (50, 8), "A Lobby": (20, 24), "B Lobby": (79, 22), "Mid Bottom": (46, 24), "Mid": (50, 48), "Mid Top": (55, 76),
        "A Main": (14, 44), "A Site": (20, 72), "A Short": (38, 59), "A Link": (30, 87),
        "B Main": (86, 43), "B Site": (82, 70), "B Short": (61, 62), "B Stairs": (69, 80), "B Link": (76, 88), "Defender Spawn": (50, 96),
    },
}
"""What players call the places of our own maps. Right and up in meters."""


@cache
def foundry() -> Arena:
    """Our own map: a raised A site behind two ramps, a B site under a balcony, and a mid lane."""
    return drawn(
        "foundry",
        [
            room(36, 2, 64, 16, cut=3),  # attacker spawn
            room(8, 16, 34, 32, cut=2),  # A lobby
            room(28, 10, 40, 18),
            room(66, 14, 92, 30, cut=2),  # B lobby
            room(60, 9, 72, 16),
            room(42, 14, 50, 36),  # mid, from bottom to top
            room(40, 34, 60, 62, cut=4),
            room(51, 60, 59, 92),
            ramp(10, 30, 18, 60, 0, 2, "up"),  # A main
            room(7, 58, 33, 84, z=2, cut=3),  # A site
            ramp(32, 56, 43, 63, 2, 0, "right"),  # A short
            ramp(20, 83, 40, 91, 2, 0, "right"),  # A link
            room(82, 28, 90, 60),  # B main
            room(66, 57, 93, 84, cut=2),  # B site
            room(57, 58, 68, 66),  # B short, passes under the balcony
            room(60, 84, 86, 92),  # B link
            ramp(66, 72, 73, 85, 4, 0, "up"),  # stairs to the balcony
            room(62, 57, 73, 73, z=4),  # balcony
            room(34, 88, 66, 102, cut=3),  # defender spawn
            room(17, 69, 20, 72, z=3.5, box=True),
            room(26, 76, 28, 78, z=3.2, box=True),
            room(80, 68, 83, 71, z=1.5, box=True),
            room(88, 76, 90, 79, z=1.2, box=True),
            room(47, 45, 53, 48, z=1.4, box=True),
        ],
        sites={"A": (20, 74), "B": (81, 74)},
        spawns={"attack": (50, 8), "defense": (50, 96)},
    )


ARENAS = {"foundry": foundry}


def arena_on(map_file: Path | None) -> Arena:
    """Our own map, or the real one in this file."""
    return from_file(map_file) if map_file else foundry()
