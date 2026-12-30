import orjson
import pytest

from cloudvision.importer import build
from cloudvision.importer.build import FORMAT, ImportFailed, buy, import_map
from cloudvision.importer.bulk import import_many
from cloudvision.store import Store

from .feed import BLUE, RED, Feed, save


def test_a_round_has_its_basic_facts(load):
    feed = Feed()
    feed.start(0, 1)
    feed.cast(8, "b1")
    feed.drop(20)
    feed.move(25, a1=(300.0, 40.0))
    feed.plant(50, "a1")
    feed.hurt(60, "a1", "b1", "vandal", 140)
    feed.kill(60, "a1", "b1", assists=("a2",))
    feed.win(95, RED, "bombExploded")
    feed.end(102)
    feed.finish(103)
    match, report = load(feed, score=(1, 0))

    assert match["format"] == FORMAT and match["map"] == "foundry"
    assert match["bounds"] == [-1000, -1000, 5000, 5000]
    assert match["teams"] == [{"id": RED, "name": "Team m1", "score": 1}, {"id": BLUE, "name": "Team m2", "score": 0}]
    assert len(match["players"]) == 10
    [r] = match["rounds"]
    assert (r["id"], r["n"], r["winner"], r["endReason"]) == ("t1-1:1", 1, RED, "bombExploded")
    assert (r["start"], r["decided"], r["end"]) == (-20, 75, 82)
    assert r["teams"][RED] == {"side": "attack", "buy": "pistol", "loadout": 20_000, "money": 500}
    assert r["teams"][BLUE]["side"] == "defense"
    assert r["gear"]["a1"] == {"items": ["vandal", "heavyshield"], "abilities": {"recon-bolt": 1}, "loadout": 4000, "money": 100}
    assert r["plant"] == {"t": 30, "player": "a1", "pos": [300, 40]} and r["defuse"] is None
    [kill] = r["kills"]
    assert (kill["t"], kill["killer"], kill["victim"], kill["with"], kill["assists"], kill["first"]) == (40, "a1", "b1", "vandal", ["a2"], True)
    assert r["damage"] == [{"t": 40, "from": "a1", "to": "b1", "with": "vandal", "amount": 140, "pos": [500, 0]}]
    assert report["gaps"] == []


def test_utility_before_the_barriers_drop_is_negative(load):
    feed = Feed()
    feed.start(0, 1)
    feed.cast(8, "b1")
    feed.drop(20)
    feed.win(50)
    feed.end(57)
    [cast] = load(feed)[0]["rounds"][0]["casts"]
    assert cast["t"] == -12


def test_only_the_wanted_map_is_read(load):
    one, two = Feed("game-1"), Feed("game-2")
    one.round(0, 1, RED)
    one.finish(60)
    two.round(100, 1, BLUE)
    two.round(200, 2, BLUE)
    two.finish(300)
    match, _ = load(one, two, number=2)
    assert match["gameId"] == "game-2" and [r["winner"] for r in match["rounds"]] == [BLUE, BLUE]


def test_rolled_back_rounds_are_undone(load):
    """After a technical problem, rounds are played again and the first try doesn't count."""
    feed = Feed()
    feed.round(0, 1)
    start = feed.start(100, 2)
    drop = feed.drop(120)
    cast = feed.cast(125, "a1")
    hit = feed.hurt(130, "a1", "b1", "vandal")
    kill = feed.kill(130, "a1", "b1")
    for kind, event in (("player-killed-player", kill), ("player-damaged-player", hit), ("player-used-ability", cast),
                        ("round-ended-freezetime", drop), ("game-started-round", start)):
        feed.undo(140, kind, event)
    feed.round(200, 2, BLUE)
    feed.finish(260)
    match, report = load(feed, score=(1, 1))
    second = match["rounds"][1]
    assert second["winner"] == BLUE and second["kills"] == [] and second["casts"] == [] and second["damage"] == []
    assert report["playedAgain"] == [2] and report["gaps"] == []


def test_a_round_that_was_ended_too_early_goes_on(load):
    feed = Feed()
    feed.start(0, 1)
    feed.drop(20)
    won, ended = feed.win(40, BLUE), feed.end(47)
    feed.undo(50, "game-ended-round", ended)
    feed.undo(50, "team-won-round", won)
    feed.kill(60, "a1", "b1")
    feed.win(61, RED)
    feed.end(68)
    [r] = load(feed)[0]["rounds"]
    assert r["winner"] == RED and len(r["kills"]) == 1 and r["end"] == 48


@pytest.mark.parametrize(("skip", "why"), [("win", "no winner"), ("drop", "barriers never dropped"), ("end", "never ended")])
def test_incomplete_rounds_are_left_out_and_named(load, skip, why):
    feed = Feed()
    feed.round(0, 1)
    feed.start(100, 2)
    if skip != "drop":
        feed.drop(120)
    if skip != "win":
        feed.win(150)
    if skip != "end":
        feed.end(157)
    match, report = load(feed)
    assert [r["n"] for r in match["rounds"]] == [1]
    [gap] = report["gaps"]
    assert gap["what"] == "round-left-out" and "round 2 " in gap["text"] and why in gap["text"]


def test_cancelled_rounds_do_not_shift_the_numbers(load):
    """The second pistol round is round 13, also when GRID counts a cancelled round before it."""
    feed = Feed()
    for i in range(5):
        feed.round(100 * i, i + 1)
    feed.start(500, 6)
    feed.drop(520)
    feed.end(520)
    for i in range(6, 14):
        feed.round(100 * i, i + 1)
    match, _ = load(feed, score=(13, 0))
    assert [r["n"] for r in match["rounds"]] == list(range(1, 14))
    assert [r["n"] for r in match["rounds"] if r["teams"][RED]["buy"] == "pistol"] == [1, 13]
    assert match["rounds"][-1]["id"] == "t1-1:13"
    shifted, _ = load(feed, score=(14, 0))
    assert shifted["rounds"][-1]["n"] == 14, "a round is really missing, so GRID's own numbers are safer"


def test_substitutes_are_left_out(load):
    feed = Feed()
    feed.extra = [{"id": "sub", "name": "SUB", "participationStatus": "inactive"}]
    feed.round(0, 1)
    match, report = load(feed)
    assert len(match["rounds"][0]["gear"]) == 10 and "sub" not in match["rounds"][0]["gear"]
    assert report["gaps"] == []


def test_ability_kills_are_named_by_the_damage_right_before(load):
    """GRID never names a weapon when an ability kills."""
    feed = Feed()
    feed.start(0, 1)
    feed.drop(20)
    feed.hurt(30, "a1", "b1", "shock-bolt")
    feed.kill(30, "a1", "b1", weapon=None)
    feed.hurt(40, "a1", "b2", "vandal")
    feed.kill(45, "a1", "b2", weapon=None)
    feed.win(50)
    feed.end(57)
    match, report = load(feed)
    assert [k["with"] for k in match["rounds"][0]["kills"]] == ["shock-bolt", None]
    assert [g["what"] for g in report["gaps"]] == ["kill-weapon"]


def test_self_kills_and_revives(load):
    feed = Feed()
    feed.start(0, 1)
    feed.drop(20)
    feed.kill(30, "a1", "a1", weapon=None)
    feed.move(31, a1=(900.0, 900.0))
    feed.revive(35, "a2", "a1")
    feed.move(36, a1=(950.0, 900.0))
    feed.kill(40, "b1", "a2")
    feed.win(50)
    feed.end(57)
    match, report = load(feed)
    r = match["rounds"][0]
    assert [(k["kind"], k["first"]) for k in r["kills"]] == [("self", False), ("enemy", True)]
    assert r["revives"] == [{"t": 15, "player": "a1", "by": "a2"}]
    assert [11, 900, 900] not in r["positions"]["a1"], "a dead player has no position"
    assert [16, 950, 900] in r["positions"]["a1"]
    assert report["gaps"] == []


def test_a_plant_without_a_player(load):
    feed = Feed()
    feed.start(0, 1)
    feed.drop(20)
    feed.plant(40, None)
    feed.win(85, RED, "bombExploded")
    feed.end(92)
    match, report = load(feed)
    assert match["rounds"][0]["plant"] == {"t": 20, "player": None, "pos": None}
    assert [g["what"] for g in report["gaps"]] == ["plant-player"]


@pytest.mark.parametrize(("cast", "x", "precision"), [
    ({}, 0, "good"),
    ({"before": -500, "after": 500}, 0, "rough"),
    ({"quality": "gap_exceeded", "before": -90, "after": 7000}, -100, "rough"),
    ({"quality": "gap_exceeded", "before": -7000, "after": 90}, 100, "rough"),
    ({"quality": "missing_after"}, 0, "rough"),
    ({"quality": "missing_both", "between": False}, None, "none"),
])
def test_cast_positions_say_how_exact_they_are(load, cast, x, precision):
    feed = Feed()
    feed.start(0, 1)
    feed.drop(20)
    feed.cast(30, "a1", **cast)
    feed.win(50)
    feed.end(57)
    [found] = load(feed)[0]["rounds"][0]["casts"]
    assert found["precision"] == precision
    assert found["pos"] == (None if x is None else [x, 0, 200])


def test_a_wrong_score_is_reported(load):
    feed = Feed()
    feed.round(0, 1)
    [gap] = load(feed, score=(2, 0))[1]["gaps"]
    assert gap["text"] == "GRID's index says 2:0, but the complete rounds give 1:0."


def test_round_types_are_checked_in_order():
    assert [buy(1, 20_000), buy(13, 0), buy(2, 10_000), buy(2, 9_999), buy(14, 25_000)] == ["pistol", "pistol", "gun", "low", "gun"]


def test_damaged_files_give_a_clear_message(tmp_path):
    feed = Feed()
    feed.round(0, 1)
    [game] = save(tmp_path, feed)
    path = tmp_path / "val" / "events_t1_grid.jsonl.zst"
    path.write_bytes(path.read_bytes()[:60])
    with pytest.raises(ImportFailed, match="can't be read|no complete round"):
        import_map(game, tmp_path, Store(tmp_path / "out"))
    path.unlink()
    with pytest.raises(ImportFailed, match="is missing"):
        import_map(game, tmp_path, Store(tmp_path / "out"))


def test_an_older_file_format_is_imported_again(tmp_path, monkeypatch):
    feed = Feed()
    feed.round(0, 1)
    games = save(tmp_path, feed)
    store = Store(tmp_path / "out")
    import_map(games[0], tmp_path, store)
    assert store.has_game("t1-1", FORMAT)
    assert not store.has_game("t1-1", FORMAT + 1)
    assert store.games(FORMAT + 1) == set()


def test_bulk_import_continues_where_it_stopped(tmp_path):
    games = []
    for i in range(4):
        feed = Feed(f"game-{i}", series=f"s{i}")
        feed.round(0, 1)
        games += save(tmp_path, feed)
    store = Store(tmp_path / "out")
    done = []
    assert import_many(games[:2], tmp_path, store, lambda g, r, p: done.append(g.id), workers=2) == 0
    (store.root / "games" / "s3-1.json.99.half").write_bytes(b'{"format":1,')
    assert import_many(games, tmp_path, store, lambda g, r, p: done.append(g.id), workers=2) == 2
    assert sorted(done) == ["s0-1", "s1-1", "s2-1", "s3-1"]
    assert not list(store.root.glob("*/*.half"))
    assert store.games(FORMAT) == {g.id for g in games}


def test_a_failed_write_leaves_the_old_file(tmp_path, monkeypatch):
    store = Store(tmp_path)
    path = store.game("x-1")
    build.write_json(path, {"format": 1, "old": True})

    def broken(*_):
        raise OSError("disk full")

    monkeypatch.setattr("os.replace", broken)
    with pytest.raises(OSError):
        build.write_json(path, {"format": 1, "old": False})
    assert orjson.loads(path.read_bytes())["old"] is True
    assert not list(tmp_path.glob("*/*.half"))
