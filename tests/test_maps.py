"""The shape of maps, on small rooms whose floor is known exactly, and on the made-up map."""

import shutil
import time

import numpy as np
import pytest
import shapely
from fastapi.testclient import TestClient
from shapely import Polygon

from cloudvision.catalog import Game
from cloudvision.library import Library
from cloudvision.maps import build as map_build
from cloudvision.maps import check, places
from cloudvision.maps.areas import BETWEEN, Ground, find_sites, learn, site_of
from cloudvision.maps.file import load
from cloudvision.maps.outline import LIMIT, polygons, straighten
from cloudvision.maps.places import Place
from cloudvision.maps.positions import Positions, Round
from cloudvision.maps.shape import build
from cloudvision.sample.arena import NAMES, foundry
from cloudvision.sample.grid_file import grid_xyz
from cloudvision.sample.teams import TEAMS
from cloudvision.server.app import create_app
from cloudvision.settings import Settings
from cloudvision.store import read_json

NOWHERE = np.zeros((0, 3), np.float32)


def stand(x0, y0, x1, y1, z=0.0, games=6):
    """Players all over a rectangle, every 25 cm. The height is a number or depends on x."""
    x, y = (a.ravel() for a in np.meshgrid(np.arange(x0 + 12.5, x1, 25), np.arange(y0 + 12.5, y1, 25)))
    height = z(x) if callable(z) else np.full(len(x), z)
    return np.column_stack([x, y, height, np.zeros((len(x), 3)), np.arange(len(x)) % games]).astype(np.float32)


def shape_of(*parts, seen=NOWHERE):
    return build(np.concatenate(parts), seen)


# Floor heights


def test_a_ramp_is_one_slope():
    made = shape_of(stand(0, 0, 1000, 1000), stand(1000, 0, 2000, 1000, z=lambda x: (x - 1000) * 0.4), stand(2000, 0, 3000, 1000, z=400))
    assert len(made.ledges) == 0 and not made.boxes and len(made.upper) == 0
    for x in range(1025, 2000, 50):
        assert made.height(x, 500)[0] == pytest.approx((x - 1000) * 0.4, abs=10)


def test_a_ledge_is_sharp():
    made = shape_of(stand(0, 0, 1000, 1000), stand(1000, 0, 2000, 1000, z=100))
    assert made.height(975, 500) == (0, False) and made.height(1025, 500) == (100, False)
    assert set(made.ledges[:, 0]) == set(made.ledges[:, 2]) == {1000}
    assert set(map(tuple, made.ledges[:, 4:])) == {(100, 0)}
    assert np.abs(made.ledges[:, 3] - made.ledges[:, 1]).sum() >= 1000


def test_a_small_step_is_no_ledge():
    assert len(shape_of(stand(0, 0, 1000, 1000), stand(1000, 0, 2000, 1000, z=40)).ledges) == 0


def test_crouching_is_the_same_floor():
    made = shape_of(stand(0, 0, 1500, 1000), stand(500, 0, 1000, 1000, z=-20))
    assert len(made.upper) == 0 and not made.boxes and len(made.ledges) == 0
    assert made.height(750, 500)[0] == pytest.approx(-10, abs=11)


def test_jumping_players_are_left_out():
    jump = stand(500, 0, 1000, 1000, z=90)
    jump[:, 5] = 200
    made = shape_of(stand(0, 0, 1500, 1000), jump)
    assert made.height(750, 500) == (0, False) and not made.boxes


def test_a_guessed_floor_is_marked():
    """Players walked through the right part, but nobody used an ability there."""
    walked = stand(1000, 0, 1300, 1000)[:, [0, 1, 6]]
    made = shape_of(stand(0, 0, 1000, 1000, z=70), seen=walked)
    assert made.height(500, 500) == (70, False)
    assert made.height(1225, 500) == (70, True)
    i, j = made.square(1225, 500)
    assert made.guessed[i, j] > made.guessed[made.square(1025, 500)] > 0


def test_two_floors_on_one_spot():
    made = shape_of(stand(0, 0, 2000, 1000), stand(500, 0, 1500, 1000, z=300))
    assert made.height(1000, 500) == (0, False), "without a last height, the lower floor"
    assert made.height(1000, 500, last=280) == (300, False)
    assert made.height(1000, 500, last=20) == (0, False)
    assert made.height(250, 500, last=300) == (0, False), "only one floor here"


def games_on(days, room=lambda n: True):
    """One game per day in a big hall. The room next to it is only used in some of them."""
    games = [Game(f"g{n}", f"g{n}", "", 1, "abyss", day, "", None, ("1", "2")) for n, day in enumerate(days)]
    hall, extra = stand(0, 0, 1000, 1000)[:, :2], stand(1000, 0, 1500, 500)[:, :2]
    seen = [np.column_stack([s, np.full(len(s), n)]) for n in range(len(days)) for s in ([hall, extra] if room(n) else [hall])]
    return Positions(games, np.zeros((0, 7), np.float32), np.concatenate(seen).astype(np.float32), [])


DAYS = [f"2025-01-{d:02}" for d in range(1, 21)]


@pytest.mark.parametrize("room", [lambda n: n < 10, lambda n: n >= 10])
def test_a_room_that_comes_or_goes_is_noticed(room):
    size, last = check.moved(games_on(DAYS, room))
    assert size == pytest.approx(20, abs=5) and last == "2025-01-10"


def test_a_map_that_stays_the_same_is_not_reported():
    assert check.moved(games_on(DAYS)) == (0, None)
    assert check.moved(games_on(DAYS, lambda n: n % 5 == 0)) == (0, None), "a room that is only used now and then"
    assert check.moved(games_on(DAYS[:15], lambda n: n < 7)) == (0, None), "too few games to tell"


def test_an_arm_where_hardly_anyone_stood_is_dropped():
    halls, way = np.concatenate([stand(0, 0, 2000, 2000), stand(5000, 0, 7000, 2000)]), np.arange(2000, 3500, 200)
    falling = np.column_stack([way, np.full(len(way), 1000), np.zeros(len(way))]).astype(np.float32)
    rope = stand(2000, 975, 3500, 1025)[:, [0, 1, 6]]
    middle = shapely.Point(3000, 1000)
    assert not shape_of(halls, seen=falling).outline.contains(middle)
    assert shape_of(halls, seen=rope).outline.contains(middle), "a narrow way that players use stays"


def test_positions_just_outside():
    made = shape_of(stand(0, 0, 1000, 1000, z=50))
    _, _, edge, _ = made.outline.bounds
    assert made.height(edge + 99, 500)[0] == 50
    assert made.height(edge + 160, 500) is None


@pytest.mark.parametrize(("games", "boxes"), [(1, 0), (2, 0), (3, 1)])
def test_a_box_needs_three_games(games, boxes):
    around = stand(0, 0, 1500, 1500)
    around = around[~((np.abs(around[:, 0] - 700) < 140) & (np.abs(around[:, 1] - 700) < 140))]
    made = shape_of(around, stand(600, 600, 800, 800, z=120, games=games))
    assert len(made.boxes) == boxes
    if boxes:
        assert (made.boxes[0].top, made.boxes[0].base) == (120, 0)
        assert made.height(700, 700)[0] == 120


def test_a_diagonal_wall_is_straight():
    i, j = np.mgrid[:60, :60]
    measured = polygons(i + j < 60, (0, 0), 25)
    wall = straighten(measured)
    assert len(wall.geoms) == 1 and len(wall.geoms[0].exterior.coords) - 1 <= 5
    far = shapely.hausdorff_distance(shapely.segmentize(wall.boundary, 20), shapely.segmentize(measured.boundary, 20))
    assert far <= LIMIT


# Sites, areas and distances

A, B = (500.0, 500.0), (5500.0, 500.0)


def plan(site, attack, game=0):
    return Round(game=game, attack=attack, defense=[], plant=site, gun=True)


@pytest.fixture(scope="module")
def hall():
    """One long room with a site at each end."""
    return Ground(shape_of(stand(0, 0, 6000, 1000)))


def test_sites_come_from_plants():
    near = [(0, 0), (150, 80), (-120, 60), (90, -140)]
    rounds = [plan((x + dx, y + dy), []) for x, y in ((2400, -3000), (2400, 3100)) for dx, dy in near * 4]
    rounds += [plan((9000, 9000), []), plan(None, [])]
    sites = find_sites("foundry", rounds)
    assert [s.name for s in sites] == ["A", "B"], "one stray plant is not a site"
    assert site_of(sites, (2500, -2700)) == "A" and site_of(sites, (9000, 9000)) == "B" and site_of(sites, None) is None
    assert [s.name for s in find_sites("unknown", rounds)] == ["Site 1", "Site 2"]


@pytest.fixture(scope="module")
def corridors():
    """Two corridors side by side, joined only at their far end. Busy enough that the gap is a wall."""
    parts = [stand(0, 0, 3000, 600), stand(0, 900, 3000, 1500), stand(2400, 600, 3000, 900)]
    return Ground(shape_of(*parts * 2))


def test_the_way_leads_around_a_wall(corridors):
    far = corridors.to(300, 300)
    behind_the_wall = far[corridors.square(300, 1200)]
    assert behind_the_wall > 45, "9 m through the wall, about 50 m on foot"
    assert behind_the_wall < 60
    assert far[corridors.square(1300, 300)] == pytest.approx(10, abs=1)


def test_areas_are_learned_from_attackers(hall):
    middle = [(3000.0, 500.0)]
    rounds = [plan(A, [(1500.0, 500.0)] * 4 + middle) for _ in range(20)] + [plan(B, [(4500.0, 500.0)] * 4 + middle) for _ in range(20)]
    areas = learn("unknown", rounds, find_sites("unknown", rounds), hall)
    one, two = site_of(areas.sites, A), site_of(areas.sites, B)
    assert areas.of("attack", 1500, 500) == one and areas.of("attack", 4500, 500) == two
    assert areas.of("attack", 3000, 500) == BETWEEN
    # Nobody attacked from here, so it says nothing about attackers. Defenders count by distance.
    assert areas.of("attack", 5800, 500) == BETWEEN and areas.of("defense", 5800, 500) == two
    assert areas.of("defense", 3100, 500) == BETWEEN, "both sites are about as far"


def test_places_are_named_by_the_way_on_foot(corridors):
    found = places.by_square([Place("Lower", (1500, 300)), Place("Upper", (300, 1200))], corridors)
    names = np.array(found["names"])[found["squares"]].reshape(corridors.open.shape)
    assert names[corridors.square(300, 300)] == "Lower", "Upper is closer, but behind the wall"


# Checks on unseen games


def positions(casts, rounds=(), games=10):
    return Positions([], casts, NOWHERE, list(rounds))


def test_heights_are_tested_on_unseen_games():
    good = check.heights(positions(stand(0, 0, 2000, 2000, games=10)))
    assert good.passed and good.games == 2 and good.on_floor == 1
    alone = [stand(3000 * g, 0, 3000 * g + 1000, 1000, games=1) for g in range(5)]
    for g, part in enumerate(alone):
        part[:, 6] = g
    few = check.heights(positions(np.concatenate(alone)))
    assert few.on_floor < 0.9 and not few.passed


@pytest.mark.parametrize(("floor", "within", "passed"), [(0.98, 0.95, True), (0.90, 0.93, True), (0.89, 0.99, False), (0.99, 0.92, False)])
def test_when_3d_is_on(floor, within, passed):
    assert check.HeightCheck(5, floor, within).passed is passed


@pytest.mark.parametrize(("rounds", "hit", "base", "passed"), [(200, 0.59, 0.41, True), (200, 0.50, 0.41, False), (29, 0.9, 0.4, False)])
def test_when_plans_are_on(rounds, hit, base, passed):
    assert check.AreaCheck(rounds, hit, base, hit).passed is passed


def test_areas_are_tested_on_newer_games(hall):
    near_a, near_b = [(1500.0, 500.0)] * 5, [(4500.0, 500.0)] * 5
    honest = [r for g in range(20) for r in (*[plan(A, near_a, g)] * 4, *[plan(B, near_b, g)] * 4)]
    result = check.areas("unknown", positions(NOWHERE, honest), hall.shape)
    assert result.passed and (result.rounds, result.hit, result.base) == (48, 1.0, 0.5)
    # In the newer games, the same starts lead to the other site.
    turned = [plan(B if r.plant == A else A, r.attack, r.game) if r.game >= 14 else r for r in honest]
    assert not check.areas("unknown", positions(NOWHERE, turned), hall.shape).passed


def test_a_map_with_too_few_games_stays_2d(tmp_path):
    games = [Game(f"{n}-1", str(n), str(n), 1, "summit", "2026-01-02", "Cup", None, ("1", "2")) for n in range(3)]
    casts = np.concatenate([stand(3000 * g, 0, 3000 * g + 1000, 1000, games=1) for g in range(3)])
    casts[:, 6] = np.repeat(np.arange(3), len(casts) // 3)
    map_build.finish("summit", Positions(games, casts, NOWHERE, []), tmp_path)
    made = load(Library(Settings(tmp_path, tmp_path, tmp_path)).store, "summit")
    assert not made.check["use3d"] and not made.check["usePlans"]
    assert not made.shape.outline.is_empty and made.place(500, 500) is None


# The made-up map


def start(data):
    """What the app does when it starts, until the made-up matches are ready."""
    library = Library(Settings(project=data / "project", grid=data / "no-grid", data=data))
    library.make_samples()
    for _ in range(1200):
        if library.samples.state in ("done", "failed"):
            break
        time.sleep(0.05)
    library.close()
    assert library.samples.for_page() == {"state": "done", "progress": 1.0, "problem": None}
    return library


@pytest.fixture(scope="module")
def started(tmp_path_factory):
    return start(tmp_path_factory.mktemp("first"))


@pytest.fixture(scope="module")
def made(started):
    return load(started.store, "foundry")


def at(right, up):
    spot = grid_xyz((right, up, 0.0))
    return spot["x"], spot["y"]


def test_the_ramp_box_and_upper_floor_are_where_the_generator_put_them(made):
    for up in range(31, 60, 2):  # A main rises by 2 m
        height, guessed = made.shape.height(*at(14, up))
        assert height == pytest.approx((up - 30) / 30 * 200, abs=10) and not guessed
    boxes = [p for p in foundry().patches if p.box]
    assert len(boxes) == 5
    for box in boxes:
        right, up = np.mean(box.corners, axis=0)
        assert made.shape.height(*at(right, up))[0] == pytest.approx(box.height[0] * 100, abs=5)
    crate = min(made.shape.boxes, key=lambda b: np.hypot(*(b.corners.mean(axis=0) - at(18.5, 70.5))))
    assert Polygon(crate.corners).equals(Polygon([at(17, 69), at(20, 69), at(20, 72), at(17, 72)]))
    balcony = at(67.5, 65)
    assert made.shape.height(*balcony, last=0) == (0, False) and made.shape.height(*balcony, last=390) == (400, False)


def test_every_made_up_place_has_its_name_and_height(started, made):
    for name, spot in NAMES["foundry"].items():
        assert made.place(*at(*spot)) == name
    squares = np.array(read_json(started.store.places("foundry"))["squares"]).reshape(made.shape.floor.shape)
    assert (squares[~np.isnan(made.shape.floor)] >= 0).all(), "also right next to a wall"
    assert [s.name for s in made.areas.sites] == ["A", "B"]
    for game in started.store.games(1):
        for r in read_json(started.store.game(game))["rounds"]:
            for samples in r["positions"].values():
                assert all(made.shape.height(x, y) for _, x, y in samples)


def test_without_the_list_places_are_near_a_site(started, tmp_path):
    (tmp_path / "maps").mkdir()
    shutil.copy(started.store.map("foundry"), tmp_path / "maps")
    plain = load(Library(Settings(tmp_path, tmp_path, tmp_path)).store, "foundry")
    assert plain.place(*at(20, 72)) == "near A" and plain.place(*at(82, 70)) == "near B"
    assert plain.place(*at(50, 48)) is None, "in the middle, no site is clearly closer"


def test_the_map_file_holds_no_match_content(started):
    data = read_json(started.store.map("foundry"))
    assert set(data) == {
        "format", "map", "madeUp", "games", "cell", "origin", "size", "floor", "guessed", "upper",
        "boxes", "outline", "ledges", "sites", "areaNames", "areas", "walk", "check",
    }

    def texts(value):
        if isinstance(value, dict):
            return set().union(*map(texts, value.values()))
        if isinstance(value, list):
            return set().union(*map(texts, value))
        return {value} if isinstance(value, str) else set()

    assert texts(data) == {"foundry", "A", "B", BETWEEN}
    raw = started.store.map("foundry").read_text()
    assert not any(name in raw for team in TEAMS for name in (team.name, *(player for player, _ in team.players)))
    squares = data["size"][0] * data["size"][1]
    assert all(len(data[k]) == squares for k in ("floor", "guessed", "areas")) and all(len(w) == squares for w in data["walk"])
    assert data["check"]["use3d"]


def test_the_server_hands_out_the_same_files(started):
    with TestClient(create_app(started.settings, started), base_url="http://127.0.0.1:8710") as client:
        for folder in ("maps", "places"):
            answer = client.get(f"/data/{folder}/foundry.json")
            # A plain web server with a copy of the output folder gives the same answer.
            assert answer.status_code == 200 and answer.content == (started.settings.data / folder / "foundry.json").read_bytes()
            assert client.get(f"/data/{folder}/haven.json").status_code == 404
            assert client.get(f"/data/{folder}/..%2Fgames%2Fdemo-1-1.json").status_code == 404


def test_the_next_start_builds_only_what_is_missing(started, tmp_path):
    data = tmp_path / "data"
    shutil.copytree(started.settings.data, data)
    file, matches = started.store.map("foundry"), lambda: {p.name: p.stat().st_mtime_ns for p in (data / "games").iterdir()}
    before, copy = matches(), data / "maps" / "foundry.json"
    old = copy.stat().st_mtime_ns
    start(data)
    assert copy.stat().st_mtime_ns == old and matches() == before
    copy.write_text('{"format":0,"map":"foundry"}')
    library = Library(Settings(data / "project", data / "no-grid", data))
    assert not library.has_map("foundry"), "a map in an older format counts as missing"
    library.close()
    start(data)
    assert copy.read_bytes() == file.read_bytes() and matches() == before
