from dataclasses import replace
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from cloudvision import demo, site_files
from cloudvision.analysis import playbook
from cloudvision.library import Library
from cloudvision.server.app import create_app
from cloudvision.store import read_json, write_json

from .test_lineups import settings  # noqa: F401  two made-up matches of the same teams
from .test_plans import ALL_A, ASCENT, TWO_THREE
from .test_plans import match as rounds_of

ALL_B, MIXED = (15, 15, 15, 15, 15), (5, 5, 5, 15, 15)
PLANT = {"A": [500.0, 0.0], "B": [1500.0, 0.0]}


def place(x, y):
    return "Left" if x < 1000 else "Right"


def one(attack=ALL_A, defense=TWO_THREE, plant=None, t=30.0, **more):
    """One round of red on attack."""
    spike = None if plant is None else {"t": t, "player": "r0", "pos": PLANT[plant]}
    return attack, defense, {"plant": spike, "decided": 90.0, "casts": [], "damage": [], "gear": {}, "endReason": "opponentEliminated"} | more


def game(n, *rounds, **names):
    """`names` are players with another name in this game."""
    made = rounds_of(*rounds) | {"id": f"g{n}-1", "date": f"2026-01-0{n}", "teams": [{"id": "red"}, {"id": "blue"}]}
    made["players"] = [p | {"name": names.get(p["id"], p["id"]), "agent": "viper"} for p in made["players"]]
    for r in made["rounds"]:
        for id_, t in r["teams"].items():
            t["loadout"] = r.get("worth", {}).get(id_, 20_000)
        r["id"] = f"g{n}-1:{r['n']}"
    return made


def report(*matches, team="red", plans=True, place=place):
    check = {"usePlans": plans, "areaRounds": 200, "areaHit": 0.5, "areaBase": 0.45}
    game_map = SimpleNamespace(areas=ASCENT, check=check, place=place) if place else None
    return playbook.of_team(list(matches), team, "ascent", game_map)


def plan_of(found, name, side="attack"):
    group = next(g for g in found["plans"]["groups"] if g["side"] == side)
    return group, next(p for p in group["plans"] if p["name"] == name)


def test_what_followed_a_plan():
    found = report(
        game(1, one(plant="A", t=20.0), one(plant="A", t=40.0), one(plant="B", t=60.0, winner="blue", endReason="bombDefused"), one(winner="blue"), one(ALL_B, plant="B")),
        game(2, one(winner="blue"), one(red="low", plant="A"), one(red="pistol", plant="A")),
    )
    group, plan = plan_of(found, "Group up toward A")
    assert group["rounds"] == 6, "only gun rounds"
    assert plan["rounds"] == ["g1-1:1", "g1-1:2", "g1-1:3", "g1-1:4", "g2-1:1"] and plan["won"] == ["g1-1:1", "g1-1:2"]
    assert plan["plants"] == [{"site": "A", "rounds": ["g1-1:1", "g1-1:2"], "t": 30.0}, {"site": "B", "rounds": ["g1-1:3"], "t": 60.0}]
    assert plan["noPlant"] == ["g1-1:4", "g2-1:1"] and plan["elsewhere"] == ["g1-1:3"]
    assert plan["lost"] == [{"reason": "opponentEliminated", "rounds": ["g1-1:4", "g2-1:1"]}, {"reason": "bombDefused", "rounds": ["g1-1:3"]}]
    assert plan_of(found, "Group up toward B")[1]["elsewhere"] == []


def test_a_plant_without_a_position_is_still_a_plant():
    nowhere = one()
    nowhere[2]["plant"] = {"t": 30.0, "player": None, "pos": None}
    plan = plan_of(report(game(1, nowhere, one(plant="B")), game(2, one())), "Group up toward A")[1]
    assert (plan["siteUnknown"], plan["noPlant"], plan["elsewhere"]) == (["g1-1:1"], ["g2-1:1"], ["g1-1:2"])
    assert [p["rounds"] for p in plan["plants"]] == [["g1-1:2"]]


def test_only_grouping_up_names_a_site_that_clearly():
    assert plan_of(report(game(1, one(MIXED, plant="B")), game(2, one(MIXED))), "Lean A")[1]["elsewhere"] is None
    assert plan_of(report(game(1, one()), game(2, one()), team="blue"), "2-3", "defense")[1]["elsewhere"] is None


def swapped(attack, defense, more):
    """Blue attacks in this round."""
    return defense, attack, more | {"teams": {"blue": {"side": "attack", "buy": "gun"}, "red": {"side": "defense", "buy": "gun"}}}


def test_the_same_plan_of_the_teams_they_faced():
    found = report(game(1, one(plant="A"), swapped(*one(ALL_A, plant="B", winner="blue"))), game(2, swapped(*one(ALL_A)), swapped(*one(ALL_B))))
    group, plan = plan_of(found, "Group up toward A")
    assert (group["rounds"], group["facedRounds"]) == (1, 3)
    assert plan["rounds"] == ["g1-1:1"]
    assert plan["faced"] == {"rounds": ["g1-1:2", "g2-1:1"], "won": ["g1-1:2"], "plants": [{"site": "B", "rounds": ["g1-1:2"], "t": 30.0}], "noPlant": ["g2-1:1"], "siteUnknown": [], "elsewhere": ["g1-1:2"]}
    assert [p["name"] for p in group["plans"]] == ["Group up toward A"], "plans that only the others used are not theirs"


def test_positions_within_4_meters_share_a_mark():
    # r0 stands at 1, 5, 6 and 9.5 m. Each is close to the next one, but not to all others.
    found = report(game(1, one((1, 5, 5, 5, 5)), one((5, 5, 5, 5, 5))), game(2, one((6, 5, 5, 5, 5)), one((9.5, 5, 5, 5, 5))))
    spots = plan_of(found, "Group up toward A")[1]["spots"]
    mine = {tuple(s["rounds"]): s["pos"] for s in spots if s["player"] == "r0"}
    assert sorted(r for ids in mine for r in ids) == ["g1-1:1", "g1-1:2", "g2-1:1", "g2-1:2"]
    assert mine[("g1-1:2", "g2-1:1")] == [550, 0] and len(mine) == 3
    assert spots[0]["rounds"] == ["g1-1:1", "g1-1:2", "g2-1:1", "g2-1:2"] and spots[0]["pos"] == [500, 0], "the most rounds first"
    assert {s["player"] for s in spots} == {f"r{i}" for i in range(5)}, "only their own players"


def test_lost_rounds_by_plant_site():
    nowhere = one(winner="blue")
    nowhere[2]["plant"] = {"t": 30.0, "player": None, "pos": None}
    poor, rich = {"red": 19_999, "blue": 25_000}, {"red": 20_000, "blue": 20_000}
    found = report(
        game(1, one(plant="A"), one(plant="A", winner="blue", worth=poor), one(plant="A", winner="blue", worth=rich), one(winner="blue"), one()),
        game(2, one(plant="B"), nowhere, swapped(*one(plant="B", winner="blue"))),
    )
    assert found["sides"]["attack"]["lost"] == [
        {"plant": "A", "rounds": ["g1-1:2", "g1-1:3"], "bothFull": ["g1-1:3"], "all": ["g1-1:1", "g1-1:2", "g1-1:3"]},
        {"plant": "B", "rounds": [], "bothFull": [], "all": ["g2-1:1"]},
        {"plant": "none", "rounds": ["g1-1:4"], "bothFull": ["g1-1:4"], "all": ["g1-1:4", "g1-1:5"]},
        {"plant": "unknown", "rounds": ["g2-1:2"], "bothFull": ["g2-1:2"], "all": ["g2-1:2"]},
    ]
    assert [(row["plant"], len(row["rounds"])) for row in found["sides"]["defense"]["lost"]] == [("A", 0), ("B", 1), ("none", 0)]


def test_without_a_map_no_site_is_named():
    lost = report(game(1, one(plant="A", winner="blue")), game(2, one(winner="blue")), place=None)["sides"]["attack"]["lost"]
    assert [(row["plant"], row["rounds"]) for row in lost] == [("none", ["g2-1:1"]), ("unknown", ["g1-1:1"])]


def test_rounds_by_side_and_type():
    found = report(game(1, one(red="pistol"), one(red="low", winner="blue")), game(2, one(), swapped(*one())))
    attack = found["sides"]["attack"]
    assert attack["rounds"] == ["g1-1:1", "g1-1:2", "g2-1:1"] and attack["won"] == ["g1-1:1", "g2-1:1"]
    assert attack["buys"] == {"gun": {"rounds": ["g2-1:1"], "won": ["g2-1:1"]}, "low": {"rounds": ["g1-1:2"], "won": []}, "pistol": {"rounds": ["g1-1:1"], "won": ["g1-1:1"]}}
    assert found["sides"]["defense"]["rounds"] == ["g2-1:2"]


def test_games_are_in_order_with_their_own_players():
    first, second = game(1, one(), r0="old"), game(2, one(), r0="new")
    found = report(second, first)
    assert [(g["id"], g["players"][0]["name"], len(g["players"])) for g in found["games"]] == [("g1-1", "old", 5), ("g2-1", "new", 5)]
    assert found == report(first, second)


def cast(t, player="r0", x=500.0, ability="poison-cloud"):
    return {"t": t, "player": player, "ability": ability, "pos": [x, 0.0, 0.0]}


def test_utility_over_all_games():
    found = report(game(1, one(casts=[cast(-5.0), cast(-1.0), cast(5.0), cast(1.0, "b0")]), one(casts=[cast(-3.0)])), game(2, one(casts=[cast(-4.0), cast(-4.0, x=1500.0), cast(95.0)])))
    rows = found["sides"]["attack"]["utility"]
    assert rows[0] == {"player": "r0", "ability": "poison-cloud", "place": "Left", "part": "before", "of": 3, "rounds": ["g1-1:1", "g1-1:2", "g2-1:1"], "t": -3.5}
    assert [(r["place"], r["part"], r["rounds"]) for r in rows[1:]] == [("Left", "early", ["g1-1:1"]), ("Right", "before", ["g2-1:1"])], "not after the round was decided, and not the enemy"


def test_the_ten_most_used_rows():
    many = game(1, one(casts=[cast(5.0, ability=f"a{i}") for i in range(12)]))
    assert len(report(many, game(2, one()))["sides"]["attack"]["utility"]) == 10


def with_operator(*players, **more):
    return one(gear={p: {"items": ["operator"]} for p in players}, **more)


def test_the_operator_over_all_games():
    def kill(a, b):
        return [{"t": 12.0, "killer": a, "victim": b, "with": "operator", "kind": "enemy", "killerPos": [500.0, 0.0]}]

    found = report(game(1, with_operator("r0", kills=kill("r0", "b0")), with_operator("r1", winner="blue")), game(2, with_operator("r0", kills=kill("b0", "r0"), winner="blue"), one()))
    got = found["sides"]["attack"]["operator"]
    assert got["holders"] == [{"player": "r0", "rounds": ["g1-1:1", "g2-1:1"], "won": ["g1-1:1"]}, {"player": "r1", "rounds": ["g1-1:2"], "won": []}]
    assert got["spots"] == [{"player": "r0", "place": "Left", "rounds": ["g1-1:1", "g2-1:1"]}, {"player": "r1", "place": "Left", "rounds": ["g1-1:2"]}]
    assert got["won"] == [{"round": "g1-1:1", "t": 12.0, "player": "r0"}] and got["lost"] == [{"round": "g2-1:1", "t": 12.0, "player": "r0"}]


@pytest.mark.parametrize("without", [{"plans": False}, {"place": None}])
def test_without_plans_everything_else_stays(without):
    found = report(game(1, with_operator("r0", casts=[cast(5.0)])), game(2, one()), **without)
    assert found["plans"]["groups"] == [] and "Ascent" in found["plans"]["why"]
    attack = found["sides"]["attack"]
    assert len(attack["rounds"]) == 2 and attack["utility"] and attack["operator"]["holders"]


def test_the_server_and_the_demo_say_the_same(settings):  # noqa: F811
    demo.save(settings)
    site = demo.folder_of(settings)
    folder = site / "data" / "playbooks"
    assert sorted(f.name for f in folder.iterdir()) == ["demo-t1_demo-1-1_demo-2-1.json", "demo-t2_demo-1-1_demo-2-1.json"]
    with TestClient(create_app(settings), base_url="http://127.0.0.1:8710") as server:
        for file in folder.iterdir():
            assert server.get(f"/data/playbooks/{file.name}").json() == read_json(file)
        for name in ("demo-t1", "demo-t1_demo-1-1", "demo-t9_demo-1-1_demo-2-1", "demo-t1_demo-1-1_demo-9-1", "demo-t1_..%2F_demo-1-1"):
            assert server.get(f"/data/playbooks/{name}.json").status_code == 404, name
    assert site_files.check(site) == []

    real = {"team": "52324", "games": [{"id": "demo-1-1"}, {"id": "demo-2-1"}]}
    write_json(folder / "52324_demo-1-1_demo-2-1.json", real)
    write_json(folder / "demo-t1_2912345-1_demo-1-1.json", {"team": "demo-t1", "games": [{"id": "2912345-1"}, {"id": "demo-1-1"}]})
    write_json(folder / "demo-t2_demo-1-1_demo-2-1.json", read_json(folder / "demo-t2_demo-1-1_demo-2-1.json") | {"games": [{"id": "2912345-1"}]})
    assert sorted(p.path.rsplit("/", 1)[1] for p in site_files.check(site)) == ["52324_demo-1-1_demo-2-1.json", "demo-t1_2912345-1_demo-1-1.json", "demo-t2_demo-1-1_demo-2-1.json"]


def test_games_on_another_version_of_the_map_are_never_mixed(settings):  # noqa: F811
    library = Library(settings)
    assert library.playbook("demo-t1", ["demo-1-1", "demo-2-1"])
    games = library._catalog.games
    games["demo-2-1"] = replace(games["demo-2-1"], map="abyss")
    assert library.playbook("demo-t1", ["demo-1-1", "demo-2-1"]) is None
