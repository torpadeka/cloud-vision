from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from cloudvision import catalog, demo, site_files
from cloudvision.analysis import similar
from cloudvision.library import Library
from cloudvision.maps import file as map_file
from cloudvision.maps.areas import Ground, Site, learn
from cloudvision.server.app import create_app
from cloudvision.store import Store, read_json, write_json

from .test_lineups import settings  # noqa: F401  two made-up matches of the same teams
from .test_maps import shape_of, stand
from .test_plans import ASCENT
from .test_site_files import shape

ON = {"rounds": 100, "agree": 60, "site": "A", "base": 40}
LINE = ((0, 0), (10, 0), (20, 0), (30, 0), (40, 0))
"""Where five players stand, in meters."""
SITES = [Site("A", (0.0, 0.0)), Site("C", (10_000.0, 0.0))]


def moved(spots, x=0.0, y=0.0):
    return [(a + x, b + y) for a, b in spots]


def stood(team, side="attack", spots=LINE, buy="gun"):
    return team, side, list(spots), buy


def game(n, *rounds, teams=("red", "blue")):
    """Each round is (the two teams as from `stood`, whether the first one won, more of the round)."""
    players = [{"id": f"{team}{i}", "team": team, "agent": "viper", "name": f"{team}{i}"} for team in teams for i in range(5)]
    made = []
    for number, (one, two, won, more) in enumerate(rounds, 1):
        made.append({
            "id": f"g{n}-1:{number}", "n": number, "winner": one[0] if won else two[0], "kills": [], "revives": [], "plant": None,
            "teams": {team: {"side": side, "buy": buy} for team, side, _, buy in (one, two)},
            "positions": {f"{team}{i}": [[5.0, x * 100, y * 100]] for team, _, spots, _ in (one, two) for i, (x, y) in enumerate(spots)},
        } | more)
    return {
        "id": f"g{n}-1", "date": f"2026-01-{n:02}", "map": "ascent",
        "teams": [{"id": t, "name": t.title()} for t in teams], "players": players, "rounds": made,
    }


def attacked(spots=LINE, won=False, team="green", other="gold", defense_buy="low", **more):
    """Unless `defense_buy` says otherwise, only the attacking team has a gun round."""
    return stood(team, spots=spots), stood(other, "defense", buy=defense_buy), won, more


def theirs(n, *spots_or_rounds, won=False, teams=("green", "gold")):
    rounds = [r if isinstance(r, tuple) and len(r) == 4 else attacked(r, won, *teams) for r in spots_or_rounds]
    return game(n, *rounds, teams=teams)


def index(*matches, test=ON):
    return similar.Index.of(similar.build("ascent", [similar.read_match(m) for m in matches], test))


def search(pool, spots=LINE, side="attack"):
    """The result for red's setup in a game of its own."""
    one, two = stood("red", side, spots), stood("blue", "defense" if side == "attack" else "attack", buy="low")
    found = similar.of_match(game(99, (one, two, True, {})), "ascent", pool)
    [row] = found["rounds"]
    return row


def apart(row, kind="lost"):
    return [(r["round"], r["apart"]) for r in row[kind]]


def test_what_a_result_says():
    row = search(index(theirs(2, moved(LINE, y=3))))
    assert row == {
        "from": "g99-1:1", "team": "red", "side": "attack", "closest": 1, "closestLost": 1, "teams": 1, "usual": {"rounds": 1, "lost": 1},
        "lost": [{"round": "g2-1:1", "apart": 3.0, "date": "2026-01-02", "teams": [
            {"id": "green", "name": "Green", "agents": ["viper"] * 5}, {"id": "gold", "name": "Gold", "agents": ["viper"] * 5},
        ]}], "won": [],
    }


def test_the_similar_team_comes_first():
    [near] = search(index(theirs(2, (stood("green", spots=moved(LINE, y=90)), stood("gold", "defense"), True, {}))), side="defense")["won"] or [None]
    assert near is None
    reversed_teams = game(3, (stood("gold", spots=LINE), stood("green", "defense", buy="low"), False, {}), teams=("green", "gold"))
    assert [t["id"] for t in search(index(reversed_teams))["lost"][0]["teams"]] == ["gold", "green"]


def test_pairing_does_not_depend_on_the_order_of_the_players():
    assert apart(search(index(theirs(2, LINE[::-1])))) == [("g2-1:1", 0.0)]


def test_one_player_who_is_far_off_counts_40_meters():
    one_far = [*LINE[:4], (40, 200)]
    all_near = moved(LINE, y=9)
    assert apart(search(index(theirs(2, one_far, all_near)))) == [("g2-1:1", 8.0), ("g2-1:2", 9.0)]


def test_only_the_same_side():
    pool = index(theirs(2, (stood("green", "defense"), stood("gold", spots=moved(LINE, y=7)), False, {})))
    assert apart(search(pool, side="attack"), "won") == [("g2-1:1", 7.0)], "gold attacked there, green only defended"
    assert apart(search(pool, side="defense")) == [("g2-1:1", 0.0)]


def test_every_game_of_the_scouted_team_is_left_out():
    against_them = theirs(2, LINE, teams=("green", "red"))
    as_them = theirs(3, LINE, teams=("red", "gold"))
    row = search(index(against_them, as_them, theirs(4, moved(LINE, y=20))))
    assert apart(row) == [("g4-1:1", 20.0)] and row["usual"] == {"rounds": 1, "lost": 1} and row["closest"] == 1


def test_only_gun_rounds_where_all_five_were_seen():
    unseen = {f"green{i}": [[5.0, x * 100, y * 100]] for i, (x, y) in enumerate(LINE)}
    unseen |= {f"gold{i}": [[5.0, 0.0, 0.0]] for i in range(5)}
    low = (stood("green", buy="low"), stood("gold", "defense", buy="low"), False, {})
    rounds = [
        low,
        attacked(positions=unseen | {"green0": []}),
        attacked(positions=unseen | {"green0": [[10.5, 0.0, 0.0]]}),
        attacked(moved(LINE, y=1), positions=unseen | {"green0": [[10.0, 0.0, 100.0]]} | {f"green{i}": [[5.0, x * 100, 100.0]] for i, (x, _) in enumerate(LINE[1:], 1)}),
    ]
    row = search(index(theirs(2, *rounds)))
    assert apart(row) == [("g2-1:4", 1.0)] and row["usual"]["rounds"] == 1


def test_the_query_itself_needs_a_gun_round():
    assert similar.of_match(game(9, (stood("red", buy="low"), stood("blue", "defense", buy="pistol"), True, {})), "ascent", index())["rounds"] == []


def test_a_player_who_died_early_counts_where_they_died():
    positions = {f"green{i}": [[5.0, x * 100, y * 100]] for i, (x, y) in enumerate(LINE)} | {f"gold{i}": [[5.0, 0.0, 0.0]] for i in range(5)}
    positions["green0"] = [[2.0, 0.0, 0.0], [4.0, 0.0, 500.0], [8.0, 0.0, 30_00.0]]
    died = attacked(positions=positions, kills=[{"t": 4.0, "victim": "green0"}])
    assert apart(search(index(theirs(2, died)))) == [("g2-1:1", 1.0)], "5 m for one player of five"


def test_the_last_recorded_position_counts_not_the_way_to_the_next():
    positions = {f"green{i}": [[5.0, x * 100, y * 100]] for i, (x, y) in enumerate(LINE)} | {f"gold{i}": [[5.0, 0.0, 0.0]] for i in range(5)}
    positions["green0"] = [[9.0, 0.0, 0.0], [11.0, 0.0, 20_00.0]]
    assert apart(search(index(theirs(2, attacked(positions=positions))))) == [("g2-1:1", 0.0)]


def far_rounds(lost):
    """60 rounds of one team, each 0.5 m further away than the one before."""
    return theirs(2, *(attacked(moved(LINE, y=i / 2), won=not lost(i)) for i in range(60)))


def test_the_totals_are_of_the_50_closest():
    row = search(index(far_rounds(lambda i: i % 5 == 0)))
    assert (row["closest"], row["closestLost"], row["teams"], row["usual"]) == (50, 10, 1, {"rounds": 60, "lost": 12})
    assert apart(row) == [("g2-1:1", 0.0), ("g2-1:6", 2.5), ("g2-1:11", 5.0), ("g2-1:16", 7.5)]
    assert apart(row, "won") == [("g2-1:2", 0.5), ("g2-1:3", 1.0)]


def test_lost_rounds_are_found_beyond_the_50():
    row = search(index(far_rounds(lambda i: i >= 52)))
    assert row["closestLost"] == 0 and [r["round"] for r in row["lost"]] == [f"g2-1:{i}" for i in range(53, 57)]


def test_teams_are_counted_among_the_closest():
    row = search(index(theirs(2, LINE), theirs(3, LINE), theirs(4, LINE, teams=("teal", "gold"))))
    assert row["teams"] == 2 and row["closest"] == 3
    assert [r["round"] for r in row["lost"]] == ["g2-1:1", "g3-1:1", "g4-1:1"], "a tie goes to the older game"


def test_only_the_1500_closest_team_centers_are_paired():
    stacked = [(0, 0)] * 5
    around = [(-20, 0), (20, 0), (0, -20), (0, 20), (0, 0)]
    pool = index(theirs(2, *[around] * similar.NEARBY, moved(stacked, x=1)))
    assert search(pool, stacked)["lost"][0]["apart"] == 16.0, "1 m apart, but its center is further away than 1,500 others"


@pytest.mark.parametrize(("test", "why"), [
    (None, "Similar rounds were not tested on Haven yet. Run: uv run cloudvision similar-rounds haven"),
    ({"rounds": 29, "agree": 29, "site": "A", "base": 10}, "Similar rounds are off on Haven. Too few rounds could test whether they end on the same plant site."),
    (
        {"rounds": 100, "agree": 52, "site": "C", "base": 43},
        ("Similar rounds are off on Haven. The 15 closest attack rounds agreed on the planted site in 52.0% of 100 rounds. "
         "Always guessing C would be right in 43.0%, and similar rounds need to beat that by 10 points."),
    ),
])
def test_why_it_is_off(test, why):
    pool = None if test is None else index(test=test)
    found = similar.of_match(game(9, (stood("red"), stood("blue", "defense"), True, {})), "haven", pool)
    assert found == {"format": 1, "id": "g9-1", "why": why, "test": test, "rounds": []}


@pytest.mark.parametrize(("rounds", "agree", "base", "on"), [
    (100, 53, 43, True), (100, 52, 43, False), (100, 54, 43, True),
    (30, 16, 13, True), (30, 15, 13, False), (29, 29, 0, False),
    # 0.7 - 0.6 is less than 0.1 in floating point.
    (10_000, 7000, 6000, True),
])
def test_it_is_on_from_10_points(rounds, agree, base, on):
    assert similar.passes({"rounds": rounds, "agree": agree, "site": "A", "base": base}) is on


def one_site_per_place(games):
    """Every game has its own two teams. The attackers of half of them stand on the left and plant on A, the others on the right and plant on C."""
    found = []
    for n in range(games):
        x = (0, 100)[n % 2]
        planted = {"plant": {"pos": [x * 100.0, 0.0, 0.0]}}
        rounds = [attacked(moved(LINE, x=x), team=f"a{n}", other=f"d{n}", defense_buy="gun", **planted), attacked(team=f"a{n}", other=f"d{n}")]
        found.append(similar.read_match(game(n + 1, *rounds, teams=(f"a{n}", f"d{n}")), SITES))
    return found


@pytest.mark.parametrize(("games", "test"), [
    (32, {"rounds": 32, "agree": 32, "site": "A", "base": 16}),
    # 16 games leave exactly 15 others: 7 on the same site and 8 on the other one, so every guess is wrong.
    (16, {"rounds": 16, "agree": 0, "site": "A", "base": 8}),
    (15, {"rounds": 0, "agree": 0, "site": None, "base": 0}),
])
def test_the_test_over_attack_rounds_with_a_plant(games, test):
    with ThreadPoolExecutor(3) as pool:
        assert similar.tested(one_site_per_place(games), pool, 3) == test


def plan_rounds(*xs, side="attack"):
    """Red's five stand at the same x in each round, and blue has no gun round."""
    other = "defense" if side == "attack" else "attack"
    return [(stood("red", side, [(x, 0)] * 5), stood("blue", other, [(15, 0)] * 5, buy="low"), True, {}) for x in xs]


def of_plans(*matches, plans=True, pool=None):
    game_map = SimpleNamespace(areas=ASCENT, check={"usePlans": plans, "areaRounds": 200, "areaHit": 0.5, "areaBase": 0.45})
    return similar.of_plans(list(matches), "red", "ascent", game_map, pool or index(theirs(30, LINE)))


def test_a_plan_starts_from_its_most_typical_round():
    # Distances to the others: 1 m has 2 + 3, 3 m has 2 + 1, 4 m has 3 + 1.
    found = of_plans(game(2, *plan_rounds(3, 4)), game(1, *plan_rounds(1), *plan_rounds(15, 15, side="defense")))
    assert found["games"] == ["g1-1", "g2-1"] and found["why"] is None and found["test"] == ON and found["team"] == "red"
    assert [(p["side"], p["plan"], p["from"]) for p in found["plans"]] == [("attack", "Group up toward A", "g2-1:1"), ("defense", "0-5", "g1-1:2")]


def test_the_earliest_of_equally_typical_rounds():
    found = of_plans(game(2, *plan_rounds(3)), game(1, *plan_rounds(1)))
    assert [p["from"] for p in found["plans"]] == ["g1-1:1"]


def test_plans_leave_out_the_scouted_team():
    found = of_plans(game(1, *plan_rounds(1)), game(2, *plan_rounds(1)), pool=index(theirs(30, LINE), theirs(31, LINE, teams=("red", "gold"))))
    assert [p["usual"]["rounds"] for p in found["plans"]] == [1]


def test_without_plans_there_are_no_similar_plans():
    found = of_plans(game(1, *plan_rounds(1)), game(2, *plan_rounds(1)), plans=False)
    assert found["plans"] == [] and found["why"].startswith("Plans are off on Ascent.") and found["test"] == ON


def gun_rounds(store, map_id):
    """The test feed has only a pistol round and few positions."""
    match = read_json(store.game(map_id))
    for rnd in match["rounds"]:
        rnd["teams"] = {team: info | {"buy": "gun"} for team, info in rnd["teams"].items()}
        rnd["positions"] = {p["id"]: [[0.0, 100.0 * i, 0.0]] for i, p in enumerate(match["players"])}
    write_json(store.game(map_id), match)


def foundry_map(store):
    ground = Ground(shape_of(stand(-1000, -1000, 2000, 1000)))
    areas = learn("foundry", [], [Site("A", (-500.0, 0.0)), Site("B", (1500.0, 0.0))], ground)
    write_json(store.map("foundry"), map_file.pack("foundry", True, 1, ground.shape, areas, shape("foundry")["check"]))


def saved_index(store):
    write_json(store.similar_index("foundry"), similar.build("foundry", [similar.read_match(theirs(9, LINE))], ON))


def test_the_server_and_the_demo_say_the_same(settings):  # noqa: F811
    store = Store(settings.data)
    for map_id in ("demo-1-1", "demo-2-1"):
        gun_rounds(store, map_id)
    foundry_map(store)
    saved_index(store)
    demo.save(settings)
    site = demo.folder_of(settings)
    data = site / "data"
    assert not (data / "similar-index").exists()
    assert len(read_json(data / "similar" / "demo-1-1.json")["rounds"]) == 2
    files = [*sorted((data / "similar").iterdir()), *sorted((data / "similar-plans").iterdir())]
    assert [f.name for f in files] == ["demo-1-1.json", "demo-2-1.json", "demo-t1_demo-1-1_demo-2-1.json", "demo-t2_demo-1-1_demo-2-1.json"]
    assert read_json(files[2])["plans"]
    with TestClient(create_app(settings), base_url="http://127.0.0.1:8710") as server:
        for file in files:
            assert server.get(f"/data/{file.parent.name}/{file.name}").json() == read_json(file)
        for path in (
            "similar/demo-9-1", "similar/..%2Fdemo-1-1", "similar-index/foundry", "similar-plans/demo-t1", "similar-plans/demo-t1_demo-1-1",
            "similar-plans/demo-t9_demo-1-1_demo-2-1", "similar-plans/demo-t1_demo-1-1_demo-9-1",
        ):
            assert server.get(f"/data/{path}.json").status_code == 404, path
    assert site_files.check(site) == []

    real = data / "similar-plans" / "52324_demo-1-1_demo-2-1.json"
    write_json(real, {"team": "52324", "games": ["demo-1-1", "demo-2-1"]})
    index_file = data / "similar-index" / "foundry.json"
    write_json(index_file, read_json(store.similar_index("foundry")))
    assert sorted(p.path for p in site_files.check(site)) == ["data/similar-index/foundry.json", "data/similar-plans/52324_demo-1-1_demo-2-1.json"]


def test_the_library_sees_a_new_index(settings):  # noqa: F811
    library, store = Library(settings), Store(settings.data)
    assert "similar-rounds foundry" in library.similar("demo-1-1")["why"]
    saved_index(store)
    assert library.similar("demo-1-1")["why"] is None


def test_running_saves_the_setups_and_their_test(settings):  # noqa: F811
    store = Store(settings.data)
    foundry_map(store)
    games = catalog.read((settings.samples, True)).usable(made_up=True)
    for g in games:
        gun_rounds(store, g.id)
    assert not similar.is_done(games, store)
    with ThreadPoolExecutor(2) as pool:
        test = similar.run(games, store, pool, 2, (store, games[:1]))
    assert similar.is_done(games, store) and not similar.passes(test)
    saved = read_json(store.similar_index("foundry"))
    assert list(saved) == ["format", "map", "test", "games", "rounds"] and saved["test"] == test
    assert list(saved["games"]) == ["demo-1-1", "demo-2-1"] and len(saved["rounds"]) == 4, "all games, also when only one is tested on"
    assert list(saved["rounds"][0]) == ["id", "team", "side", "won", "spots"]
