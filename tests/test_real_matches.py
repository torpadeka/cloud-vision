"""Checks against real matches. They are skipped when the GRID data is not on this computer.

The expected numbers were counted by hand and by a separate script for the prototype.
"""

from collections import Counter

import numpy as np
import pytest

from cloudvision import catalog, settings
from cloudvision.ai import player_plan
from cloudvision.analysis import lineups, plans, playbook, signs
from cloudvision.importer.build import import_map
from cloudvision.maps.areas import Areas, find_sites, site_of
from cloudvision.maps.file import load as load_map
from cloudvision.maps.positions import _round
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
def test_lost_rounds_by_plant_site(havens, side, lost):
    rounds = [_round(r, {p["id"]: p["team"] for p in m["players"]}) for m in havens[0] for r in m["rounds"]]
    sites = find_sites("haven", rounds)
    assert [s.name for s in sites] == ["A", "B", "C"]
    assert Counter(site_of(sites, r.plant) for r in rounds if r.teams[side] == FLYQUEST_RED and r.winner != FLYQUEST_RED) == lost


@pytest.mark.parametrize(("side", "expected"), [
    ("attack", {"Group up toward A": (19, 11), "Spread out": (17, 9), "Group up toward C": (10, 4), "Lean C": (6, 2), "Lean A": (5, 2)}),
    ("defense", {"Balanced": (17, 10), "One floating": (14, 12), "Other shapes": (14, 10), "Heavy C": (10, 5), "Heavy A": (8, 6)}),
])
def test_plans_in_gun_rounds(havens, side, expected):
    # Haven's areas are drawn by hand, so they need no map file.
    areas = Areas("haven", [], (0, 0), np.zeros((0, 1, 1)), np.zeros((1, 1)))
    counted = plans.count(one for m in havens[0] for one in plans.read_match(m, "haven", areas))
    [group] = [g for g in counted if (g["team"], g["side"], g["buy"]) == (FLYQUEST_RED, side, "gun")]
    assert {p["name"]: (len(p["rounds"]), len(p["won"])) for p in group["plans"]} == expected
    assert group["rounds"] == sum(n for n, _ in expected.values())


def test_every_round_can_be_replayed(havens):
    for match in havens[0]:
        assert len(match["players"]) == 10
        for r in match["rounds"]:
            assert len(r["positions"]) == 10 and all(r["positions"].values())
            assert r["start"] < 0 < r["decided"] <= r["end"]
            assert all(r["start"] <= c["t"] <= r["end"] for c in r["casts"])
            assert [k["t"] for k in r["kills"]] == sorted(k["t"] for k in r["kills"])


def test_lineups_of_the_report_set(havens):
    """Section 14.6 in docs/haven-rules.md."""
    found = lineups.find(havens[0], FLYQUEST_RED, None)
    assert {side: len(rounds) for side, rounds in found["rounds"].items()} == {"attack": 67, "defense": 76}
    assert Counter(a["side"] for a in found["abilities"] for _ in a["spots"]) == {"defense": 38, "attack": 43}
    most = {a["ability"]: a["spots"][0] for a in found["abilities"] if a["side"] == "defense" and a["agent"] == "viper" and a["spots"]}
    assert most["toxic-screen"]["rounds"] == 57
    assert most["poison-cloud"]["rounds"] == 47
    latest = found["games"][-1]
    assert not any(t["round"].startswith(latest) for t in most["poison-cloud"]["throws"]), "gone in the latest game"
    assert lineups.find(havens[0][::-1], FLYQUEST_RED, None) == found


def test_early_signs_of_the_report_set(havens):
    """Section 14.6 in docs/haven-rules.md."""
    matches, game_map = havens[0], load_map(Store(settings.load().data), "haven")
    if game_map is None:
        pytest.skip("the map of Haven is not built")
    found = lineups.find(matches, FLYQUEST_RED, game_map.place)
    counted = signs.of_team(found, matches, "haven", game_map)
    attack = next(g for g in counted["groups"] if g["side"] == "attack")
    by_plan = {p["name"]: p for p in attack["plans"]}
    toward_c = by_plan["Group up toward C"]
    assert (attack["rounds"], len(toward_c["rounds"]), len(toward_c["won"])) == (57, 10, 4)

    def sign(plan, ability):
        one = next(s for s in by_plan[plan]["signs"] if s["ability"] == ability)
        spot = next(a for a in found["abilities"] if a["side"] == "attack" and a["player"] == one["player"] and a["ability"] == ability)["spots"][one["spot"] - 1]
        return spot["place"], len(one["followed"]), len(one["rounds"]), len(one["late"])

    assert sign("Group up toward C", "poison-cloud") == ("C Lobby", 10, 13, 4)
    assert sign("Group up toward A", "shrouded-step") == ("A Lobby", 8, 9, 0)
    assert all(len(p["signs"]) <= 3 for g in counted["groups"] for p in g["plans"])


def test_the_scouting_report_of_the_report_set(havens):
    """The examples in the spec of `add-scouting-report`."""
    matches, game_map = havens[0], load_map(Store(settings.load().data), "haven")
    if game_map is None:
        pytest.skip("the map of Haven is not built")
    found = playbook.of_team(matches, FLYQUEST_RED, "haven", game_map)
    assert {side: (len(s["rounds"]), len(s["won"]), len(s["buys"]["gun"]["rounds"])) for side, s in found["sides"].items()} == {"attack": (67, 31, 57), "defense": (76, 49, 63)}
    attack = found["plans"]["groups"][0]
    plan = next(p for p in attack["plans"] if p["name"] == "Group up toward C")
    assert (len(plan["rounds"]), attack["rounds"], len(plan["won"])) == (10, 57, 4)
    assert {p["site"]: len(p["rounds"]) for p in plan["plants"]} == {"C": 5, "A": 1} and len(plan["noPlant"]) == 4
    assert all(len(g["players"]) == 5 for g in found["games"])

    lost = {side: {row["plant"]: (len(row["rounds"]), len(row["bothFull"])) for row in s["lost"]} for side, s in found["sides"].items()}
    assert {plant: n for plant, (n, _) in lost["defense"].items()} == {"A": 14, "B": 2, "C": 10, "none": 1}
    assert {plant: n for plant, (n, _) in lost["attack"].items()} == {"A": 4, "B": 1, "C": 10, "none": 21}
    assert (lost["defense"]["A"], lost["defense"]["C"]) == ((14, 9), (10, 5))

    names = {p["id"]: p["name"] for g in found["games"] for p in g["players"]}
    gone = [h for h in found["changes"]["defense"] if h["mark"] == "gone"]
    assert [(names[h["player"]], h["ability"], h["place"], sum(map(len, h["games"]))) for h in gone] == [("melya", "poison-cloud", "C Link", 47), ("edith", None, None, 27)]
    assert all(gone[0]["games"][:5]) and not gone[0]["games"][5] and all(gone[0]["played"])

    fewer = playbook.of_team(matches[1:], FLYQUEST_RED, "haven", game_map)
    gone = {r["id"] for r in matches[0]["rounds"]}
    assert gone and not any(i in str(fewer) for i in gone), "a game that was left out is in no number"
    assert sum(len(s["rounds"]) for s in fewer["sides"].values()) == 143 - len(gone)


def test_the_player_plan_of_the_report_set(havens):
    matches, game_map = havens[0], load_map(Store(settings.load().data), "haven")
    if game_map is None:
        pytest.skip("the map of Haven is not built")
    report = playbook.of_team(matches, FLYQUEST_RED, "haven", game_map)
    found = lineups.find(matches, FLYQUEST_RED, game_map.place)
    found["plans"] = signs.of_team(found, matches, "haven", game_map)
    sign = (
        "used Poison Cloud from C Lobby, usually as the barriers dropped, the team had 4 or 5 players toward C at 10 seconds in 10 of 13 gun rounds."
        " In 4 of those 13 rounds the lineup came after 10 seconds, too late to be a sign."
    )
    assert any(sign in f.text for f in player_plan.facts_for(report, found, "FlyQuest Red", ["A", "C"], "attack"))
    # Two other plans were used more, so this one is on the page only without them.
    attack = report["plans"]["groups"][0]
    attack["plans"] = [p for p in attack["plans"] if p["name"] == "Group up toward C"]
    first = player_plan.facts_for(report, found, "FlyQuest Red", ["A", "C"], "attack")[0]
    assert first.text == "FlyQuest Red had 4 or 5 players toward C at 10 seconds in 10 of 57 gun rounds."
