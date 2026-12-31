"""The finished file of a map. It holds shape, sites, areas and test results, and no match content."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy import ndimage
from shapely import MultiPolygon, Polygon

from ..store import Store, read_json
from .areas import BETWEEN, Areas, Site, haven
from .shape import CELL, Box, Shape

FORMAT = 3


@dataclass(frozen=True)
class GameMap:
    name: str
    made_up: bool
    games: int
    shape: Shape
    areas: Areas
    check: dict
    places: list[str]
    _place: list[int]

    def place_number(self, x: float, y: float) -> int | None:
        """Which entry of `places` this spot belongs to, or None."""
        i, j = self.shape.square(x, y)
        rows, cols = self.shape.floor.shape
        if self._place and 0 <= i < rows and 0 <= j < cols and self._place[i * cols + j] >= 0:
            return self._place[i * cols + j]
        return None

    def place(self, x: float, y: float) -> str | None:
        """The name of a place, or "near A" without a list of names."""
        if (number := self.place_number(x, y)) is not None:
            return self.places[number]
        site = self.areas.nearest_site(x, y) if self.areas.sites else BETWEEN
        return None if site == BETWEEN else f"near {site}"


def pack(name: str, made_up: bool, games: int, shape: Shape, areas: Areas, check: dict) -> dict:
    """Turn a map into plain numbers. Heights are whole centimeters, distances whole meters."""
    inside = ~np.isnan(shape.floor)
    area_names, area = _area_squares(areas, shape, inside)
    return {
        "format": FORMAT,
        "map": name,
        "madeUp": made_up,
        "games": games,
        "cell": CELL,
        "origin": [round(v) for v in shape.origin],
        "size": list(shape.floor.shape),
        "floor": _numbers(shape.floor, inside),
        "guessed": shape.guessed.ravel().tolist(),
        "upper": [[int(i), int(j), round(z)] for i, j, z in shape.upper.tolist()],
        "boxes": [{"corners": np.round(b.corners).astype(int).tolist(), "top": round(b.top), "base": round(b.base)} for b in shape.boxes],
        "outline": [np.round(np.array(ring.coords)[:-1]).astype(int).tolist() for part in shape.outline.geoms for ring in (part.exterior, *part.interiors)],
        "ledges": np.round(shape.ledges).astype(int).tolist(),
        "sites": [{"name": s.name, "pos": [round(v) for v in s.pos]} for s in areas.sites],
        "areaNames": area_names,
        "areas": _numbers(area, inside),
        "walk": [_numbers(far, inside & np.isfinite(far)) for far in areas.walk],
        "check": check,
    }


def _numbers(values: np.ndarray, known: np.ndarray) -> list[int | None]:
    return [round(v) if k else None for v, k in zip(values.ravel().tolist(), known.ravel().tolist(), strict=True)]


def _area_squares(areas: Areas, shape: Shape, inside: np.ndarray) -> tuple[list[str], np.ndarray]:
    """The attackers' area of every square, for drawing."""
    if areas.map != "haven":
        return [BETWEEN, *areas.names], areas.attack.astype(int) + 1
    names = ["other", "A", "B", "C", "Mid"]
    found = np.zeros(shape.floor.shape, int)
    for i, j in np.argwhere(inside).tolist():
        found[i, j] = names.index(haven(shape.origin[0] + (i + 0.5) * CELL, shape.origin[1] + (j + 0.5) * CELL))
    return names, found


def load(store: Store, name: str) -> GameMap | None:
    """Read a map back, or None if it was never built or is from an older version."""
    path = store.map(name)
    if not path.is_file():
        return None
    data = read_json(path)
    if data.get("format") != FORMAT:
        return None
    size = tuple(data["size"])
    floor = np.array(data["floor"], float).reshape(size)
    rings = [Polygon(r) for r in data["outline"]]
    shape = Shape(
        origin=tuple(map(float, data["origin"])),
        floor=floor,
        guessed=np.array(data["guessed"], np.int8).reshape(size),
        upper=np.array(data["upper"], float).reshape(-1, 3),
        boxes=[Box(np.array(b["corners"], float), b["top"], b["base"]) for b in data["boxes"]],
        outline=_nest(rings),
        ledges=np.array(data["ledges"], float).reshape(-1, 6),
    )
    outside = np.isnan(floor)
    nearest = tuple(ndimage.distance_transform_edt(outside, return_distances=False, return_indices=True))
    sites = [Site(s["name"], tuple(map(float, s["pos"]))) for s in data["sites"]]
    walk = np.array(data["walk"], float).reshape(len(sites), *size)
    walk = np.stack([np.where(np.isnan(far), np.inf, far)[nearest] for far in walk]) if sites else walk
    attack = np.array(data["areas"], float).reshape(size)[nearest].astype(int) - 1
    areas = Areas(name, sites, shape.origin, walk, attack)
    named = read_json(store.places(name)) if store.places(name).is_file() else {"names": [], "squares": []}
    return GameMap(name, data["madeUp"], data["games"], shape, areas, data["check"], named["names"], named["squares"])


def _nest(rings: list[Polygon]) -> MultiPolygon:
    """Put holes back into the outlines they belong to. The file lists each outline before its holes."""
    parts: list[Polygon] = []
    for ring in rings:
        owner = next((n for n, p in enumerate(parts) if Polygon(p.exterior).contains(ring.representative_point())), None)
        if owner is None:
            parts.append(ring)
        else:
            parts[owner] = Polygon(parts[owner].exterior, [*(h.coords for h in parts[owner].interiors), ring.exterior.coords])
    return MultiPolygon(parts)
