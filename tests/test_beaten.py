from dataclasses import replace
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from cloudvision import library as libraries
from cloudvision.analysis import beaten
from cloudvision.catalog import Game
from cloudvision.library import Library, usual_games
from cloudvision.maps.areas import BETWEEN
from cloudvision.server.app import create_app

from .test_lineups import settings as two_games  # noqa: F401  (a fixture)
from .test_plans import ALL_A, ASCENT, TWO_THREE
from .test_plans import match as rounds_of

SITES = ["A", "B"]


def seen(game=1, n=1, won=False, team="red", side="attack", plan="Group up toward A", near=(0, 0), did=(), operator=False, first_kill=None, planted=False, reason="opponentEliminated"):
    sides = ({"id": team, "name": team, "agents": ["jett"]}, {"id": "blue", "name": "Blue", "agents": ["sova"]})
    return beaten.Seen(f"g{game}-1:{n}", f"g{game}-1", f"2026-01-{game:02}", n, team, side, "gun", plan, won, sides, dict(zip(SITES, near, strict=True)), frozenset(did), operator, first_kill, planted, reason, "gun", 0, True)


def rounds(*per_game, **change):
    """So many beaten rounds in each game."""
    return [seen(game, n, **change) for game, number in enumerate(per_game, 1) for n in range(1, number + 1)]


def tip(own, others=(), match_id="g1-1"):
    return beaten.tip(match_id, list(own), list(others), SITES)


def facts(found, kind="did"):
    return {f["id"]: (f["beaten"], f["worked"], f["same"]) for f in found[kind]}


# Where the facts come from


@pytest.mark.parametrize(("own", "others", "source", "number", "games"), [
    ((5, 1), (9, 9), "team", 6, 2),
    ((6,), (9, 9), "others", 18, 2),
    ((4, 1), (5, 1), "others", 6, 2),
    ((4, 1), (6,), None, 11, 2),
    ((4, 1), (4, 1), None, 10, 2),
    ((), (), None, 0, 0),
])
def test_the_first_group_with_six_beaten_rounds_from_two_games(own, others, source, number, games):
    found = tip(rounds(*own), rounds(*others, team="green"))
    assert (found["source"], found["beaten"], found["games"]) == (source, number, games)
    assert bool(found["ended"]) is bool(source)


def test_rounds_it_won_are_no_beaten_rounds():
    assert not beaten.enough(rounds(5, 9, won=True) + rounds(5))
    assert tip(rounds(5) + rounds(3, 3, won=True))["worked"] == 6


def test_without_an_answer_every_round_is_listed():
    found = tip(rounds(3, 1), rounds(0, 0, 1, team="green"))
    assert [w["round"] for w in found["watch"]] == ["g3-1:1", "g2-1:1", "g1-1:3", "g1-1:2", "g1-1:1"]
    assert found["did"] == found["ended"] == []


def test_this_match_comes_first_and_in_order():
    found = tip(rounds(2, 2, 3), match_id="g2-1")
    assert found["here"] == ["g2-1:1", "g2-1:2"]
    assert found["elsewhere"] == ["g3-1:3", "g3-1:2", "g3-1:1", "g1-1:2", "g1-1:1"]


# Rounds to watch


@pytest.mark.parametrize(("per_game", "picked"), [
    ((1, 2, 1, 2, 1), ["g5-1:1", "g4-1:2", "g3-1:1", "g2-1:2"]),
    ((3, 3), ["g2-1:3", "g2-1:2", "g1-1:3", "g1-1:2"]),
    ((1, 9), ["g2-1:9", "g2-1:8", "g2-1:7", "g1-1:1"]),
])
def test_four_rounds_newest_first_and_from_different_games(per_game, picked):
    found = tip(rounds(*per_game))
    assert [w["round"] for w in found["watch"]] == picked
    assert [t["agents"] for t in found["watch"][0]["teams"]] == [["jett"], ["sova"]]


# Facts


def test_every_fact_has_both_counts():
    own = rounds(3, 2, near=(2, 0)) + [seen(3, 1, near=(3, 0), operator=True)] + [seen(4, n, won=True, near=(2 if n < 3 else 1, 0)) for n in range(1, 10)]
    found = tip(own)
    assert facts(found) == {"near-A-2": (6, 2, False), "near-A-3": (1, 0, False), "operator": (1, 0, False)}
    assert found["worked"] == 9
    assert found["did"][0]["text"] == "Two or more defenders near A at 10 seconds"
    assert found["did"][1]["rounds"] == ["g3-1:1"]


def test_sorted_by_how_often_it_happened_and_not_by_the_difference():
    often, rare = ("smoke", "A"), ("flash", "A")
    own = [seen(1 + n % 2, n, did=[often] + [rare] * (n < 3)) for n in range(6)] + [seen(3, n, won=True, did=[often]) for n in range(6)]
    assert list(facts(tip(own))) == ["smoke-A", "flash-A"]


def test_at_most_six_facts_about_what_they_did():
    used = [(kind, "A") for kind in beaten.TYPES]
    assert len(tip(rounds(3, 3, near=(3, 0), did=used))["did"]) == 6


def test_only_the_site_of_the_plan_counts_if_it_has_one():
    did = [("recon", "A"), ("recon", "B")]
    assert list(facts(tip(rounds(3, 3, did=did, plan="Lean B")))) == ["recon-B"]
    assert list(facts(tip(rounds(3, 3, did=did, plan="Spread out")))) == ["recon-A", "recon-B"]
    found = tip(rounds(3, 3, near=(3, 0), side="defense", plan="3-2"))
    assert found["did"][0]["text"] == "Three or more attackers near A at 10 seconds"


def test_first_kills_plants_and_reasons_are_how_it_ended():
    own = rounds(3, 2, first_kill=14.4, planted=True) + [seen(3, 1, reason="bombDefused", planted=True)] + [seen(3, 2, won=True, reason="bombExploded", planted=True)]
    found = tip(own)
    assert found["did"] == []
    assert facts(found, "ended") == {"planted": (6, 1, True), "first-kill": (5, 0, False), "opponentEliminated": (5, 0, False), "bombDefused": (1, 0, False)}
    assert found["ended"][1]["text"] == "The defenders got the first kill (when beaten, half of them within 15 s)"


@pytest.mark.parametrize(("counts", "same"), [
    ((5, 6, 13, 16), True), ((5, 6, 6, 9), False), ((3, 6, 2, 4), True), ((3, 6, 1, 3), False),
    ((200, 300, 185, 300), False), ((200, 300, 186, 300), True),
])
def test_just_as_common(counts, same):
    assert beaten.just_as_common(*counts) is same


def test_a_plan_that_never_worked():
    assert facts(tip(rounds(3, 3, operator=True))) == {"operator": (6, 0, False)}


def test_a_fact_with_too_many_rounds_to_open_has_no_list():
    assert tip(rounds(20, 11, operator=True))["did"][0]["rounds"] == []
    assert len(tip(rounds(20, 10, operator=True))["did"][0]["rounds"]) == 30


# Reading a match


def played(**more):
    made = rounds_of((ALL_A, TWO_THREE, more))
    made["teams"] = [{"id": "red", "name": "Red"}, {"id": "blue", "name": "Blue"}]
    made["players"] = [p | {"agent": "sova"} for p in made["players"]]
    made["rounds"][0] = {"decided": 90.0, "casts": [], "gear": {}, "plant": None, "endReason": "timeExpired"} | made["rounds"][0]
    for info, loadout in zip(made["rounds"][0]["teams"].values(), (21_000, 24_000), strict=True):
        info["loadout"] = loadout
    return {one.team: one for one in beaten.read_match(made, "ascent", ASCENT)}


def cast(t, x, ability="recon-bolt", player="b0"):
    return {"t": t, "player": player, "ability": ability, "pos": [x * 100.0, 0.0, 0.0]}


def kill(t, killer, victim, kind="enemy"):
    return {"t": t, "kind": kind, "killer": killer, "victim": victim}


def test_reads_what_the_other_team_did():
    red = played(casts=[cast(5, 5), cast(-3, 15), cast(20, 5), cast(6, 5, "updraft"), cast(6, 5, "recon-bolt", "r0"), cast(7, 15, "unknown")], gear={"b1": {"items": ["operator"]}})["red"]
    assert (red.plan, red.won, red.near) == ("Group up toward A", True, {"A": 2, "B": 3})
    assert red.did == {("recon", "A"), ("setup", "B")}, "not after 20 seconds, no moves, and not their own"
    assert red.operator
    assert [s["name"] for s in red.sides] == ["Red", "Blue"]


def test_what_happens_after_the_round_was_decided_does_not_count():
    assert played(casts=[cast(5, 5)], decided=4.0)["red"].did == frozenset()


def test_a_dead_defender_is_not_near_a_site():
    red = played(kills=[kill(4.0, "r0", "b0")])["red"]
    assert red.near == {"A": 1, "B": 3}


def test_the_first_kill_belongs_to_the_team_that_got_it():
    both = played(kills=[kill(3.0, "b0", "b1", "team"), kill(9.0, "b0", "r0"), kill(5.0, "r1", "b2")])
    assert (both["red"].first_kill, both["blue"].first_kill) == (None, 5.0)


def test_between_two_sites_is_near_none():
    assert BETWEEN not in played()["red"].near


# All plans of a match


def test_reads_the_whole_map_only_if_a_team_has_too_few_rounds():
    made = rounds_of((ALL_A, TWO_THREE, {}))
    calls = []

    def everyone():
        calls.append(1)
        return rounds(3, 3, team="green") + rounds(9, 9, team="red")

    game_map = SimpleNamespace(areas=ASCENT, check={"usePlans": True})
    found = beaten.of_match(made, "ascent", game_map, {"red": rounds(3, 3)}, {}, everyone)
    assert [(t["plan"], t["source"]) for t in found["tips"]] == [("Group up toward A", "team")] and not calls
    own = {"red": rounds(1) + rounds(1, plan="Lean A")}
    found = beaten.of_match(made, "ascent", game_map, own, {"red": 2}, everyone)
    assert [(t["plan"], t["source"], t["beaten"], t["missing"]) for t in found["tips"]] == [("Group up toward A", "others", 6, 2), ("Lean A", None, 1, 2)]
    assert calls == [1], "once for all plans, and without this team's other games"


def test_kinds_of_buys_are_never_mixed():
    own = {"red": rounds(3, 2) + [replace(one, buy="low") for one in rounds(0, 0, 4)]}
    found = beaten.of_match(rounds_of((ALL_A, TWO_THREE, {})), "ascent", SimpleNamespace(areas=ASCENT, check={"usePlans": True}), own, {}, list)
    assert [(t["buy"], t["beaten"], t["source"]) for t in found["tips"]] == [("gun", 5, None), ("low", 4, None)]


def test_without_plans_it_says_why():
    found = beaten.of_match(rounds_of((ALL_A, TWO_THREE, {})), "ascent", None, {}, {}, list)
    assert found == {"format": 2, "id": "t1-1", "why": "Plans need the map of Ascent, and it is not built yet.", "tips": []}


def test_the_usual_games_are_the_open_one_and_the_five_latest_others():
    games = [Game(f"g{n}-1", f"g{n}", "", 1, "haven", f"2026-01-0{n}", "", None, ("red", "blue") if n != 8 else ("blue", "green")) for n in range(1, 10)]
    dates = {g.series: g.date for g in games}
    assert [g.id for g in usual_games(games, "red", games[0], dates)] == ["g1-1", "g9-1", "g7-1", "g6-1", "g5-1", "g4-1"]
    assert [g.id for g in usual_games(games, "red", games[8], dates)] == ["g9-1", "g7-1", "g6-1", "g5-1", "g4-1", "g3-1"]
    dates["g3"] = "2026-01-04"
    dates["g4"] = "2026-01-03"
    assert [g.id for g in usual_games(games, "red", games[0], dates)][-1] == "g3-1", "by the date of the series, as the web app does"


def test_counts_only_imported_games_of_the_same_kind_and_map_version(two_games, monkeypatch):  # noqa: F811
    found = Library(two_games)
    games = found._catalog.games
    for name in ("demo-1-1", "demo-2-1"):
        games[name] = replace(games[name], map="abyss", date=f"2026-12-0{name[5]}")
    first = games["demo-1-1"]
    games["demo-3-1"] = replace(first, id="demo-3-1", date="2026-12-03")
    games["demo-4-1"] = replace(first, id="demo-4-1", date="2020-01-04")
    games["77-1"] = replace(first, id="77-1", date="2026-12-05", made_up=False)
    for name in ("demo-4-1", "77-1"):
        found.store.game(name).write_bytes(found.store.game("demo-1-1").read_bytes())
    found.store.map(first.map_file).parent.mkdir(parents=True, exist_ok=True)
    found.store.map(first.map_file).write_text("{}")
    read = []

    def read_match(match, map_file, areas):
        read.append(match["id"])
        return [replace(seen(team="demo-t1"), id=f"{match['id']}:1", game=match["id"])]

    monkeypatch.setattr(libraries, "load_map", lambda store, name: SimpleNamespace(areas=ASCENT, check={"usePlans": True}))
    monkeypatch.setattr(beaten, "read_match", read_match)
    [only] = found.beaten("demo-1-1")["tips"]
    assert (only["here"], only["elsewhere"], only["missing"]) == (["demo-1-1:1"], ["demo-2-1:1"], 1)
    assert sorted(read) == ["demo-1-1", "demo-2-1"], "each game is read once"
    assert games["demo-4-1"].map_file != first.map_file, "an older version of the map"
    found.beaten("demo-2-1")
    assert len(read) == 2, "and kept"


def test_the_server_answers_only_for_imported_matches(two_games):  # noqa: F811
    with TestClient(create_app(two_games), base_url="http://127.0.0.1:8710") as server:
        assert server.get("/data/beaten/demo-1-1.json").json()["id"] == "demo-1-1"
        for name in ("demo-9-1", "..%2Fgames%2Fdemo-1-1"):
            assert server.get(f"/data/beaten/{name}.json").status_code == 404, name
