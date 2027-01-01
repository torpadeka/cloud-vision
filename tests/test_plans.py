import numpy as np
import pytest

from cloudvision.analysis import plans
from cloudvision.maps.areas import BETWEEN, Areas, Site, haven
from cloudvision.maps.file import GameMap


def areas(name, sites):
    """Parts of a map 10 m wide from left to right, one for each site. Attackers' and defenders' parts are the same."""
    found = [Site(s, (1000.0 * n + 500, 0.0)) for n, s in enumerate(sites)]
    x = (np.arange(20 * len(sites)) + 0.5) * 0.5
    walk = np.stack([np.abs(x - 10 * n - 5)[:, None] for n in range(len(sites))])
    return Areas(name, found, (0.0, 0.0), walk, (x // 10).astype(int)[:, None])


HAVEN, ASCENT, LOTUS = areas("haven", "ABC"), areas("ascent", "AB"), areas("lotus", "ABC")


def names(text):
    """ "AAB-M" are five players. M is Mid, o is other and - is between."""
    return [{"M": "Mid", "o": "other", "-": BETWEEN}.get(c, c) for c in text]


# Haven, docs/haven-rules.md


@pytest.mark.parametrize(("players", "plan"), [
    ("AAAAA", "Group up toward A"), ("AAAAC", "Group up toward A"),
    ("CCCCC", "Group up toward C"), ("CCCCM", "Group up toward C"),
    ("AAACC", "Lean A"), ("AAABM", "Lean A"),
    ("CCCAA", "Lean C"), ("CCCoB", "Lean C"),
    ("AACCM", "Spread out"), ("BBBBB", "Spread out"), ("BBBBA", "Spread out"), ("MMMMM", "Spread out"),
])
def test_attack_on_haven(players, plan):
    assert plans.name("attack", names(players), HAVEN) == plan


@pytest.mark.parametrize(("players", "plan"), [
    ("AABCC", "Balanced"),
    ("AACCM", "One floating"), ("AACCo", "One floating"),
    ("AAACC", "Heavy A"),
    ("AACCC", "Heavy C"),
    ("AAABC", "Other shapes"), ("AAAAC", "Other shapes"), ("ABBCC", "Other shapes"), ("AABBC", "Other shapes"), ("AAACM", "Other shapes"),
])
def test_defense_on_haven(players, plan):
    assert plans.name("defense", names(players), HAVEN) == plan


# Other maps


@pytest.mark.parametrize(("side", "players", "where", "plan"), [
    ("defense", "AAABB", ASCENT, "3-2"), ("defense", "BBBBB", ASCENT, "0-5"), ("defense", "AAB--", ASCENT, "2-1, 2 between"),
    ("defense", "ABCCA", LOTUS, "2-1-2"), ("defense", "AABC-", LOTUS, "2-1-1, 1 between"),
    ("attack", "BBBBA", ASCENT, "Group up toward B"), ("attack", "BBBA-", ASCENT, "Lean B"), ("attack", "AABB-", ASCENT, "Spread out"),
    ("attack", "BBBBC", LOTUS, "Group up toward B"),
])
def test_other_maps(side, players, where, plan):
    assert plans.name(side, names(players), where) == plan


# Reading a match


def on_haven(right, down):
    """From the prototype's picture of Haven, in thousandths, to GRID's centimeters."""
    return (0.642728 - down / 1000) / 0.000075, (right / 1000 - 1.09345) / 0.000075


SPOT = {"A": on_haven(500, 200), "B": on_haven(350, 500), "C": on_haven(400, 700), "Mid": on_haven(700, 500), "other": on_haven(900, 500)}


def test_the_spots_of_these_tests_are_in_their_areas():
    assert {haven(*at): at for at in SPOT.values()} == SPOT


def match(*rounds, where="ascent"):
    """Each round is (attackers' x in meters, defenders' x in meters, more)."""
    found = []
    for n, (attack, defense, more) in enumerate(rounds, 1):
        positions = {f"{side}{i}": [(-5.0, x * 100.0, 0.0)] for side, spots in (("r", attack), ("b", defense)) for i, x in enumerate(spots)}
        found.append({
            "id": f"t1-1:{n}", "n": n, "winner": "red", "kills": [], "revives": [], "positions": positions | more.pop("positions", {}),
            "teams": {"red": {"side": "attack", "buy": more.pop("red", "gun")}, "blue": {"side": "defense", "buy": more.pop("blue", "gun")}},
        } | more)
    players = [{"id": f"{p}{i}", "team": team} for p, team in (("r", "red"), ("b", "blue")) for i in range(5)]
    return {"id": "t1-1", "map": where, "date": "2026-01-02", "players": players, "rounds": found}


ALL_A, TWO_THREE = (5, 5, 5, 5, 5), (5, 5, 15, 15, 15)


def read(*rounds, areas=ASCENT):
    return [(p.team, p.plan) for p in plans.read_match(match(*rounds), "ascent", areas)]


def test_both_teams_get_the_plan_of_their_own_side():
    assert read((ALL_A, TWO_THREE, {})) == [("red", "Group up toward A"), ("blue", "2-3")]


def test_a_defender_about_as_close_to_two_sites_is_in_between():
    assert read((ALL_A, (5, 5, 15, 15, 10), {}))[1] == ("blue", "2-2, 1 between")


def test_positions_count_at_10_seconds():
    walk = {"r0": [(8.0, 500.0, 0.0), (12.0, 1900.0, 0.0)], "r1": [(4.0, 500.0, 0.0), (10.5, 1900.0, 0.0)]}
    # r0 is halfway at 12 m, in B. The samples of r1 are too far apart for a line, so the last known place counts.
    assert read((ALL_A, TWO_THREE, {"positions": walk}))[0] == ("red", "Group up toward A")
    walk["r1"][0] = (9.0, 1500.0, 0.0)
    assert read((ALL_A, TWO_THREE, {"positions": walk}))[0] == ("red", "Lean A")


def test_a_player_who_died_early_counts_where_they_died():
    spot = {"r0": [(-5.0, 500.0, 0.0), (6.0, 1500.0, 0.0), (9.0, 500.0, 0.0)], "r1": [(-5.0, 1500.0, 0.0)]}
    kills = [{"t": 7.0, "killer": "b0", "victim": "r0"}]
    assert read((ALL_A, TWO_THREE, {"positions": spot, "kills": kills}))[0] == ("red", "Lean A")


def test_without_all_five_places_there_is_no_plan():
    assert read((ALL_A, TWO_THREE, {"positions": {"r3": []}})) == [("blue", "2-3")]


# Counting


def test_counts_are_split_by_team_side_and_round_type():
    found = match((ALL_A, TWO_THREE, {"red": "pistol", "blue": "pistol"}), (ALL_A, TWO_THREE, {"blue": "low"}), (ALL_A, TWO_THREE, {"winner": "blue"}), (TWO_THREE, TWO_THREE, {}))
    counted = plans.count(plans.read_match(found, "ascent", ASCENT))
    got = {(g["team"], g["side"], g["buy"]): (g["rounds"], [(p["name"], p["rounds"], p["won"]) for p in g["plans"]]) for g in counted}
    assert got == {
        ("red", "attack", "gun"): (3, [("Group up toward A", ["t1-1:2", "t1-1:3"], ["t1-1:2"]), ("Lean B", ["t1-1:4"], ["t1-1:4"])]),
        ("red", "attack", "pistol"): (1, [("Group up toward A", ["t1-1:1"], ["t1-1:1"])]),
        ("blue", "defense", "gun"): (2, [("2-3", ["t1-1:3", "t1-1:4"], ["t1-1:3"])]),
        ("blue", "defense", "low"): (1, [("2-3", ["t1-1:2"], [])]),
        ("blue", "defense", "pistol"): (1, [("2-3", ["t1-1:1"], [])]),
    }


def test_two_versions_of_a_map_are_never_counted_together():
    one = match((ALL_A, TWO_THREE, {}))
    counted = plans.count([*plans.read_match(one, "abyss-old", ASCENT), *plans.read_match(one, "abyss", ASCENT)])
    assert [(g["mapFile"], g["rounds"]) for g in counted] == [("abyss", 1)] * 2 + [("abyss-old", 1)] * 2


# When plans are off


def of_match(check):
    game_map = check and GameMap("bind", False, 9, None, ASCENT, check, [], [])
    return plans.of_match(match((ALL_A, TWO_THREE, {}), where="bind"), "bind", game_map)


@pytest.mark.parametrize(("check", "why"), [
    (None, "Plans need the map of Bind, and it is not built yet."),
    ({"usePlans": False, "areaRounds": 2, "areaHit": 1.0, "areaBase": 0.5}, "Too few rounds could test"),
    ({"usePlans": False, "areaRounds": 247, "areaHit": 0.688, "areaBase": 0.59}, "in 68.8% of 247 rounds. Always naming the same site would be right in 59.0%, and plans need to beat that by 10 points."),
])
def test_a_map_without_tested_areas_has_no_plans_and_says_why(check, why):
    found = of_match(check)
    assert why in found["why"] and found["groups"] == found["sites"] == []


def test_a_map_that_passed_has_plans():
    found = of_match({"usePlans": True})
    assert found["why"] is None and found["sites"] == ["A", "B"] and len(found["groups"]) == 2
