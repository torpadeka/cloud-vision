"""Checks against real matches. They are skipped when the GRID data is not on this computer.

The expected numbers were counted by hand and by a separate script for the prototype.
"""

from collections import Counter

import pytest

from cloudvision import catalog, settings
from cloudvision.importer.build import import_map
from cloudvision.maps.areas import find_sites, site_of
from cloudvision.maps.positions import Round
from cloudvision.store import Store, read_json

pytestmark = pytest.mark.grid

FLYQUEST_RED = "52324"
SERIES = ("2934512", "2934536", "2934538", "2934566", "2934574", "2972883")


@pytest.fixture(scope="module")
def havens(tmp_path_factory):
    """FlyQuest Red's six Haven games from the prototype."""
    grid, out = settings.load().grid, Store(tmp_path_factory.mktemp("out"))
    found = [g for g in catalog.read((grid, False)).usable("haven") if g.series in SERIES]
    reports = [import_map(g, grid, out) for g in found]
    return [read_json(out.game(g.id)) for g in found], reports


def test_all_rounds_are_there(havens):
    matches, reports = havens
    assert len(matches) == 6
    assert sum(len(m["rounds"]) for m in matches) == 143
    assert [r["gaps"] for r in reports if any(g["what"] in ("round-left-out", "score", "players") for g in r["gaps"])] == []


@pytest.mark.parametrize(("side", "rounds", "won", "buys"), [
    ("defense", 76, 49, {"gun": 63, "low": 7, "pistol": 6}),
    ("attack", 67, 31, {"gun": 57, "low": 4, "pistol": 6}),
])
def test_wins_and_round_types(havens, side, rounds, won, buys):
    mine = [r for m in havens[0] for r in m["rounds"] if r["teams"][FLYQUEST_RED]["side"] == side]
    assert len(mine) == rounds
    assert sum(r["winner"] == FLYQUEST_RED for r in mine) == won
    assert Counter(r["teams"][FLYQUEST_RED]["buy"] for r in mine) == buys


@pytest.mark.parametrize(("side", "lost"), [
    ("defense", {"A": 14, "C": 10, "B": 2, None: 1}),
    ("attack", {None: 21, "C": 10, "A": 4, "B": 1}),
])
def test_lost_rounds_by_plant(havens, side, lost):
    rounds = [r for m in havens[0] for r in m["rounds"]]
    spots = [(r.get("plant") or {}).get("pos") for r in rounds]
    sites = find_sites("haven", [Round(0, [], [], tuple(p) if p else None, False) for p in spots])
    mine = [n for n, r in enumerate(rounds) if r["teams"][FLYQUEST_RED]["side"] == side and r["winner"] != FLYQUEST_RED]
    assert Counter(site_of(sites, spots[n]) for n in mine) == lost


def test_every_round_can_be_replayed(havens):
    for match in havens[0]:
        assert len(match["players"]) == 10
        for r in match["rounds"]:
            assert len(r["positions"]) == 10 and all(r["positions"].values())
            assert r["start"] < 0 < r["decided"] <= r["end"]
            assert all(r["start"] <= c["t"] <= r["end"] for c in r["casts"])
            assert [k["t"] for k in r["kills"]] == sorted(k["t"] for k in r["kills"])
