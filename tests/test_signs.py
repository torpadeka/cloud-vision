from types import SimpleNamespace

import pytest

from cloudvision.analysis import lineups, signs

from .test_plans import ALL_A, ASCENT, TWO_THREE
from .test_plans import match as rounds_of


def spot(t, *rounds):
    """Each round is its number, or its number and the time of the throw."""
    throws = [{"round": str(r[0]), "t": r[1]} if isinstance(r, tuple) else {"round": str(r), "t": t} for r in rounds]
    return {"t": t, "throws": throws}


def found(*spots, side="attack", plan_a=range(1, 7), rounds=range(1, 13)):
    """The first six of twelve gun rounds are plan A."""
    ability = {"side": side, "player": "r1", "agent": "viper", "ability": "poison-cloud", "spots": list(spots)}
    plan_of = {str(r): "A" if r in plan_a else "other" for r in rounds}
    return [(s["spot"], len(s["followed"]), len(s["rounds"]), s["late"]) for s in signs.find({"abilities": [ability]}, "attack", "A", plan_of)]


@pytest.mark.parametrize(("rounds", "sign"), [
    ([1, 2, 3, 4], True), ([1, 2, 3], False), ([1, 2, 3, 7], False),
    ([1, 2, 3, 4, 5, 6, 7, 8, 9, 10], True), ([1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11], False),
])
def test_needs_four_times_and_sixty_percent(rounds, sign):
    assert bool(found(spot(0, *rounds))) is sign


def test_its_usual_time_is_8_seconds_at_most():
    assert found(spot(8.0, 1, 2, 3, 4))
    assert found(spot(-20.0, 1, 2, 3, 4)), "before the barriers drop"
    assert not found(spot(8.001, 1, 2, 3, 4))


def test_only_gun_rounds_with_a_known_plan_count():
    assert found(spot(0, 1, 2, 3, 4, 20, 21, 22, 23)) == [(1, 4, 4, [])]
    assert not found(spot(0, 1, 2, 3, 20))


def test_a_round_counts_once_and_its_first_throw_decides_if_it_was_late():
    assert found(spot(0, (1, 15.0), (1, 2.0), (2, 10.0), (3, 10.1), (4, 0.0))) == [(1, 4, 4, ["3"])]


def test_the_other_side_gives_no_sign():
    assert found(spot(0, 1, 2, 3, 4), side="defense") == []


def test_three_at_most_and_the_most_frequent_first():
    spots = [spot(0, 1, 2, 3, 4), spot(0, 1, 2, 3, 4, 5, 7), spot(0, 1, 2, 3, 4, 5), spot(0, 1, 2, 3, 4, 7), spot(0, 1, 2, 3, 4, 5, 6)]
    assert [s[:3] for s in found(*spots)] == [(5, 6, 6), (3, 5, 5), (2, 5, 6)]


def test_signs_stand_next_to_the_plans_of_the_same_games():
    def game(n, *rounds):
        made = rounds_of(*[(ALL_A, TWO_THREE, {"red": buy}) for buy in rounds])
        made |= {"id": f"g{n}-1", "date": f"2026-01-0{n}"}
        made["players"] = [p | {"name": p["id"], "agent": "viper"} for p in made["players"]]
        cast = {"id": "c1", "t": 1.0, "player": "r0", "ability": "poison-cloud", "slot": "GRENADE", "pos": [0.0, 0.0, 0.0], "view": [1.0, 0.0, 0.0], "precision": "good"}
        for r in made["rounds"]:
            r |= {"id": f"g{n}-1:{r['n']}", "decided": 90.0, "casts": [cast]}
        return made

    matches = [game(1, "pistol", "gun", "gun"), game(2, "gun", "gun", "low")]
    counted = lineups.find(matches, "red", None)
    game_map = SimpleNamespace(areas=ASCENT, check={"usePlans": True})
    made = signs.of_team(counted, matches, "ascent", game_map)
    [group] = made["groups"]
    assert (made["why"], made["sites"], group["team"], group["side"], group["buy"], group["rounds"]) == (None, ["A", "B"], "red", "attack", "gun", 4)
    [plan] = group["plans"]
    assert plan["name"] == "Group up toward A"
    assert plan["signs"] == [{"player": "r0", "agent": "viper", "ability": "poison-cloud", "spot": 1, "rounds": ["g1-1:2", "g1-1:3", "g2-1:1", "g2-1:2"], "followed": ["g1-1:2", "g1-1:3", "g2-1:1", "g2-1:2"], "late": []}]
    assert signs.of_team(counted, matches[::-1], "ascent", game_map) == made, "in any order"


def test_without_plans_it_says_why():
    made = signs.of_team({"team": "red", "abilities": []}, [rounds_of((ALL_A, TWO_THREE, {}))], "ascent", None)
    assert made == {"why": "Plans need the map of Ascent, and it is not built yet.", "sites": [], "groups": []}
