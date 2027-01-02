import math

import pytest
from fastapi.testclient import TestClient

from cloudvision import catalog, demo, site_files
from cloudvision.analysis import landings, lineups
from cloudvision.confirmed import Saved
from cloudvision.importer.build import import_map
from cloudvision.repo_check import check_file
from cloudvision.server.app import create_app
from cloudvision.settings import Settings
from cloudvision.store import Store, read_json, write_json

from .feed import Feed, save, table

HERE = "http://127.0.0.1:8710"
GAMES = ("demo-1-1", "demo-2-1")
LINEUPS = "/data/lineups/demo-t1_demo-1-1_demo-2-1.json"


def a_round(feed, t, number, hurt=False):
    """a1 and b1 throw from the same spot with the same aim, and a2 from 10 m away."""
    feed.start(t, number)
    feed.drop(t + 20)
    feed.move(t + 30, a1=(0, 0), b1=(0, 0), a2=(1000, 0))
    for who, when in (("a1", 32), ("b1", 33), ("a2", 34)):
        feed.cast(t + when, who, "snake-bite")
    if hurt:
        feed.hurt(t + 35, "a1", "b3", "snake-bite", 30)
        feed.hurt(t + 35.5, "a1", "b2", "snake-bite", 20)
        feed.hurt(t + 36, "a1", "b3", "snake-bite", 15)
    feed.win(t + 50)
    feed.end(t + 57)


@pytest.fixture
def settings(tmp_path):
    """Two made-up matches between the same teams on the same map, imported, and a built page."""
    found = Settings(project=tmp_path / "project", grid=tmp_path / "grid", data=tmp_path / "data")
    rows, index = [], []
    for n in (1, 2):
        feed = Feed(series=f"demo-{n}", game_id=f"game-{n}")
        a_round(feed, 0, 1, hurt=n == 1)
        a_round(feed, 100, 2)
        feed.finish(180)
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


@pytest.fixture
def server(settings):
    """The app on this computer, asked by its own page."""
    with TestClient(create_app(settings), base_url=HERE, headers={"origin": HERE}) as found:
        yield found


def body(server, **change):
    """What the page sends from the lineup of the two matches."""
    [spot] = [s for a in server.get(LINEUPS).json()["abilities"] if a["player"] == "a1" for s in a["spots"]]
    return {"map": "foundry", "ability": "snake-bite", **spot["stance"], "at": [1200, 300], "note": "from the box", "date": "2027-01-02"} | change


def read_labels(server):
    """The label of each throw by match, round and player."""
    found = {}
    for game in GAMES:
        match = server.get(f"/data/games/{game}.json").json()
        known = server.get(f"/data/landings/{game}.json").json()["rounds"]
        for rnd in match["rounds"]:
            found |= {(game, rnd["n"], c["player"]): known[str(rnd["n"])][c["id"]] for c in rnd["casts"]}
    return found


def spot_of(server, player):
    return next(s for a in server.get(LINEUPS).json()["abilities"] if a["player"] == player for s in a["spots"])


def entries(settings):
    return read_json(Store(settings.data).confirmed_landings)["landings"]


def test_saved_changed_and_removed(settings, server):
    before = read_labels(server)
    assert {k["label"] for k in before.values()} == {"unknown", "estimated_area"}
    assert spot_of(server, "a1")["confirmed"] is None

    sent = body(server)
    saved = server.put("/api/confirmed-landings", json=sent)
    assert saved.status_code == 200
    key = saved.json()["id"]
    assert server.put("/api/confirmed-landings", json=sent).json() == {"id": key}
    assert len(entries(settings)) == 1

    shown = {"label": "confirmed", "id": key, "at": [1200.0, 300.0], "note": "from the box", "date": "2027-01-02"}
    after = read_labels(server)
    for (game, n, player), known in after.items():
        # Another player and team throws from the same stance, and a2 stands too far away.
        if player == "a2":
            assert known == before[game, n, player]
        else:
            hurt = [{"player": "b3", "amount": 45}, {"player": "b2", "amount": 20}] if (game, n, player) == ("demo-1-1", 1, "a1") else []
            assert known == shown | {"hurt": hurt}
    assert spot_of(server, "a1")["confirmed"] == shown | {"stance": {"pos": sent["pos"], "view": sent["view"]}, "covers": 4}
    assert spot_of(server, "a1")["stance"] == {"pos": sent["pos"], "view": sent["view"]}
    assert spot_of(server, "a2")["confirmed"] is None

    assert server.put("/api/confirmed-landings", json=sent | {"at": [900, 100], "note": ""}).json() == {"id": key}
    assert [(e["at"], e["note"]) for e in entries(settings)] == [([900.0, 100.0], "")]
    assert spot_of(server, "a1")["confirmed"]["at"] == [900.0, 100.0]

    for _ in range(2):  # also when it is already gone
        gone = server.delete(f"/api/confirmed-landings/{key}")
        assert (gone.status_code, gone.json()) == (200, {"id": key})
    assert read_labels(server) == before
    assert spot_of(server, "a1")["confirmed"] is None


@pytest.mark.parametrize(("change", "status"), [
    ({"map": "nowhere"}, 404),
    ({"ability": "dark-cover"}, 400),
    ({"view": [0, 0, 0]}, 422),
    ({"pos": [10_000_000, 0, 0]}, 422),
    ({"at": [10_000_000, 0]}, 422),
    ({"note": "x" * 201}, 422),
    ({"date": "yesterday"}, 422),
])
def test_what_is_refused(settings, server, change, status):
    refused = server.put("/api/confirmed-landings", json=body(server) | change)
    assert refused.status_code == status and refused.json()["problem"]
    assert not Store(settings.data).confirmed_landings.exists()


def test_only_the_page_of_this_app_can_change_them(settings, server):
    sent = body(server)
    del server.headers["origin"]
    assert server.put("/api/confirmed-landings", json=sent).status_code == 403
    assert server.delete("/api/confirmed-landings/abc").status_code == 403
    assert server.put("/api/confirmed-landings", json=sent, headers={"origin": "https://evil.example"}).status_code == 403
    assert not Store(settings.data).confirmed_landings.exists()


@pytest.mark.parametrize("content", [b"{broken", b'{"format":2,"landings":[]}', b'{"format":1,"landings":[{"id":"a"}]}'])
def test_a_damaged_file_is_never_written_over(settings, server, content):
    before, sent = read_labels(server), body(server)
    path = Store(settings.data).confirmed_landings
    path.parent.mkdir()
    path.write_bytes(content)
    for refused in (server.put("/api/confirmed-landings", json=sent), server.delete("/api/confirmed-landings/a")):
        assert refused.status_code == 500 and str(path) in refused.json()["problem"]
    assert path.read_bytes() == content
    assert read_labels(server) == before, "the app still opens"
    assert str(path) in server.get(LINEUPS).json()["confirmedProblem"]


def test_the_public_demo_holds_none_and_cannot_be_given_one(settings, server):
    server.put("/api/confirmed-landings", json=body(server, note="our secret")).raise_for_status()
    demo.save(settings)
    folder = demo.folder_of(settings)
    assert not [f for f in folder.rglob("*") if f.is_file() and (b'"confirmed"' in f.read_bytes().replace(b'"confirmed":null', b"") or b"our secret" in f.read_bytes())]
    assert site_files.check(folder) == []

    for name in ("landings/demo-1-1", "lineups/demo-t1_demo-1-1_demo-2-1"):
        write_json(folder / "data" / f"{name}.json", server.get(f"/data/{name}.json").json())
    write_json(folder / "confirmed-landings.json", {})
    assert [p.path for p in site_files.check(folder)] == ["confirmed-landings.json", "data/landings/demo-1-1.json", "data/lineups/demo-t1_demo-1-1_demo-2-1.json"]


def test_the_saved_file_is_never_committed():
    for name in ("confirmed-landings.json", "backup/Confirmed-Landings (1).json", "confirmed-landings/confirmed-landings.json.1.2.half"):
        assert check_file(name, b"{}"), name
    for name in ("web/src/confirmed-landings.ts", "docs/confirmed-landings.md", "src/cloudvision/confirmed.py"):
        assert check_file(name, b"") is None, name


def aim(degrees):
    return [math.cos(math.radians(degrees)), math.sin(math.radians(degrees)), 0.0]


def entry(x=0.0, turn=0.0, ability="snake-bite", key="one"):
    return Saved(id=key, map="foundry", ability=ability, pos=(x, 0.0, 0.0), view=tuple(aim(turn)), at=(500.0, 0.0), note="", date="2027-01-02")


def thrown(confirmed, x=0.0, turn=0.0, z=0.0, ability="snake-bite", pos=True, view=True):
    """What one throw of one round shows."""
    cast = {"id": "c1", "t": 5.0, "player": "r1", "ability": ability, "pos": [x, 0.0, z] if pos else None, "view": aim(turn) if view else None}
    return landings.of_round({"casts": [cast], "damage": []}, confirmed)["c1"]


@pytest.mark.parametrize(("ability", "change", "applies"), [
    ("snake-bite", {"x": 99.9}, True), ("snake-bite", {"x": 100.1}, False), ("snake-bite", {"z": 100.1}, False),
    ("snake-bite", {"turn": 3.9}, True), ("snake-bite", {"turn": 4.1}, False),
    ("paranoia", {"x": 149.9}, True), ("paranoia", {"x": 150.1}, False), ("paranoia", {"turn": 7.9}, True), ("paranoia", {"turn": 8.1}, False),
    ("snake-bite", {"pos": False}, False), ("snake-bite", {"view": False}, False),
])
def test_which_throws_it_applies_to(ability, change, applies):
    known = thrown([entry(ability=ability)], ability=ability, **change)
    assert (known["label"] == "confirmed") is applies


def test_another_ability_is_untouched():
    assert thrown([entry()], ability="toxic-screen") == {"label": "estimated_line"}


def test_the_nearest_of_two_wins():
    both = [entry(0, key="far"), entry(60, key="near")]
    assert thrown(both, x=40)["id"] == "near"
    assert thrown(both, x=20)["id"] == "far"
    # Closer by distance, but aimed almost at the limit.
    assert thrown([entry(40, turn=3.9, key="turned"), entry(-50, key="straight")], x=0)["id"] == "straight"


def test_later_hits_of_someone_who_comes_back_count_and_do_not_move_the_area():
    casts = [{"id": "c1", "t": 5.0, "player": "r1", "ability": "snake-bite", "pos": [0.0, 0.0, 0.0], "view": aim(0)}]
    damage = [{"t": t, "from": "r1", "to": to, "with": "snake-bite", "amount": 10, "pos": [x, 0]} for t, to, x in ((7, "b1", 1000), (10, "b2", 1200), (11, "b1", 1200))]
    rnd = {"casts": casts, "damage": damage}
    assert landings.of_round(rnd)["c1"]["at"] == [1000, 0]
    assert landings.of_round(rnd, [entry()])["c1"]["hurt"] == [{"player": "b1", "amount": 20}, {"player": "b2", "amount": 10}]


def row_of_throws(n, *spots):
    """A match with one throw of r1 in each round, from these places."""
    rounds = [
        {"id": f"g{n}:{i}", "n": i, "decided": 90.0, "teams": {"red": {"side": "defense"}}, "damage": [],
         "casts": [{"id": "c1", "t": 5.0, "player": "r1", "ability": "snake-bite", "slot": "GRENADE", "pos": [float(x), 0.0, 0.0], "view": aim(0), "precision": "good"}]}
        for i, x in enumerate(spots, 1)
    ]
    return {"id": f"g{n}", "date": f"2026-01-0{n}", "players": [{"id": "r1", "name": "R", "team": "red", "agent": "viper"}], "rounds": rounds}


def test_every_throw_of_a_lineup_is_confirmed_even_if_the_shown_stance_is_not_close_to_all():
    matches = [row_of_throws(1, -90, 0, 90), row_of_throws(2, 90, 90)]
    [spot] = lineups.find(matches, "red", None)["abilities"][0]["spots"]
    assert (spot["pos"][0], spot["stance"]["pos"][0], spot["rounds"]) == (90.0, 0.0, 5)

    confirmed = [Saved(id="one", map="foundry", ability="snake-bite", **spot["stance"], at=(500.0, 0.0), note="", date="2027-01-02")]
    assert [k["c1"]["label"] for m in matches for k in landings.find(m, confirmed)["rounds"].values()] == ["confirmed"] * 5
    [spot] = lineups.find(matches, "red", None, confirmed)["abilities"][0]["spots"]
    assert spot["confirmed"]["id"] == "one"


def test_an_entry_of_a_lineup_close_by_counts_what_it_covers_and_does_not_stop_this_one_from_having_its_own():
    matches = [row_of_throws(1, 90, 150, 180), row_of_throws(2, 90, 160)]
    def spot(*confirmed):
        return lineups.find(matches, "red", None, confirmed)["abilities"][0]["spots"][0]

    near = spot(entry(0))
    assert near["stance"]["pos"] == [90.0, 0.0, 0.0]
    assert near["confirmed"]["stance"]["pos"] == [0.0, 0.0, 0.0] and near["confirmed"]["covers"] == 2
    own = spot(entry(0), entry(90, key="own"))["confirmed"]
    assert (own["id"], own["covers"]) == ("own", 5)
    assert spot(entry(-11))["confirmed"] is None


def test_someone_who_comes_back_counts_for_the_area_they_came_back_to():
    casts = [{"id": f"c{i}", "t": t, "player": "r1", "ability": "snake-bite", "pos": [0.0, 0.0, 0.0], "view": aim(0)} for i, t in ((1, 5.0), (2, 6.0))]
    damage = [{"t": t, "from": "r1", "to": to, "with": "snake-bite", "amount": a, "pos": [x, 0]} for t, to, a, x in ((7, "b1", 10, 1000), (9, "b2", 20, 2100), (11, "b3", 30, 1200))]
    known = landings.of_round({"casts": casts, "damage": damage}, [entry()])
    hurt = {i: [v["player"] for v in k["hurt"]] for i, k in known.items()}
    assert sorted(hurt.values()) == [["b1", "b3"], ["b2"]]
