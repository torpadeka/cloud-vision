"""Do the real maps hold up? Reads the maps in the output folder, so build them first:

    uv run cloudvision build-map --all

Skipped without the GRID data, or for maps that aren't built.
"""

import io
import urllib.request

import numpy as np
import orjson
import pytest
import shapely

from cloudvision import catalog, settings
from cloudvision.maps.areas import site_of
from cloudvision.maps.file import load
from cloudvision.store import Store, read_json

pytestmark = pytest.mark.grid

MAPS = ("abyss", "ascent", "bind", "breeze", "corrode", "fracture", "haven", "icebox", "lotus", "pearl", "split", "sunset")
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
    games = catalog.read((settings.load().grid, False)).usable(name)
    plants = [tuple(r["plant"]["pos"]) for g in games for r in read_json(STORE.game(g.id))["rounds"] if (r.get("plant") or {}).get("pos")]
    right = [made.place(*p)[0] == site_of(made.areas.sites, p) for p in plants]
    assert len(right) > 500 and np.mean(right) > 0.99


def test_learned_areas_on_haven_are_close_to_the_hand_drawn_ones():
    result = built("haven").check
    assert result["areaRounds"] > 500 and abs(result["areaHit"] - result["areaLearned"]) <= 0.05


def test_the_outline_of_haven_fits_the_real_minimap():
    """The only place that looks at Riot's minimap. It is never saved, and no map is built from it."""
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
