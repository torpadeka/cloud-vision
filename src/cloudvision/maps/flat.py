"""Our own flat drawing of a map as plain numbers, for the 2D replay.

It is the clean drawing from `simplify`, with sites and place names. The app draws it where there is
no minimap, and puts the names on the minimap too. It takes seconds to make, so it is made together
with the map. Like the map file, it holds no match content.
"""

from __future__ import annotations

import numpy as np
import shapely
import shapely.ops

from ..store import Store, read_json
from .areas import Site
from .places import Place
from .shape import Shape
from .simplify import Surface, simplify
from .tactical import Picture, reach

FORMAT = 1
# Centimeters. Some places in the public list lie a little off the floor. Further away, the list is wrong.
NEAR_FLOOR = 1000
INSIDE = 150


def pack(name: str, made_up: bool, shape: Shape, sites: list[Site], places: list[Place]) -> dict:
    """Positions are whole centimeters on GRID's axes. Heights go from 0, the lowest floor, to 1."""
    picture = Picture(simplify(shape), [], [])
    letters = {f"{s.name} Site" for s in sites}
    return {
        "format": FORMAT,
        "map": name,
        "madeUp": made_up,
        "outline": _rings(picture.drawing.outline),
        "surfaces": [_surface(s, picture) for s in picture.drawing.surfaces],
        "ledges": [_whole(line.coords) for line in shapely.get_parts(shapely.line_merge(picture.drops())) if line.geom_type == "LineString"],
        "sites": [{"name": s.name, "pos": _whole([s.pos])[0]} for s in sites],
        "names": [{"name": p.name, "pos": _whole([pos])[0]} for p in places if p.name not in letters and (pos := on_floor(p.pos, picture.drawing.outline))],
    }


def load(store: Store, name: str) -> dict | None:
    """The drawing of a map, or None if it was never made or is from an older version."""
    return read_json(store.drawing(name)) if store.has_drawing(name, FORMAT) else None


def on_floor(pos: tuple[float, float], outline) -> tuple[float, float] | None:
    """The same position, or the closest one on the floor. None if the floor is too far away to know what was meant."""
    here = shapely.Point(pos)
    if outline.contains(here):
        return pos
    if outline.distance(here) > NEAR_FLOOR:
        return None
    return shapely.ops.nearest_points(outline.buffer(-INSIDE), here)[0].coords[0]


def _surface(s: Surface, picture: Picture) -> dict:
    found = {"kind": s.kind, "rings": _rings(s.area)}
    if s.kind == "ramp":
        way, middle = np.array(s.slope) / np.hypot(*s.slope), np.array(s.area.centroid.coords[0])
        heights = reach(s)
        foot, top = (middle + way * (z - s.height) / np.hypot(*s.slope) for z in heights)
        low, high = (round(picture.share(z), 2) for z in heights)
        return found | {"low": low, "high": high, "foot": _whole([foot])[0], "top": _whole([top])[0]}
    if s.kind == "floor":
        return found | {"height": round(picture.share(s.height), 2)}
    return found


def _rings(area) -> list[list[list[int]]]:
    """Every outline and every hole. Drawn with the even-odd rule, holes need no mark."""
    parts = [p for p in shapely.get_parts(area) if p.geom_type == "Polygon"]
    return [_whole(list(ring.coords)[:-1]) for p in parts for ring in (p.exterior, *p.interiors)]


def _whole(points) -> list[list[int]]:
    return np.round(np.array(points, float)).astype(int).tolist()
