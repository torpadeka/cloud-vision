"""The clean map as a picture: flat from above, and in 3D as solid plates.

Few colors and one wall thickness, so that rooms, ways and heights can be read at a glance.
Ramps fade from the color of the lower floor to that of the upper one.
One unit in the picture is 10 cm. GRID's x points up and y points right, like in the game.
"""

from __future__ import annotations

import base64
from collections.abc import Callable
from html import escape

import numpy as np
import shapely
import shapely.affinity
from shapely import MultiPolygon

from .minimaps import Minimap
from .simplify import Drawing, Surface

TONES = ("#3a3f47", "#4a505a", "#5b626d", "#6e7682", "#838b98")
"""From the lowest to the highest floor."""
BLOCK = "#a3abb8"
SIDE = "#2a2e34"
"""Every upright face."""
SLICE = 20
"""cm. Ramps are cut into slices this high in 3D."""
DROP = 60
"""cm. Two floors get a line between them if one is this much higher."""

type Up = float | Callable[[float, float], float]
"""How far something is lifted in the picture, everywhere or depending on the position."""


class Picture:
    def __init__(self, drawing: Drawing, sites: list[tuple[str, tuple[float, float]]], names: list[tuple[str, tuple[float, float]]], key: str = "m"):
        self.key = f"{key}-"
        self.drawing, self.sites, self.names = drawing, sites, names
        self.grounds = [s for s in drawing.surfaces if s.kind in ("floor", "ramp")]
        heights, sizes = np.array([s.height for s in self.grounds]), np.array([s.area.area for s in self.grounds])
        order = np.argsort(heights)
        share = np.cumsum(sizes[order]) / sizes.sum()
        # The lowest and highest 2% of the floor don't use up a color.
        self.low, self.high = (float(heights[order][min(np.searchsorted(share, q), len(order) - 1)]) for q in (0.02, 0.98))
        self.edge = drawing.outline.boundary.buffer(4)

    def share(self, z: float) -> float:
        """How high this is, from 0 for the lowest floor to 1 for the highest."""
        return float(np.clip((z - self.low) / max(self.high - self.low, 100), 0, 1))

    def tone(self, z: float) -> int:
        return min(int(self.share(z) * len(TONES)), len(TONES) - 1)

    def _shade(self, z: float) -> str:
        """The color between two tones."""
        place = np.clip((z - self.low) / max(self.high - self.low, 100) * len(TONES) - 0.5, 0, len(TONES) - 1)
        one, two = TONES[int(place)], TONES[min(int(place) + 1, len(TONES) - 1)]
        mix = [round(int(one[k : k + 2], 16) + (int(two[k : k + 2], 16) - int(one[k : k + 2], 16)) * (place % 1)) for k in (1, 3, 5)]
        return "#" + "".join(f"{m:02x}" for m in mix)

    def _fades(self, base: float | None) -> str:
        """One color fade per ramp, along its slope. In 3D it is lifted like the ramp."""
        parts = []
        for n, s in enumerate(self.grounds):
            if s.kind != "ramp":
                continue
            way, middle = np.array(s.slope) / np.hypot(*s.slope), np.array(s.area.centroid.coords[0])
            low, high = reach(s)
            ends = [middle + way * (z - s.height) / np.hypot(*s.slope) for z in (low, high)]
            (x1, y1), (x2, y2) = [_at(*end, 0 if base is None else z - base).split() for end, z in zip(ends, (low, high), strict=True)]
            parts.append(
                f'<linearGradient id="{self.key}{"f" if base is None else "s"}{n}" gradientUnits="userSpaceOnUse" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}">'
                f'<stop stop-color="{self._shade(low)}"/><stop offset="1" stop-color="{self._shade(high)}"/></linearGradient>'
            )
        return f"<defs>{''.join(parts)}</defs>"

    def _fill(self, s: Surface, flat: bool) -> str:
        if s.kind == "block":
            return BLOCK
        return f"url(#{self.key}{'f' if flat else 's'}{next(n for n, g in enumerate(self.grounds) if g is s)})" if s.kind == "ramp" else TONES[self.tone(s.height)]

    def flat(self) -> str:
        parts = [self._fades(None)]
        for s in self.grounds:
            color = self._fill(s, flat=True)
            parts.append(f'<path d="{path(s.area)}" fill="{color}" stroke="{color}"/>')
        parts += [f'<path d="{path(s.area)}" class="t-below"/>' for s in self.drawing.surfaces if s.kind == "below"]
        parts.append(f'<path d="{_lines(self.drops())}" class="t-drop"/>')
        parts += [f'<path d="{path(s.area)}" class="t-block"/>' for s in self.drawing.surfaces if s.kind == "block"]
        parts.append(f'<path d="{path(self.drawing.outline)}" class="t-wall"/>')
        return self._svg(parts + self._labels(lambda x, y: 0.0), 0)

    def on(self, minimap: Minimap) -> str:
        """Riot's minimap with our sites and place names on top."""
        image = base64.b64encode(minimap.image).decode()
        x, y, width, height = (v / 10 for v in (minimap.left, -minimap.top, minimap.width, minimap.height))
        back = f'<image href="data:image/png;base64,{image}" x="{x:.1f}" y="{y:.1f}" width="{width:.1f}" height="{height:.1f}"/>'
        return self._svg([back, *self._labels(lambda x, y: 0.0)], 0)

    def solid(self) -> str:
        """Drawn from the bottom up, so that higher things cover what is behind them."""
        base = min(float(reach(s)[0]) for s in self.grounds) - 80
        solids = [s for s in self.drawing.surfaces if s.kind != "below"]
        level = {round(s.height) for s in solids if s.slope == (0.0, 0.0)}
        leaning = [s for s in solids if s.slope != (0.0, 0.0)]
        for s in leaning:
            low, high = reach(s)
            level |= set(range(int(low // SLICE) * SLICE, int(high) + SLICE, SLICE))
        parts, last = [self._fades(base)], base
        for z in sorted(level):
            body = shapely.union_all([_above(s, z) for s in solids], grid_size=1)
            if z > last and not body.is_empty:
                parts.append(f'<path d="{path(_swept(body, last, z, base))}" fill="{SIDE}"/>')
            for s in solids:
                if s in leaning:
                    # One slice further down, to cover the edge that the last slice left.
                    top = shapely.intersection(_above(s, z - SLICE), _below(s, z + SLICE))
                    if not top.is_empty:
                        def up(x, y, s=s):
                            return s.at(x, y) - base

                        parts.append(self._top(s, top, up))
                        if z + SLICE > reach(s)[1]:
                            parts.append(self._wall(s.area, up))
                elif round(s.height) == z:
                    parts.append(self._top(s, s.area, z - base))
                    if s.kind != "block":
                        parts.append(self._wall(s.area, z - base))
            last = z
        for s in self.drawing.surfaces:
            if s.kind == "below":
                middle = s.area.representative_point()
                parts.append(f'<path d="{path(s.area, self._ground(middle.x, middle.y) - base)}" class="t-below"/>')
        return self._svg(parts + self._labels(lambda x, y: self._ground(x, y) - base), max(level) - base)

    def _top(self, s: Surface, area, up: Up) -> str:
        color = self._fill(s, flat=False)
        return f'<path d="{path(area, up)}" fill="{color}" stroke="{color}"/>'

    def _wall(self, area, up: Up) -> str:
        return f'<path d="{_lines(shapely.intersection(shapely.boundary(area), self.edge), up)}" class="t-wall"/>'

    def _ground(self, x: float, y: float) -> float:
        near = min(self.grounds, key=lambda s: s.area.distance(shapely.Point(x, y)))
        return float(near.at(x, y))

    def drops(self):
        """Where one floor ends and another starts much lower."""
        found = []
        for n, a in enumerate(self.grounds):
            for b in self.grounds[n + 1 :]:
                if not a.area.intersects(b.area):
                    continue
                for line in shapely.get_parts(shapely.line_merge(shapely.intersection(a.area.boundary, b.area.boundary.buffer(4)))):
                    if line.length > 100:
                        x, y = line.interpolate(0.5, normalized=True).coords[0]
                        if abs(a.at(x, y) - b.at(x, y)) >= DROP:
                            found.append(line)
        return shapely.union_all(found)

    def _labels(self, up) -> list[str]:
        parts, taken = [], []
        x0, y0, x1, y1 = self.drawing.outline.bounds
        for name, (x, y) in self.sites:
            a, b = y / 10, -(x + up(x, y)) / 10
            taken.append((a, b, 34))
            parts.append(f'<circle cx="{a:.0f}" cy="{b:.0f}" r="30" class="t-site"/><text class="t-letter" x="{a:.0f}" y="{b:.0f}">{escape(name.removeprefix("Site "))}</text>')
        for name, (x, y) in sorted(self.names, key=lambda p: -p[1][0]):
            half = len(name) * 6.2
            a = float(np.clip(y / 10, y0 / 10 - 70 + half, y1 / 10 + 70 - half))
            b = -(x + up(x, y)) / 10
            while any(abs(a - c) < half + w and abs(b - d) < 26 for c, d, w in taken):
                b += 13
            taken.append((a, b, half))
            parts.append(f'<text class="t-name" x="{a:.0f}" y="{b:.0f}">{escape(name)}</text>')
        return parts

    def _svg(self, parts: list[str], rise: float) -> str:
        x0, y0, x1, y1 = self.drawing.outline.bounds
        box = f"{y0 / 10 - 70:.0f} {-(x1 + rise) / 10 - 30:.0f} {(y1 - y0) / 10 + 140:.0f} {(x1 - x0 + rise) / 10 + 70:.0f}"
        return f'<svg viewBox="{box}" class="tactical">{"".join(parts)}</svg>'


def reach(s: Surface) -> tuple[float, float]:
    x, y = np.array(s.area.exterior.coords).T
    z = np.atleast_1d(s.at(x, y))
    return float(z.min()), float(z.max())


def _half(s: Surface, z: float, above: bool):
    """Half of the world: where this slope is higher, or lower, than a height."""
    way = np.array(s.slope) / np.hypot(*s.slope)
    middle = np.array(s.area.centroid.coords[0]) + way * (z - s.height) / np.hypot(*s.slope)
    side, far = np.array([-way[1], way[0]]) * 1e5, way * (1e5 if above else -1e5)
    return shapely.Polygon([middle - side, middle + side, middle + side + far, middle - side + far])


def _above(s: Surface, z: float):
    if s.slope == (0.0, 0.0):
        return s.area if round(s.height) >= z else MultiPolygon()
    return shapely.intersection(s.area, _half(s, z, above=True))


def _below(s: Surface, z: float):
    return shapely.intersection(s.area, _half(s, z, above=False))


def _swept(body, low: float, high: float, base: float):
    """Everything a flat shape covers in the picture while it rises from one height to another."""
    quads = []
    for part in shapely.get_parts(body):
        if part.geom_type == "Polygon":
            for ring in (part.exterior, *part.interiors):
                p = np.array(ring.coords)
                a, b = p[:-1], p[1:]
                up = np.array([high - low, 0.0])
                quads += [shapely.Polygon(q) for q in np.stack([a, b, b + up, a + up], axis=1)]
    whole = shapely.union_all([shapely.make_valid(q) for q in quads if q.area > 1] + [body], grid_size=1)
    return shapely.affinity.translate(whole, low - base)


def _at(x: float, y: float, up: Up) -> str:
    return f"{y / 10:.4g} {-(x + (up(x, y) if callable(up) else up)) / 10:.4g}"


def path(area, up: Up = 0) -> str:
    rings = [ring for part in shapely.get_parts(area) if part.geom_type == "Polygon" for ring in (part.exterior, *part.interiors)]
    return "".join("M" + "L".join(_at(x, y, up) for x, y in list(ring.coords)[:-1]) + "Z" for ring in rings)


def _lines(lines, up: Up = 0) -> str:
    merged = shapely.line_merge(lines) if lines.geom_type == "MultiLineString" else lines
    return "".join("M" + "L".join(_at(x, y, up) for x, y in part.coords) for part in shapely.get_parts(merged) if part.geom_type in ("LineString", "LinearRing"))


STYLE = """
.tactical path { stroke-width: 1; stroke-linejoin: round; }
.tactical .t-wall { fill: none; stroke: #e6e8ec; stroke-width: 5; stroke-linecap: round; }
.tactical .t-drop { fill: none; stroke: #d5d9df; stroke-opacity: .8; stroke-width: 2.5; stroke-linecap: round; }
.tactical .t-block { fill: #8d95a2; stroke: #d5d9df; stroke-opacity: .8; stroke-width: 2.5; }
.tactical .t-below { fill: #17191d; fill-opacity: .3; stroke: #17191d; stroke-opacity: .55; stroke-width: 2.5; }
.tactical .t-site { fill: #fff; stroke: #17191d; stroke-width: 4; }
.tactical text { stroke: none; }
.tactical .t-letter { font-size: 40px; font-weight: 700; fill: #17191d; }
.tactical .t-name { font-size: 22px; fill: #fff; stroke: #17191d; stroke-opacity: .75; stroke-width: 5; }
"""
