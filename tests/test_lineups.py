import math
from dataclasses import replace

import pytest
from fastapi.testclient import TestClient

from cloudvision import catalog, demo, site_files
from cloudvision.analysis import lineups
from cloudvision.importer.build import import_map
from cloudvision.library import Library
from cloudvision.server.app import create_app
from cloudvision.settings import Settings
from cloudvision.store import Store, read_json, write_json

from .feed import Feed, save, table


def aim(degrees):
    return [math.cos(math.radians(degrees)), math.sin(math.radians(degrees)), 0.0]


def throw(x=0.0, turn=0.0, t=-5.0, player="r1", ability="snake-bite", z=0.0, slot="GRENADE", precision="good", pos=True, cast="c1"):
    return {"id": cast, "t": t, "player": player, "ability": ability, "slot": slot, "pos": [x, 0.0, z] if pos else None, "view": aim(turn) if pos else None, "precision": precision}


def match(n, *rounds, red="defense", agent="viper"):
    """Each round is a list of throws."""
    players = [{"id": "r1", "name": f"Red{n}", "team": "red", "agent": agent}, {"id": "b1", "name": "Blue", "team": "blue", "agent": "sova"}]
    other = "attack" if red == "defense" else "defense"
    return {
        "id": f"g{n}-1", "date": f"2026-01-{n:02}", "players": players,
        "rounds": [{"id": f"g{n}-1:{i}", "decided": 90.0, "teams": {"red": {"side": red}, "blue": {"side": other}}, "casts": casts} for i, casts in enumerate(rounds, 1)],
    }


def spots(*matches, team="red"):
    """Ability, rounds and games of each lineup."""
    return [(a["ability"], s["rounds"], s["games"]) for a in lineups.find(list(matches), team, None)["abilities"] for s in a["spots"]]


def test_needs_three_rounds_and_two_games():
    assert spots(match(1, [throw()], [throw()]), match(2, [throw()])) == [("snake-bite", 3, 2)]
    assert spots(match(1, [throw()], [throw()], [throw()]), match(2, [])) == [], "one game"
    assert spots(match(1, [throw()]), match(2, [throw()])) == [], "two rounds"
    assert spots(match(1, [throw(), throw(t=3)]), match(2, [throw()])) == [], "twice in one round is one round"


@pytest.mark.parametrize(("ability", "change", "same"), [
    ("snake-bite", {"x": 100.0}, True), ("snake-bite", {"x": 101.0}, False), ("snake-bite", {"z": 101.0}, False),
    ("snake-bite", {"turn": 3.9}, True), ("snake-bite", {"turn": 4.1}, False),
    ("paranoia", {"x": 150.0}, True), ("paranoia", {"x": 151.0}, False), ("paranoia", {"turn": 7.9}, True), ("paranoia", {"turn": 8.1}, False),
])
def test_how_close_two_throws_must_be(ability, change, same):
    found = spots(match(1, [throw(ability=ability)], [throw(ability=ability)]), match(2, [throw(ability=ability, **change)]))
    assert bool(found) is same


def test_never_mixes_sides_players_agents_or_abilities():
    first = match(1, [throw()], [throw()])
    assert spots(first, match(2, [throw()], red="attack")) == []
    assert spots(first, match(2, [throw(player="b1")])) == []
    assert spots(first, match(2, [throw()], agent="brimstone")) == []
    assert spots(first, match(2, [throw(ability="toxic-screen")])) == []
    assert spots(first, match(2, [throw()]), team="blue") == []


@pytest.mark.parametrize("left_out", [{"slot": "ULTIMATE"}, {"t": 90.001}, {"ability": None}, {"pos": False}])
def test_leaves_out_ultimates_and_what_says_nothing(left_out):
    assert spots(match(1, [throw()], [throw()]), match(2, [throw(**left_out)])) == []


def test_the_throw_that_covers_the_most_rounds_comes_first_and_keeps_its_group():
    # 0 and 160 are too far apart. 80 is close to both, so it takes them all.
    chain = [throw(0), throw(80), throw(160)]
    assert spots(match(1, *[[t] for t in chain]), match(2, *[[t] for t in chain])) == [("snake-bite", 6, 2)]
    # 0 to 300 in steps of 100: in the tie of 100 and 200, the earlier throw wins and 300 is left over.
    line = [[throw(x)] for x in (0, 100, 200, 300)]
    found = lineups.find([match(1, *line), match(2, *line)], "red", None)["abilities"][0]
    assert [s["rounds"] for s in found["spots"]] == [6]
    assert {t["round"] for t in found["spots"][0]["throws"]} == {f"g{g}-1:{r}" for g in (1, 2) for r in (1, 2, 3)}
    assert (len(found["repeated"]), len(found["used"])) == (6, 8)


def test_same_answer_in_any_order_of_the_games():
    games = [match(n, *[[throw(20 * n * i, t=i)] for i in range(6)]) for n in (3, 1, 2)]
    assert lineups.find(games, "red", None) == lineups.find(games[::-1], "red", None)
    assert lineups.find(games, "red", None)["games"] == ["g1-1", "g2-1", "g3-1"]
    assert lineups.find(games, "red", None)["players"] == {"r1": "Red3"}, "the newest name"


def test_what_a_spot_shows():
    found = lineups.find([match(1, [throw(0, t=-20.0, cast="c4")], [throw(10, t=-10.0)], []), match(2, [throw(90, t=4.0, cast="c7")])], "red", lambda x, y: f"at {x:.0f}")
    [ability] = found["abilities"]
    [spot] = ability["spots"]
    assert found["rounds"] == {"attack": [], "defense": ["g1-1:1", "g1-1:2", "g1-1:3", "g2-1:1"]}
    assert (spot["pos"], spot["place"], spot["t"]) == ([10, 0.0, 0.0], "at 10", -10.0), "a throw that happened, and the middle time"
    assert spot["throws"] == [{"round": "g1-1:1", "t": -20.0, "cast": "c4"}, {"round": "g1-1:2", "t": -10.0, "cast": "c1"}, {"round": "g2-1:1", "t": 4.0, "cast": "c7"}]


def test_rough_only_if_every_throw_is():
    def rough(*precisions):
        one, two, three = [[throw(precision=p)] for p in precisions]
        return lineups.find([match(1, one, two), match(2, three)], "red", None)["abilities"][0]["spots"][0]["rough"]

    assert rough("rough", "rough", "rough") is True
    assert rough("rough", "good", "rough") is False


@pytest.mark.parametrize(("repeated", "used", "count", "label"), [
    (13, 20, 4, "prepare"), (13, 20, 5, "know"), (12, 20, 1, "know"), (7, 20, 1, "know"), (6, 20, 1, "mixed"), (0, 15, 0, "mixed"), (14, 14, 1, None),
])
def test_labels(repeated, used, count, label):
    assert lineups.label(repeated, used, count) == label


@pytest.fixture
def settings(tmp_path):
    """Two made-up matches between the same teams, imported, and a built page."""
    found = Settings(project=tmp_path / "project", grid=tmp_path / "grid", data=tmp_path / "data")
    rows, index = [], []
    for n in (1, 2):
        feed = Feed(series=f"demo-{n}", game_id=f"game-{n}")
        feed.round(0, 1)
        feed.finish(80)
        [game] = save(found.samples, feed)
        rows.append({
            "title": "val", "series_id": f"demo-{n}", "game_id": game.game_id, "game_number": 1, "map": "foundry", "started_at": f"2026-01-0{n}T12:00:00Z",
            "finished": "True", "team1_id": "demo-t1", "team1_name": "Foxes", "team1_score": 1, "team2_id": "demo-t2", "team2_name": "Anvil", "team2_score": 0,
            "session": "1", "session_valid": "True",
        })
        index.append({"series_id": f"demo-{n}", "event": "Cup", "stage": "", "scheduled_start": "2026-01-02", "teams": "Foxes vs Anvil"})
    table(found.samples / "meta" / "games.csv", rows)
    table(found.samples / "val" / "series.csv", index)
    store = Store(found.data)
    for game in catalog.read((found.samples, True)).usable(made_up=True):
        import_map(game, found.samples, store, lambda part: None)
        # The test feed has its own team IDs.
        own = read_json(store.game(game.id))
        text = store.game(game.id).read_text(encoding="utf-8")
        for old, new in zip([t["id"] for t in own["teams"]], ("demo-t1", "demo-t2"), strict=True):
            text = text.replace(f'"{old}"', f'"{new}"')
        store.game(game.id).write_text(text, encoding="utf-8")
    found.web.mkdir(parents=True)
    (found.web / "index.html").write_text("<title>CloudVision</title>")
    return found


def test_the_server_counts_only_what_belongs_together(settings):
    with TestClient(create_app(settings), base_url="http://127.0.0.1:8710") as server:
        assert server.get("/data/lineups/demo-t1_demo-1-1_demo-2-1.json").json()["games"] == ["demo-1-1", "demo-2-1"]
        for name in ("demo-t1", "demo-t1_demo-1-1", "demo-t1_demo-1-1_demo-1-1", "demo-t9_demo-1-1_demo-2-1", "demo-t1_demo-1-1_demo-9-1", "demo-t1_demo-1-1_", "_", "demo-t1_..%2F_demo-1-1"):
            assert server.get(f"/data/lineups/{name}.json").status_code == 404, name
    library = Library(settings)
    games = library._catalog.games
    games["demo-2-1"] = replace(games["demo-2-1"], map="abyss")
    assert library.lineups("demo-t1", ["demo-1-1", "demo-2-1"]) is None, "another map"


def test_the_demo_holds_every_choice_of_games(settings):
    demo.save(settings)
    folder = demo.folder_of(settings) / "data" / "lineups"
    assert sorted(f.name for f in folder.iterdir()) == ["demo-t1_demo-1-1_demo-2-1.json", "demo-t2_demo-1-1_demo-2-1.json"]
    with TestClient(create_app(settings), base_url="http://127.0.0.1:8710") as server:
        for file in folder.iterdir():
            assert server.get(f"/data/lineups/{file.name}").json() == read_json(file)
    assert site_files.check(demo.folder_of(settings)) == []

    site = demo.folder_of(settings)
    write_json(folder / "52324_demo-1-1_demo-2-1.json", {"team": "52324", "games": ["demo-1-1", "demo-2-1"]})
    write_json(folder / "demo-t1_2912345-1_demo-1-1.json", {"team": "demo-t1", "games": ["2912345-1", "demo-1-1"]})
    write_json(folder / "demo-t1_demo-1-1.json", {"team": "demo-t1", "games": ["2912345-1"]})
    assert [(p.path.split("/")[-1], p.reason) for p in site_files.check(site)] == [
        ("52324_demo-1-1_demo-2-1.json", "it is made from matches that are not all marked as made up"),
        ("demo-t1_2912345-1_demo-1-1.json", "it is made from matches that are not all marked as made up"),
        ("demo-t1_demo-1-1.json", "it doesn't say which matches it comes from"),
    ]


def test_every_choice_of_two_or_more():
    def game(n, teams, map_name="foundry"):
        return catalog.Game(f"g{n}-1", f"g{n}", "", 1, map_name, "2026-01-01", "", None, teams)

    found = list(demo.choices([game(1, ("a", "b")), game(2, ("a", "c")), game(3, ("a", "b")), game(4, ("a", "b"), "haven")]))
    assert sorted(found) == [("a", ("g1-1", "g2-1")), ("a", ("g1-1", "g2-1", "g3-1")), ("a", ("g1-1", "g3-1")), ("a", ("g2-1", "g3-1")), ("b", ("g1-1", "g3-1"))]
