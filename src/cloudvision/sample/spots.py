"""Useful places on a map, found from its shape alone, and the ones each player prefers."""

from __future__ import annotations

import math
from collections.abc import Iterable
from dataclasses import dataclass
from functools import cache
from random import Random

from .arena import Arena

MID = "mid"


@dataclass(frozen=True)
class Place:
    """A spot a player stands on, exact to the centimeter."""

    point: int
    at: tuple[float, float, float]


class Spots:
    """Pools of points per purpose and area. An area is a site or "mid"."""

    def __init__(self, arena: Arena):
        self.arena = arena
        rng = Random(arena.name)
        attack, defense = arena.spawns["attack"], arena.spawns["defense"]
        middle = arena.route(attack, defense)
        self.pools: dict[tuple[str, str], list[int]] = {
            ("lobby", MID): self._near(rng, middle, 0.24, 5, 5),
            ("way", MID): self._near(rng, middle, 0.36, 4, 5),
            ("door", MID): self._near(rng, middle, 0.48, 5, 5),
            ("hold", MID): self._near(rng, middle, 0.78, 7, 5),
        }
        self.front: dict[str, int] = {MID: _along(middle, 0.55)}
        """Where attackers come from."""
        self.rear: dict[str, int] = {MID: _along(middle, 0.7)}
        """Where defenders come from."""
        self.side: dict[str, int] = {}
        """The way in from mid."""
        centers = arena.points[middle[int(len(middle) * 0.3) : int(len(middle) * 0.7)]]
        lane = frozenset(i for i, p in enumerate(arena.points) if min(abs(centers[:, :2] - p[:2]).max(axis=1)) < 10)
        # With three sites the ways part later. Closer to the spawn, a spot on the way to A still counts as mid.
        waiting = 0.42 if len(arena.sites) == 3 else 0.33
        for site, center in arena.sites.items():
            way_in = arena.route(attack, center, avoid=lane)  # each site has its own lane besides mid
            way_back = arena.route(defense, center)
            from_mid = arena.route(_along(middle, 0.48), center)
            self.front[site], self.rear[site], self.side[site] = _along(way_in, 0.76), _along(way_back, 0.72), _along(from_mid, 0.62)
            on_site = sorted(set(arena.around(center, 3, 19)) - set(arena.around(self.front[site], 0, 9)))
            plant = _pick(rng, arena.around(center, 0, 5), 4, 2.5, arena)
            lobby = self._near(rng, way_in, waiting, 8, 7)
            way = self._near(rng, way_in, 0.48, 5, 6)
            hidden = [i for i in on_site if not self._sees_any(i, lobby + way)]
            seen = arena.sees(arena.points[on_site], arena.points[[plant[0]] * len(on_site)])
            self.pools |= {
                ("lobby", site): lobby,
                ("way", site): way,
                ("door", site): self._near(rng, way_in, 0.66, 5, 7),
                ("side", site): self._near(rng, from_mid, 0.45, 5, 4),
                ("entry", site): _pick(rng, arena.around(center, 2, 13), 8, 4, arena),
                ("plant", site): plant,
                ("post", site): _pick(rng, [i for i, ok in zip(on_site, seen, strict=True) if ok] + arena.around(self.front[site], 0, 7), 9, 4, arena),
                ("hold", site): _pick(rng, hidden or on_site, 9, 4, arena),
                ("back", site): self._near(rng, way_back, 0.62, 6, 5),
            }

    def _sees_any(self, point: int, others: list[int]) -> bool:
        p = self.arena.points
        return bool(self.arena.sees(p[[point] * len(others)], p[others]).any())

    def _near(self, rng: Random, way: list[int], part: float, radius: float, count: int) -> list[int]:
        return _pick(rng, self.arena.around(_along(way, part), 0, radius), count, 2, self.arena)


def _along(way: list[int], part: float) -> int:
    return way[int((len(way) - 1) * part)]


def _pick(rng: Random, points: Iterable[int], count: int, apart: float, arena: Arena) -> list[int]:
    """Some of these points, not too close to each other."""
    found: list[int] = []
    points = sorted(set(points))
    for i in rng.sample(points, len(points)):
        if all(math.dist(arena.points[i], arena.points[j]) >= apart for j in found):
            found.append(i)
            if len(found) == count:
                break
    return found


@cache
def spots_of(arena: Arena) -> Spots:
    return Spots(arena)


class Habits:
    """The places and throws one player comes back to in every match."""

    def __init__(self, name: str, spots: Spots):
        self.name, self.spots = name, spots
        self._known: dict[tuple[str, str], list[Place]] = {}

    def place(self, rng: Random, kind: str, area: str) -> Place:
        """Mostly the favorite place, sometimes one of two others."""
        own = self._known.get((kind, area))
        if own is None:
            own = self._known[kind, area] = self._learn(kind, area)
        return rng.choices(own, (6, 3, 1)[: len(own)])[0]

    def _learn(self, kind: str, area: str) -> list[Place]:
        rng = Random(f"{self.name}/{kind}/{area}")
        pool = self.spots.pools[kind, area]
        found = []
        for i in rng.sample(pool, min(3, len(pool))):
            right, up, z = self.spots.arena.points[i].tolist()
            found.append(Place(i, (right + rng.uniform(-0.3, 0.3), up + rng.uniform(-0.3, 0.3), z)))
        return found

    def aim(self, rng: Random, ability: str, start: tuple[float, float, float], target: int, lob: bool) -> tuple[float, float, float]:
        """Where to look for a throw from here. The same throw looks almost the same every time."""
        own = Random(f"{self.name}/{ability}/{round(start[0])}/{round(start[1])}/{target}")
        to = self.spots.arena.points[target]
        right, up = to[0] + own.uniform(-1.5, 1.5) - start[0], to[1] + own.uniform(-1.5, 1.5) - start[1]
        far = math.hypot(right, up) or 1.0
        sloppy = 0.09 if rng.random() < 0.2 else 0.008
        turn = math.atan2(up, right) + rng.gauss(0, sloppy)
        tilt = (own.uniform(0.1, 0.25) + min(far, 40) / 90 if lob else (to[2] - start[2]) / far * 0.5) + rng.gauss(0, sloppy)
        return math.cos(turn) * math.cos(tilt), math.sin(turn) * math.cos(tilt), math.sin(tilt)
