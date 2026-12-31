"""Do the real maps hold up? Reads the maps in the output folder, so build them first:

    uv run cloudvision build-map --all

Skipped without the GRID data, or for maps that aren't built.
"""

import io
import urllib.request
from dataclasses import replace

import numpy as np
import orjson
import pytest
import shapely
from scipy import ndimage

from cloudvision import catalog, settings
from cloudvision.maps import minimaps, places
from cloudvision.maps.areas import Ground, site_of
from cloudvision.maps.file import load
from cloudvision.maps.shape import CELL
from cloudvision.maps.simplify import simplify, top_floor
from cloudvision.maps.versions import map_of
from cloudvision.store import Store, read_json

pytestmark = pytest.mark.grid

MAPS = ("abyss", "abyss-old", "ascent", "bind", "breeze", "corrode", "fracture", "haven", "icebox", "lotus", "pearl", "split", "sunset")
STORE = Store(settings.load().data)


def built(name):
    made = load(STORE, name)
    if made is None:
        pytest.skip(f"{name} is not built, run: uv run cloudvision build-map {name}")
    return made


@pytest.mark.parametrize("name", MAPS)
def test_heights_hold_up_on_unseen_games(name):
    result = built(name).check
    assert result["onFloor"] >= 0.90 and result["within30cm"] >= 0.93
    assert result["use3d"] and result["why2d"] is None


def test_summit_stays_2d_and_says_why():
    result = built("summit").check
    assert not result["use3d"] and "too few for 3D" in result["why2d"]


@pytest.mark.parametrize("name", MAPS)
def test_every_plant_is_named_after_its_own_site(name):
    made = built(name)
    assert [s.name for s in made.areas.sites] == list("ABC" if name in ("haven", "lotus") else "AB")
    if not STORE.place_list.is_file():
        pytest.skip("the list of place names was never downloaded")
    games = [g for g in catalog.read((settings.load().grid, False)).usable(map_of(name)) if g.map_file == name]
    plants = [tuple(r["plant"]["pos"]) for g in games for r in read_json(STORE.game(g.id))["rounds"] if (r.get("plant") or {}).get("pos")]
    right = [made.place(*p)[0] == site_of(made.areas.sites, p) for p in plants]
    assert len(right) >= 10 * len(games) > 0 and np.mean(right) > 0.99


@pytest.mark.parametrize("name", MAPS)
def test_the_clean_drawing_is_the_same_map(name):
    """No way through is closed, none is opened, and the floor keeps its height."""
    shape = built(name).shape
    drawing = simplify(shape)
    assert drawing.outline.intersection(shape.outline).area / drawing.outline.union(shape.outline).area > 0.97

    inside = ~np.isnan(shape.floor)
    nearest = tuple(ndimage.distance_transform_edt(~inside, return_distances=False, return_indices=True))
    filled = replace(shape, floor=shape.floor[nearest], guessed=shape.guessed[nearest])
    spots = [p.pos for p in places.load(STORE, map_of(name))]

    def routes(outline):
        """Shortest and longest with the walls 10 cm further in and out, because routes run on 50 cm squares."""
        found = []
        for move in (-10, 0, 10):
            ground = Ground(replace(filled, outline=shapely.multipolygons(shapely.get_parts(outline.buffer(move, join_style="mitre")))))
            squares = tuple(np.array([ground.square(*end) for end in spots]).T)
            found.append([ground.to(*start)[squares] for start in spots])
        return np.min(found, axis=0), np.max(found, axis=0)

    (short, long), (now_short, now_long) = routes(shape.outline), routes(drawing.outline)
    assert np.isfinite(now_long).all() and (now_short - long).max() <= 4 and (short - now_long).max() <= 4

    i, j = np.nonzero(shape.guessed == 0)
    x, y = shape.origin[0] + (i + 0.5) * CELL, shape.origin[1] + (j + 0.5) * CELL
    drawn = np.full(len(x), np.nan)
    for s in drawing.surfaces:
        here = shapely.contains_xy(s.area, x, y)
        if s.kind != "below":
            drawn[here] = s.at(x[here], y[here])
    off = np.abs(drawn - top_floor(shape, drawing.outline)[0][i, j])
    assert np.mean(off[~np.isnan(off)] > 50) < 0.03


@pytest.mark.parametrize("name", [m for m in (*MAPS, "summit") if m != "abyss-old"])
def test_recorded_positions_lie_on_riots_minimap(name):
    """The replay may only use an image if at least 95% of the positions are on its floor or within 50 cm of it."""
    image, minimap = pytest.importorskip("PIL.Image"), minimaps.load(STORE, name)
    if minimap is None:
        pytest.skip("the minimap was never downloaded, start the app once")
    games = [g for g in catalog.read((settings.load().grid, False)).usable(map_of(name)) if g.map_file == name][:12]
    matches = [read_json(STORE.game(g.id)) for g in games if STORE.game(g.id).is_file()]
    if not matches:
        pytest.skip("no match on this map is imported")
    seen = np.array([sample[1:] for m in matches for r in m["rounds"] for player in r["positions"].values() for sample in player], float)
    floor = np.array(image.open(io.BytesIO(minimap.image)).convert("RGBA"))[..., 3] > 60
    away = ndimage.distance_transform_edt(~floor) * minimap.width / floor.shape[1]
    down = (minimap.top - seen[:, 0]) / minimap.height * floor.shape[0]
    across = (seen[:, 1] - minimap.left) / minimap.width * floor.shape[1]
    inside = (down >= 0) & (down < floor.shape[0]) & (across >= 0) & (across < floor.shape[1])
    close = away[down[inside].astype(int), across[inside].astype(int)] <= 50
    assert close.sum() / len(seen) >= 0.95


def test_learned_areas_on_haven_are_close_to_the_hand_drawn_ones():
    result = built("haven").check
    assert result["areaRounds"] > 500 and abs(result["areaHit"] - result["areaLearned"]) <= 0.05


def test_the_outline_of_haven_fits_the_real_minimap():
    """A check only. No map is built from the minimap."""
    image = pytest.importorskip("PIL.Image")
    shape = built("haven").shape

    def fetch(url):
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=15) as answer:
            return answer.read()

    try:
        info = next(m for m in orjson.loads(fetch("https://valorant-api.com/v1/maps"))["data"] if m["displayName"] == "Haven")
        real = np.array(image.open(io.BytesIO(fetch(info["displayIcon"]))).convert("RGBA"))[..., 3] > 60
    except OSError:
        pytest.skip("the minimap could not be loaded")
    down, right = (np.mgrid[: real.shape[0], : real.shape[1]] + 0.5) / real.shape[0]
    x, y = (down - info["yScalarToAdd"]) / info["yMultiplier"], (right - info["xScalarToAdd"]) / info["xMultiplier"]
    ours = shapely.contains_xy(shape.outline, x, y)
    assert (ours & real).sum() / (ours | real).sum() >= 0.95, "shared area, divided by the area of both together"
