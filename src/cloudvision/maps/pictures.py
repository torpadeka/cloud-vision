"""One page with a picture of every built map, so that someone who plays them can find mistakes.

Each map is shown twice: from above on Riot's minimap, and in 3D as we measured it. Our own flat
drawing is there too, for maps without a minimap. The page is a single file without any match
content. It holds Riot's images, so it stays on this computer.
"""

from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor
from html import escape

import numpy as np
import shapely
from shapely import MultiPolygon, Polygon

from ..importer.bulk import worker_count
from ..store import Store
from .build import known_places
from . import minimaps
from .file import GameMap, load
from .outline import polygons
from .shape import CELL
from .simplify import simplify
from .tactical import STYLE, Picture
from .versions import map_of

LAYER = 25
"""cm. Height of one layer in the pictures."""
LOW, HIGH = (232, 242, 238), (63, 138, 122)
"""Colors of the lowest and highest floor. One hue, because blue and orange stand for teams."""
FAR = 2
"""Squares. Floor right next to a wall is nearly always a guess, so only guesses at least this far away are marked."""

SIDE = 70
"""Room left and right of a map, for names that reach over its edge. In the drawing's units."""
LETTER, LINE = 7, 26
"""Half the width of a letter and the height of a line, in the drawing's units. Names that would overlap move down."""


def _built(store: Store) -> list[GameMap]:
    folder = store.root / "maps"
    names = sorted(p.stem for p in folder.glob("*.json")) if folder.is_dir() else []
    return [m for name in names if (m := load(store, name))]


def minimaps_missing(store: Store) -> list[str]:
    """Download the minimaps of all built maps. Returns the maps without one."""
    return minimaps.download(store, [m.name for m in _built(store) if not m.made_up])


def write(store: Store) -> int:
    """Draw every map that is built. Returns how many."""
    maps = _built(store)
    maps.sort(key=lambda m: (m.made_up, not m.check["use3d"], m.name))
    if maps:
        store.map_pictures.parent.mkdir(parents=True, exist_ok=True)
        store.map_pictures.write_text(page(maps, store), encoding="utf-8")
    return len(maps)


def page(maps: list[GameMap], store: Store) -> str:
    with ProcessPoolExecutor(min(worker_count(), len(maps))) as pool:
        sections = list(pool.map(_section, maps, [store] * len(maps)))
    return PAGE.format(style=STYLE, rows="".join(map(_row, maps)), maps="".join(sections))


def _row(m: GameMap) -> str:
    c = m.check
    cells = [
        f'<th scope="row"><a href="#{m.name}">{_title(m)}</a></th>',
        *(f"<td>{text}</td>" for text in (
            f"{m.games}",
            f"{c['heldBack']}",
            *(_share(c[k]) for k in ("onFloor", "onOwnSquare", "within30cm")),
            _passed(c["use3d"]),
            f"{c['areaHit']:.0%} of {c['areaRounds']} rounds" if c["areaRounds"] else "not tested",
            f"{c['areaBase']:.0%}",
            _passed(c["usePlans"]),
        )),
    ]
    return f"<tr>{''.join(cells)}</tr>"


def _title(m: GameMap) -> str:
    name = map_of(m.name)
    return name.title() if name == m.name else f"{name.title()}, older version"


def _share(value: float) -> str:
    """Never rounds up to 100%, so that a few misses stay visible."""
    text = f"{value:.1%}"
    return "over 99.9%" if value < 1 and text == "100.0%" else text


def _passed(yes: bool) -> str:
    return '<span class="pass">Pass</span>' if yes else '<span class="fail">Fail</span>'


def _section(m: GameMap, store: Store) -> str:
    made = "Made-up map" if m.made_up else f"Built from {m.games} matches"
    note = f"<p><strong>{escape(m.check['why2d'])}</strong></p>" if m.check["why2d"] else ""
    drawing = _Drawing(m)
    places = [(p.name, p.pos) for p in known_places(m.name, store, m.made_up)]
    sites = [(s.name, s.pos) for s in m.areas.sites]
    clean = Picture(simplify(m.shape), sites, [p for p in places if p[0] not in {f"{name} Site" for name, _ in sites}], m.name)
    steps = "".join(f'<i style="background:{drawing.color(z)}"></i>' for z in drawing.levels)
    minimap = minimaps.load(store, m.name)
    own = f'<figure class="dark">{clean.flat()}<figcaption>From above, our own drawing</figcaption></figure>'
    flat = f'<figure class="dark">{clean.on(minimap)}<figcaption>From above, on Riot\'s minimap</figcaption></figure>' if minimap else own
    return SECTION.format(
        id=m.name, name=_title(m), made=made, note=note, steps=steps, top=f"{(drawing.levels[-1] - drawing.levels[0]) / 100:.1f}",
        flat=flat, own=own if minimap else "", solid=f'<figure class="dark">{clean.solid()}<figcaption>In 3D, at true height</figcaption></figure>' if m.check["use3d"] else "", measured=drawing.flat(places),
    )


class _Drawing:
    """Everything that was measured, turned like the map in the game. One unit is 10 cm."""

    def __init__(self, m: GameMap):
        self.map, shape = m, m.shape
        self.edge = shape.outline
        inside = ~np.isnan(shape.floor)
        low, high = np.percentile(shape.floor[inside], [0.2, 99.8])
        tops = [b.top for b in shape.boxes] + shape.upper[:, 2].tolist()
        start = np.floor(low / LAYER) * LAYER
        self.levels = np.arange(start, max([high, *tops]) + 1, LAYER)
        self.layers = [self._layer(z) for z in self.levels]

    def _layer(self, z: float) -> MultiPolygon:
        """Everything solid that reaches up to this height."""
        if z == self.levels[0]:
            return self.edge
        reach = np.nan_to_num(self.map.shape.floor, nan=-np.inf) >= z - LAYER / 2
        boxes = [Polygon(b.corners) for b in self.map.shape.boxes if b.top >= z - LAYER / 2]
        return shapely.intersection(shapely.union_all([self._squares(reach), *boxes]), self.edge)

    def _squares(self, mask: np.ndarray) -> MultiPolygon:
        return polygons(mask, self.map.shape.origin, CELL) if mask.any() else MultiPolygon()

    def _upper(self) -> list[tuple[float, MultiPolygon]]:
        """Second floors, by layer."""
        upper = self.map.shape.upper
        found = []
        for z in np.unique(np.round(upper[:, 2] / LAYER) * LAYER):
            mask = np.zeros(self.map.shape.floor.shape, bool)
            mask[tuple(upper[np.round(upper[:, 2] / LAYER) * LAYER == z, :2].astype(int).T)] = True
            found.append((float(z), shapely.intersection(self._squares(mask), self.edge)))
        return found

    def color(self, z: float) -> str:
        share = np.clip((z - self.levels[0]) / max(self.levels[-1] - self.levels[0], 1), 0, 1)
        return "#" + "".join(f"{round(a + (b - a) * share):02x}" for a, b in zip(LOW, HIGH, strict=True))

    def flat(self, places: list[tuple[str, tuple[float, float]]]) -> str:
        """Seen from above, with names."""
        parts = [f'<path d="{_path(layer)}" fill="{self.color(z)}"/>' for z, layer in zip(self.levels, self.layers, strict=True)]
        guessed = shapely.intersection(self._squares(self.map.shape.guessed >= FAR), self.edge)
        parts.append(f'<path d="{_path(guessed)}" fill="url(#guess)"/>')
        ledges = "".join(f"M{_at(x0, y0)}L{_at(x1, y1)}" for x0, y0, x1, y1, *_ in self.map.shape.ledges.tolist())
        parts.append(f'<path d="{ledges}" class="ledge"/>')
        parts += [f'<path d="{_path(area)}" class="upper"/>' for _, area in self._upper()]
        parts += [f'<path d="{_path(Polygon(b.corners))}" class="box" fill="{self.color(b.top)}"/>' for b in self.map.shape.boxes]
        parts.append(f'<path d="{_path(self.edge)}" class="wall"/>')
        sites = self.map.areas.sites
        left, right = self.edge.bounds[1] / 10 - SIDE, self.edge.bounds[3] / 10 + SIDE
        taken = [(*map(int, _at(*s.pos).split()), 32) for s in sites]
        for name, pos in sorted(places, key=lambda p: -p[1][0]):
            if name in {f"{s.name} Site" for s in sites}:
                continue
            x, y = map(int, _at(*pos).split())
            half = len(name) * LETTER
            x = round(np.clip(x, left + half, right - half))
            while any(abs(x - a) < half + b and abs(y - c) < LINE for a, c, b in taken):
                y += LINE // 2
            taken.append((x, y, half))
            parts.append(f'<text x="{x}" y="{y}">{escape(name)}</text>')
        for s in sites:
            x, y = _at(*s.pos).split()
            parts.append(f'<circle cx="{x}" cy="{y}" r="32"/><text class="site" x="{x}" y="{y}">{escape(s.name.removeprefix("Site "))}</text>')
        return self._svg(parts, f"{_title(self.map)} from above, with place names")

    def _svg(self, parts: list[str], title: str) -> str:
        x0, y0, x1, y1 = self.edge.bounds
        box = f"{y0 / 10 - SIDE:.0f} {-x1 / 10 - 20:.0f} {(y1 - y0) / 10 + 2 * SIDE:.0f} {(x1 - x0) / 10 + 40:.0f}"
        return f'<svg viewBox="{box}" role="img" aria-label="{escape(title)}">{"".join(parts)}</svg>'


def _at(x: float, y: float) -> str:
    """GRID's x points up on the drawing, and y points right."""
    return f"{round(y / 10)} {round(-x / 10)}"


def _path(area) -> str:
    rings = [ring for part in shapely.get_parts(area) if part.geom_type == "Polygon" for ring in (part.exterior, *part.interiors)]
    return "".join("M" + "L".join(_at(x, y) for x, y in list(ring.coords)[:-1]) + "Z" for ring in rings)


SECTION = """
<section id="{id}">
  <header><h2>{name}</h2><p>{made}.</p>{note}</header>
  <div class="pair">{flat}{solid}</div>
  <details><summary>Show our own drawing and everything we measured on {name}</summary>
  <div class="pair">{own}</div>
  <div class="key"><span>Lowest floor</span><b>{steps}</b><span>{top} m higher</span></div>
  <ul class="signs">
<li><svg viewBox="0 0 34 22"><rect x="4" y="3" width="26" height="16" fill="#8fbcb0" stroke="#1d1d1f" stroke-width="1.5"/></svg>Box players stood on</li>
<li><svg viewBox="0 0 170 110"><rect x="10" y="10" width="150" height="90" fill="#b9d6cd"/><rect x="10" y="10" width="150" height="90" fill="url(#guess)"/></svg>Height is a guess, nobody used an ability close by</li>
  </ul>
  <figure class="measured">{measured}</figure></details>
</section>"""

PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Do these maps look right?</title>
<style>
:root {{ color-scheme: light; --text: #1d1d1f; --second: #66666c; --band: #f5f5f7; --line: #d9d9df; }}
* {{ box-sizing: border-box; }}
body {{ margin: 0; background: #fff; color: var(--text); font: 17px/1.5 "Mona Sans", system-ui, sans-serif; }}
main {{ max-width: 1760px; margin: 0 auto; padding: 56px 32px 80px; }}
h1 {{ font-size: 44px; line-height: 1.1; letter-spacing: -.02em; margin: 0 0 16px; }}
h2 {{ font-size: 34px; line-height: 1.15; letter-spacing: -.015em; margin: 0; }}
p {{ margin: 0; max-width: 68ch; }}
a {{ color: inherit; text-underline-offset: 3px; }}
a:focus-visible {{ outline: 3px solid var(--text); outline-offset: 3px; }}
.look {{ margin: 16px 0 0; padding-left: 20px; max-width: 68ch; }}
.signs {{ display: flex; flex-wrap: wrap; gap: 8px 28px; margin: 24px 0 0; padding: 0; list-style: none; }}
.signs li {{ display: flex; align-items: center; gap: 10px; }}
.signs svg {{ width: 34px; height: 22px; flex: none; }}
.table {{ overflow-x: auto; margin-top: 40px; }}
table {{ border-collapse: collapse; font-variant-numeric: tabular-nums; white-space: nowrap; }}
th, td {{ padding: 9px 26px 9px 0; text-align: right; font-weight: 400; border-bottom: 1px solid var(--line); }}
thead th {{ color: var(--second); font-size: 14px; line-height: 1.3; vertical-align: bottom; white-space: normal; max-width: 130px; }}
th:first-child {{ text-align: left; font-weight: 600; }}
.pass::before {{ content: "✓ "; }}
.fail {{ font-weight: 700; }}
.fail::before {{ content: "✕ "; }}
.small {{ color: var(--second); font-size: 14px; margin-top: 14px; }}
section {{ margin-top: 88px; }}
section header p {{ margin-top: 6px; }}
.key {{ display: flex; align-items: center; gap: 10px; margin-top: 14px; color: var(--second); font-size: 14px; }}
.key b {{ display: flex; }}
.key i {{ width: 7px; height: 14px; }}
.pair {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 620px), 1fr)); gap: 24px; margin-top: 20px; }}
figure {{ margin: 0; background: var(--band); border-radius: 14px; padding: 16px; display: flex; flex-direction: column; justify-content: space-between; }}
figure svg {{ width: 100%; height: auto; max-height: 1100px; display: block; }}
figcaption {{ color: var(--second); font-size: 14px; }}
svg path {{ fill-rule: evenodd; }}
.wall {{ fill: none; stroke: #1d1d1f; stroke-width: 5; stroke-linejoin: round; }}
.ledge {{ fill: none; stroke: #1d1d1f; stroke-width: 3; opacity: .55; }}
.box {{ stroke: #1d1d1f; stroke-width: 3; }}
.upper {{ fill: rgb(255 255 255 / .35); stroke: #1d1d1f; stroke-width: 3; stroke-dasharray: 9 7; }}
.layer, .slab {{ stroke-width: 1.4; }}
.slab {{ fill-opacity: .88; }}
svg text {{ font: 600 25px "Mona Sans", system-ui, sans-serif; fill: #1d1d1f; text-anchor: middle; dominant-baseline: central; paint-order: stroke; stroke: rgb(255 255 255 / .85); stroke-width: 6; stroke-linejoin: round; }}
svg circle {{ fill: #1d1d1f; }}
svg text.site {{ font-size: 42px; font-weight: 700; fill: #fff; stroke: none; }}
.dark {{ background: #17191d; }}
.dark figcaption {{ color: #a3a3ab; }}
details {{ margin-top: 16px; }}
summary {{ cursor: pointer; }}
summary:focus-visible {{ outline: 3px solid var(--text); outline-offset: 3px; }}
.measured {{ max-width: 1000px; margin-top: 14px; }}
{style}
@media (max-width: 700px) {{ main {{ padding: 32px 16px 56px; }} h1 {{ font-size: 32px; }} }}
@media print {{ section {{ break-before: page; margin-top: 0; }} }}
</style>
</head>
<body>
<svg width="0" height="0" style="position:absolute" aria-hidden="true"><defs><pattern id="guess" width="14" height="14" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="14" height="14" fill="#fff" fill-opacity=".45"/><rect width="4" height="14" fill="#1d1d1f" fill-opacity=".28"/></pattern></defs></svg>
<main>
<h1>Do these maps look right?</h1>
<p>Seen from above, you see Riot's minimap. We built the 3D maps only from where players stood in real matches. If you know a map well, compare it with the one in your head and write down what is wrong.</p>
<ul class="look">
<li>Is a wall, a path or a box missing, or is there one too many?</li>
<li>Are the high and low places right?</li>
<li>Are the sites and place names where they belong?</li>
</ul>
<ul class="signs">
<li><svg viewBox="0 0 34 22"><defs><linearGradient id="ramp"><stop stop-color="#3a3f47"/><stop offset="1" stop-color="#838b98"/></linearGradient></defs><rect width="34" height="22" fill="url(#ramp)"/></svg>Stairs or ramp</li>
<li><svg viewBox="0 0 34 22"><rect width="17" height="22" fill="#3a3f47"/><rect x="17" width="17" height="22" fill="#838b98"/></svg>Low and high floor</li>
<li><svg viewBox="0 0 34 22"><rect width="34" height="22" fill="#5b626d"/><rect x="9" y="4" width="16" height="14" fill="#8d95a2" stroke="#d5d9df"/></svg>Block to stand on or hide behind</li>
<li><svg viewBox="0 0 34 22"><rect width="34" height="22" fill="#5b626d"/><rect x="5" y="4" width="24" height="14" fill="#17191d" fill-opacity=".3" stroke="#17191d" stroke-opacity=".55"/></svg>You can also walk below this floor</li>
</ul>
<p class="small">Small crates, pillars under 2 m and bumps are left out of the 3D maps on purpose. Open the detailed picture below a map to see them.</p>
<div class="table"><table>
<thead><tr><th scope="col">Map</th><th scope="col">Matches</th><th scope="col">Unseen matches in the test</th><th scope="col">On measured floor or right next to it</th><th scope="col">On the exact measured square</th><th scope="col">Height within 30 cm</th><th scope="col">3D</th><th scope="col">Areas point to the planted site</th><th scope="col">Always the most common site</th><th scope="col">Plans and tips</th></tr></thead>
<tbody>{rows}</tbody>
</table></div>
<p class="small">3D needs 90% on measured floor and 93% of those within 30 cm. Plans and tips need areas that beat the most common site by 10 points, in at least 30 rounds. Heights are tested on matches the map was not built from.</p>
{maps}
<p class="small" style="margin-top:72px">Match data is provided by GRID. Minimaps belong to Riot Games. This project isn't endorsed by Riot Games and doesn't reflect the views or opinions of Riot Games or anyone officially involved in producing or managing Riot Games properties. Riot Games, and all associated properties are trademarks or registered trademarks of Riot Games, Inc.</p>
</main>
</body>
</html>
"""
