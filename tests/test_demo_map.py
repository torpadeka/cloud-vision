"""The made-up matches on a finished real map. Real map files stay out of the repo, so these tests draw a small one in Haven's place."""

from collections import Counter

import numpy as np
import pytest

from cloudvision import catalog, cli, demo
from cloudvision.importer.build import import_map
from cloudvision.sample import make
from cloudvision.sample.arena import CORNER, arena_on, foundry, from_file
from cloudvision.sample.grid_file import grid_xyz
from cloudvision.sample.match import play_map
from cloudvision.sample.simulate import MID, RoundSim
from cloudvision.sample.teams import TEAMS
from cloudvision.settings import Settings
from cloudvision.store import Store, read_json, write_json

ORIGIN, SIZE, CELL = (-4200, -14300), (242, 261), 50
SITES = {"A": (6368, -9250), "B": (1658, -9058), "C": (-2542, -9157)}


@pytest.fixture(scope="module")
def haven(tmp_path_factory):
    """Three lanes between two yards, laid out like the site: a map and its drawing. One room can't be reached."""
    floor = np.full(SIZE, np.nan)

    def room(low, high, left, right, height):  # meters up and to the right
        floor[low * 2 : high * 2, left * 2 : right * 2] = height

    room(10, 115, 108, 128, 100)
    room(10, 115, 4, 28, 100)
    for low in (10, 51, 98):
        room(low, low + 15, 28, 108, 100)
    room(30, 40, 60, 70, 300)
    folder = tmp_path_factory.mktemp("site-maps") / "data"
    write_json(folder / "maps" / "haven.json", {
        "map": "haven", "madeUp": False, "cell": CELL, "origin": ORIGIN, "size": SIZE,
        "floor": [None if np.isnan(z) else float(z) for z in floor.ravel()], "sites": [{"name": n, "pos": p} for n, p in SITES.items()],
    })
    write_json(folder / "drawings" / "haven.json", {"map": "haven"})
    return folder / "maps" / "haven.json"


def test_a_map_file_becomes_ground_to_play_on(haven):
    arena = from_file(haven)
    assert list(arena.sites) == ["A", "B", "C"]
    for name, (x, y) in SITES.items():
        found = grid_xyz(arena.points[arena.sites[name]].tolist(), arena.corner)
        assert max(abs(found["x"] - x), abs(found["y"] - y)) < 100 and found["z"] == 100
    assert set(arena.points[:, 2]) == {1.0}, "the room that nobody can walk to is left out"
    for target in (*arena.sites.values(), *arena.spawns.values()):
        assert np.isfinite(arena.ways_to(target)[0]).all()


def test_our_own_map_stays_where_it_was():
    assert arena_on(None) is foundry() and foundry().corner == CORNER
    assert all(len(team.style_on(2).defense[0]) == 3 for team in TEAMS)


def test_every_site_has_defenders_and_gets_attacked():
    for team in TEAMS:
        style = team.style_on(3)
        assert style.favorite in SITES and all(len(setup) == 4 and sum(setup) == 5 for setup in style.defense)
    everywhere = np.sum([setup for team in TEAMS for setup in team.style_on(3).defense], axis=0)
    assert all(everywhere), f"players on A, in mid, on B and on C: {everywhere}, {MID} is not a site"


def test_a_match_on_it_is_played_and_imported(haven, tmp_path):
    folder, store = tmp_path / "samples", Store(tmp_path / "out")
    fixture = make.fixtures()[0]
    game, series = make.play(fixture, folder, haven)
    assert game["map"] == "haven"
    make.write_table(folder / "meta" / "games.csv", [game])
    make.write_table(folder / "val" / "series.csv", [series])
    [entry] = catalog.read((folder, True)).usable(made_up=True)
    report = import_map(entry, folder, store)
    match = read_json(store.game(entry.id))
    assert report["gaps"] == [] and match["madeUp"] and match["map"] == "haven"
    arena = from_file(haven)
    for r in match["rounds"]:
        for samples in r["positions"].values():
            for _, x, y in samples:
                right, up = (y - ORIGIN[1]) / 100, (x - ORIGIN[0]) / 100
                point = arena.points[arena.closest(right, up)]
                assert max(abs(point[0] - right), abs(point[1] - up)) < 1.2


def test_defenders_are_at_the_right_site(haven, monkeypatch):
    """Sites lie close together, so an attack on one can look like an attack on the next. Defenders who go wrong have to turn around."""
    calls, plant, call = [], RoundSim._plant, RoundSim._call

    def watched_call(self):
        before = self.called
        call(self)
        if self.called != before:
            self.changes = [*getattr(self, "changes", []), (self.t, self.called)]

    def watched_plant(self, player, site):
        calls.append((site, self.called, getattr(self, "changes", [])))
        plant(self, player, site)

    monkeypatch.setattr(RoundSim, "_call", watched_call)
    monkeypatch.setattr(RoundSim, "_plant", watched_plant)
    for seed in range(3):
        play_map(from_file(haven), (TEAMS[seed], TEAMS[seed + 1]), seed=f"calls-{seed}")
    assert len(calls) > 25
    assert sum(called not in (None, site) for site, called, _ in calls) <= 0.1 * len(calls), "wrong site when the spike is planted"
    first = [(site, *changes[0]) for site, _, changes in calls if changes]
    assert sum(site != called for site, _, called in first) <= 0.2 * len(first), "wrong site at first"
    assert sum(t < 5 for _, t, _ in first) <= 0.2 * len(first), "called before the attack began"


def test_attackers_plant_on_all_three_sites(haven):
    arena, plants = from_file(haven), Counter()
    for seed in range(3):
        played = play_map(arena, (TEAMS[seed], TEAMS[seed + 1]), seed=f"plants-{seed}")
        for moment in (m for r in played.rounds for m in r.moments if m.kind == "plant"):
            right, up, _ = moment.places[moment.data["player"]]
            plants[min(arena.sites, key=lambda s: abs(arena.points[arena.sites[s]][1] - up))] += 1
    assert set(plants) == {"A", "B", "C"}


def test_the_maps_shape_counts_for_the_stamp(haven, tmp_path):
    other = tmp_path / "haven.json"
    other.write_bytes(haven.read_bytes() + b" ")
    assert len({make._version(), make._version(haven), make._version(other)}) == 3


@pytest.fixture
def settings(tmp_path, monkeypatch):
    found = Settings(project=tmp_path / "project", grid=tmp_path / "grid", data=tmp_path / "data")
    monkeypatch.setattr(cli.settings_module, "load", lambda: found)
    return found


def test_the_demo_says_where_to_get_a_missing_map(settings, capsys):
    assert cli.main(["save-demo", "--map", "haven"]) == 1
    said = capsys.readouterr().err
    assert "haven.json is missing" in said and "collect-maps" in said and "site-maps-1" in said
    assert not settings.data.exists()


def test_the_demo_on_a_real_map_never_touches_the_real_matches(settings, haven, monkeypatch):
    """They would share a file name with the real map, its tests and its models."""
    target = settings.data / "site-maps" / "data" / "maps" / "haven.json"
    target.parent.mkdir(parents=True)
    target.write_bytes(haven.read_bytes())
    write_json(Store(settings.data).map("haven"), {"real": True})
    used = {}
    monkeypatch.setattr(make, "make", lambda folder, store, progress, again, map_file: used.update(folder=folder, store=store, map_file=map_file))
    monkeypatch.setattr(make, "find_key_rounds", lambda folder, store, again, map_file: used.update(rounds=store))
    monkeypatch.setattr(demo, "save", lambda own, folder, prepared: used.update(saved=folder) or [])
    write_json(demo.folder_of(settings) / "data" / "start.json", dict.fromkeys(("round", "throw", "summary", "tip"), {"match": "demo-1-1"}))
    assert cli.main(["save-demo", "--map", "haven"]) == 0
    own = settings.data / "demo-on-haven"
    assert used["folder"].is_relative_to(own) and used["map_file"] == target and used["saved"] == settings.data / "demo"
    assert used["store"].map("haven").is_relative_to(own) and used["rounds"].map("haven").is_relative_to(own)
    assert read_json(Store(settings.data).map("haven")) == {"real": True}


def test_the_map_and_its_drawing_are_copied(haven, tmp_path):
    store = Store(tmp_path)
    make._copy_map(haven, "haven", store)
    assert store.map("haven").read_bytes() == haven.read_bytes() and read_json(store.drawing("haven")) == {"map": "haven"}
