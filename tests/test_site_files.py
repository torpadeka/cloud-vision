import json

import pytest

from cloudvision import cli, demo, site_files
from cloudvision.maps.file import FORMAT as MAP_FORMAT
from cloudvision.maps.flat import FORMAT as DRAWING_FORMAT
from cloudvision.site_files import NOTICE_FILE, NotCollected, check, collect
from cloudvision.store import Store, read_json, write_json

from .test_demo import settings  # noqa: F401  one made-up and one real match, both imported

FAKE_KEY = "sk-or-v1-" + "0a" * 32


def shape(name, **change):
    """Two squares of floor and one without."""
    return {
        "format": MAP_FORMAT, "map": name, "madeUp": False, "games": 40, "cell": 50, "origin": [-50, 0], "size": [1, 3],
        "floor": [0, 20, None], "guessed": [0, 1, 0], "upper": [[0, 1, 300]], "boxes": [{"corners": [[0, 0], [50, 0], [50, 50]], "top": 90, "base": 0}],
        "outline": [[[0, 0], [50, 0], [50, 100]]], "ledges": [[0, 0, 50, 0, 90, 0]], "sites": [{"name": "A", "pos": [25, 25]}],
        "areaNames": ["between", "A"], "areas": [1, 0, None], "walk": [[0, 1, None]],
        "check": {
            "heldBack": 8, "onFloor": 1.0, "onOwnSquare": 1.0, "within30cm": 0.97, "guessedFloor": 0.5, "guessedSeen": 0.0, "changedArea": 0.0, "movedArea": 0,
            "use3d": True, "why2d": None, "areaRounds": 40, "areaHit": 0.8, "areaBase": 0.5, "areaLearned": 0.8, "usePlans": True,
        },
    } | change


def drawing(name, **change):
    return {
        "format": DRAWING_FORMAT, "map": name, "madeUp": False, "outline": [[[0, 0], [50, 0], [50, 100]]],
        "surfaces": [
            {"kind": "floor", "rings": [[[0, 0], [50, 0], [50, 50]]], "height": 0.5},
            {"kind": "ramp", "rings": [[[0, 0], [50, 0], [50, 50]]], "low": 0, "high": 1, "foot": [0, 0], "top": [50, 0]},
            {"kind": "block", "rings": [[[0, 0], [50, 0], [50, 50]]]},
        ],
        "ledges": [[[0, 0], [50, 0]]], "sites": [{"name": "A", "pos": [25, 25]}], "names": [{"name": "A Lobby", "pos": [25, 25]}],
    } | change


@pytest.fixture
def store(tmp_path):
    """Haven is ready. The others each have a reason to stay on the PC."""
    found = Store(tmp_path / "out")
    write_json(found.map("haven"), shape("haven"))
    write_json(found.drawing("haven"), drawing("haven"))
    write_json(found.places("haven"), {"format": 1, "map": "haven", "names": ["A Lobby"], "squares": [0, 0, -1]})
    for name, change in {"summit": {"games": 3}, "abyss-old": {}, "bind": {"format": 1}, "foundry": {"madeUp": True, "games": 8}}.items():
        write_json(found.map(name), shape(name, **change))
    for name in ("summit", "foundry"):
        write_json(found.drawing(name), drawing(name))
    return found


def saved(folder):
    return sorted(f.relative_to(folder).as_posix() for f in folder.rglob("*") if f.is_file())


def test_only_finished_real_maps_are_collected_and_the_rest_says_why(store):
    for made_from_one_match in (store.game("2912345-1"), store.report("2912345-1"), store.site_chances("2912345-1"), store.win_chances("2912345-1")):
        write_json(made_from_one_match, {"format": 1})
    for about_a_model in (store.site_test("haven"), store.win_test("real")):
        write_json(about_a_model, {"format": 1})
    done = collect(store)
    assert saved(done.folder) == ["data/drawings/haven.json", "data/maps/haven.json", NOTICE_FILE]
    assert read_json(done.folder / "data" / "maps" / "haven.json") == shape("haven")
    assert read_json(done.folder / "data" / "drawings" / "haven.json") == drawing("haven", names=[]), "place names stay on the PC"
    assert "NOT under the MIT license" in (done.folder / NOTICE_FILE).read_text()
    assert list(done.left_out) == ["abyss-old", "bind", "summit"]
    assert "build-map abyss" in done.left_out["abyss-old"] and "another version" in done.left_out["bind"] and "only 3 matches" in done.left_out["summit"]
    size = sum((done.folder / "data" / kind / "haven.json").stat().st_size for kind in ("maps", "drawings"))
    assert (done.total.files, done.total.plain) == (2, size) and 0 < done.total.packed < size


def test_collecting_again_drops_maps_that_are_gone(store):
    write_json(store.drawing("abyss-old"), drawing("abyss-old"))
    assert list(collect(store).maps) == ["abyss-old", "haven"]
    store.map("abyss-old").unlink()
    folder = collect(store).folder
    assert "data/maps/abyss-old.json" not in saved(folder)
    assert [p.name for p in store.root.glob("site-maps*")] == ["site-maps"]


def test_a_bad_map_keeps_the_last_good_folder(store):
    folder = collect(store).folder
    write_json(store.map("haven"), shape("haven", players=[]))
    with pytest.raises(NotCollected, match='has "players"'):
        collect(store)
    assert read_json(folder / "data" / "maps" / "haven.json") == shape("haven")


def test_a_folder_of_someone_else_stays(store):
    folder = site_files.folder_of(store)
    folder.mkdir()
    (folder / "notes.txt").write_text("mine")
    with pytest.raises(NotCollected, match="holds something else"):
        collect(store)
    assert (folder / "notes.txt").read_text() == "mine"


def test_the_commands(store, monkeypatch, capsys):
    monkeypatch.setenv("CLOUDVISION_DATA_DIR", str(store.root))
    assert cli.main(["collect-maps"]) == 0
    out = capsys.readouterr().out
    assert "1 real maps in 2 files, 0.0 MB" in out and "summit stays on this computer: it comes from only 3 matches" in out
    folder = site_files.folder_of(store)
    assert cli.main(["check-site", str(folder)]) == 0
    write_json(folder / "data" / "win-chances" / "2912345-1.json", {"format": 1, "id": "2912345-1"})
    assert cli.main(["check-site", str(folder)]) == 1
    assert "data/win-chances/2912345-1.json" in capsys.readouterr().out
    assert cli.main(["check-site", str(folder / "not-there")]) == 1, "nothing to check is no pass"
    store.map("haven").unlink()
    assert cli.main(["collect-maps"]) == 1
    assert "No real map is ready" in capsys.readouterr().err


@pytest.fixture
def site(settings, store):  # noqa: F811
    """What goes online: the demo with the real maps on top."""
    demo.save(settings)
    folder = demo.folder_of(settings)
    for name, one in (("maps", shape), ("drawings", drawing), ("places", None)):
        content = one("foundry", madeUp=True, games=8) if one is shape else one("foundry", madeUp=True) if one else {"format": 1, "map": "foundry", "names": ["Yard"]}
        write_json(folder / "data" / name / "foundry.json", content)
    maps = collect(store).folder
    for path in saved(maps):
        (folder / path).parent.mkdir(exist_ok=True)
        (folder / path).write_bytes((maps / path).read_bytes())
    return folder


def test_the_whole_site_passes_with_and_without_the_real_maps(site):
    assert check(site) == []
    for path in ("data/maps/haven.json", "data/drawings/haven.json", NOTICE_FILE):
        (site / path).unlink()
    assert check(site) == []


def at(path, value):
    return lambda site: write_json(site / path, value)


def change(path, **new):
    return lambda site: write_json(site / path, read_json(site / path) | new)


@pytest.mark.parametrize(("path", "spoil"), [
    *((f"data/{kind}/2912345-1.json", at(f"data/{kind}/2912345-1.json", {"format": 1, "id": "2912345-1"})) for kind in sorted(site_files.PER_MATCH)),
    ("data/win-chances/demo-1-1.json", at("data/win-chances/demo-1-1.json", {"format": 1, "id": "2912345-1"})),
    ("data/games/demo-1-1.json", change("data/games/demo-1-1.json", madeUp=False)),
    ("data/players/demo-2-1.json", at("data/players/demo-2-1.json", {"format": 1, "id": "demo-2-1"})),
    ("data/catalog.json", at("data/catalog.json", {"format": 1, "series": [{"id": "demo-1", "madeUp": True}, {"id": "2912345", "madeUp": False}]})),
    ("data/catalog.json", at("data/catalog.json", {"format": 1, "series": [{"id": "2912345", "madeUp": True}]})),
    ("data/catalog.json", at("data/catalog.json", [])),
    ("data/start.json", change("data/start.json", summary={"match": "2912345-1"})),
    ("data/start.json", change("data/start.json", tip={"team": "2912", "name": "x", "map": "foundry", "side": "attack", "plan": "Lean A", "beaten": 6, "worked": 1})),
    ("data/start.json", change("data/start.json", tip={"plan": "Lean A"})),
    ("data/start.json", change("data/start.json", summary={"match": "demo-1-1", "positions": []})),
    ("data/start.json", change("data/start.json", note="x")),
    ("data/site-tests/haven.json", at("data/site-tests/haven.json", {"format": 1})),
    ("data/models/haven.pkl", at("data/models/haven.pkl", 1)),
    ("data/minimaps/haven.json", at("data/minimaps/haven.json", {"left": 1})),
    ("data/places/haven.json", at("data/places/haven.json", {"format": 1, "map": "haven", "names": ["A Lobby"], "squares": [0]})),
    ("data/drawings/haven.json", change("data/drawings/haven.json", names=[{"name": "A Lobby", "pos": [1, 1]}])),
    ("data/drawings/lotus.json", at("data/drawings/lotus.json", drawing("lotus", names=[]))),
    ("data/maps/lotus.json", at("data/maps/lotus.json", shape("haven"))),
    ("data/maps/lotus.json", at("data/maps/lotus.json", shape("lotus", madeUp=True, games=1))),
    ("data/maps/haven.json", change("data/maps/haven.json", games=9)),
    ("data/maps/haven.json", lambda site: (site / NOTICE_FILE).unlink()),
    ("data/notes.txt", lambda site: (site / "data" / "notes.txt").write_text("x")),
    ("swings.json", at("swings.json", {"format": 1, "id": "2912345-1"})),
    ("assets/app.js", lambda site: ((site / "assets").mkdir(), (site / "assets" / "app.js").write_text(f"k='{FAKE_KEY}'"))),
    ("data/games/demo-1-1.json", change("data/games/demo-1-1.json", note=FAKE_KEY)),
])
def test_what_may_not_go_online_is_named(site, path, spoil):
    spoil(site)
    assert path in [p.path for p in check(site)]


def test_riots_pictures_are_found_under_any_name(site, tmp_path):
    pictures = tmp_path / "pictures"
    pictures.mkdir()
    (pictures / "haven.png").write_bytes(b"\x89PNG haven")
    (site / "background.png").write_bytes(b"\x89PNG haven")
    assert [p.path for p in check(site, pictures)] == ["background.png"]


@pytest.mark.parametrize("wrong", [
    {"seriesId": "2912345"},
    {"floor": [0, 20, None, 31]},
    {"guessed": [0, 1]},
    {"floor": [0, 3.5, None]},
    {"walk": [[0, 1, None], [0, 1, None]]},
    {"upper": [[0, 1, 300, 12]]},
    {"outline": [[[0, 0, 7]]]},
    {"map": "2912345-1"},
    {"sites": [{"name": "TenZ", "pos": [1, 2]}]},
    {"areaNames": ["between", "Sentinels"]},
    {"boxes": [{"corners": [], "top": 1, "base": 0, "round": 3}]},
    {"check": shape("haven")["check"] | {"why2d": "Sentinels beat LOUD"}},
    {"check": shape("haven")["check"] | {"onFloor": "2912345"}},
    {"games": True},
])
def test_a_map_file_can_hold_nothing_but_the_map(wrong):
    from cloudvision.maps.content import map_problem

    assert map_problem(json.dumps(shape("haven")).encode()) is None
    assert map_problem(json.dumps(shape("haven", **wrong)).encode())


def test_a_hidden_second_value_or_a_missing_part_is_found():
    from cloudvision.maps.content import map_problem

    text = json.dumps(shape("haven"))
    assert map_problem(text.replace('"games": 40', '"games": "2912345", "games": 40').encode()) == "the same name twice"
    assert map_problem(json.dumps({k: v for k, v in shape("haven").items() if k != "check"}).encode()) == 'no "check"'
