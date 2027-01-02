from dataclasses import replace
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from cloudvision import catalog, cli, demo, start
from cloudvision.importer.build import import_map
from cloudvision.library import Library
from cloudvision.server.app import create_app
from cloudvision.settings import Settings
from cloudvision.site_files import NOTICE, NOTICE_FILE
from cloudvision.store import Store, read_json, write_json

from .feed import Feed, save, table


def matches(folder, series, one, two):
    feed = Feed(series=series, game_id=f"game-{series}")
    feed.round(0, 1)
    feed.finish(80)
    [game] = save(folder, feed)
    table(folder / "meta" / "games.csv", [{
        "title": "val", "series_id": series, "game_id": game.game_id, "game_number": 1, "map": "foundry", "started_at": "2026-01-02T12:00:00Z",
        "finished": "True", "team1_id": "m1", "team1_name": one, "team1_score": 1, "team2_id": "m2", "team2_name": two, "team2_score": 0,
        "session": "1", "session_valid": "True",
    }])
    table(folder / "val" / "series.csv", [{"series_id": series, "event": "Cup", "stage": "", "scheduled_start": "2026-01-02", "teams": f"{one} vs {two}"}])


@pytest.fixture
def settings(tmp_path):
    """One made-up and one real match, both imported, and a built page."""
    found = Settings(project=tmp_path / "project", grid=tmp_path / "grid", data=tmp_path / "data")
    matches(found.samples, "demo-1", "Foxes", "Anvil")
    matches(found.grid, "2912345", "Realteam", "Otherteam")
    store = Store(found.data)
    for game in catalog.read((found.grid, False), (found.samples, True)).usable() + catalog.read((found.samples, True)).usable(made_up=True):
        import_map(game, found.samples if game.made_up else found.grid, store, lambda part: None)
    found.web.mkdir(parents=True)
    (found.web / "index.html").write_text("<title>CloudVision</title>")
    return found


def test_the_files_say_what_the_server_says(settings):
    assert demo.save(settings) == ["demo-1-1"]
    folder = demo.folder_of(settings)
    assert (folder / "index.html").is_file()
    with TestClient(create_app(replace(settings, grid=settings.data / "nothing")), base_url="http://127.0.0.1:8710") as server:
        saved = [f.relative_to(folder).as_posix() for f in folder.glob("data/**/*.json")]
        assert {"data/catalog.json", "data/games/demo-1-1.json", "data/reports/demo-1-1.json", *(f"data/{k}/demo-1-1.json" for k in demo.COUNTED)} <= set(saved)
        for path in set(saved) - {"data/start.json"}:  # only the public demo has that screen
            assert read_json(folder / path) == server.get(f"/{path}").json(), path


def test_nothing_real_or_private_gets_in(settings):
    store = Store(settings.data)
    write_json(store.ai_settings, {"key": "sk-secret"})
    for picture in (store.minimap("foundry"), store.ability_icon("recon-bolt")):
        picture.parent.mkdir(exist_ok=True)
        picture.write_bytes(b"riot")
    demo.save(settings)
    files = [f for f in demo.folder_of(settings).rglob("*") if f.is_file()]
    assert not [f for f in files if any(text in f.name.encode() + f.read_bytes() for text in (b"2912345", b"Realteam", b"sk-secret", b"riot"))]


@pytest.mark.parametrize("made_up", [True, False])
def test_a_real_map_comes_with_its_notice(settings, made_up):
    """It says that the map is not under the MIT license, and `check-site` stops a site without it."""
    write_json(Store(settings.data).map("foundry"), {"map": "foundry", "madeUp": made_up})
    demo.save(settings)
    notice = demo.folder_of(settings) / NOTICE_FILE
    assert notice.is_file() is not made_up
    assert made_up or notice.read_text(encoding="utf-8") == NOTICE


def test_saving_again_drops_old_files_but_never_a_folder_of_someone_else(settings):
    demo.save(settings)
    folder = demo.folder_of(settings)
    old = folder / "data" / "players" / "demo-9-1.json"
    old.write_text("{}")
    demo.save(settings)
    assert not old.exists()

    (folder / "data" / "catalog.json").unlink()
    (folder / "notes.txt").write_text("mine")
    with pytest.raises(demo.NotSaved, match="holds something else"):
        demo.save(settings)
    assert (folder / "notes.txt").read_text() == "mine"


def test_a_stopped_run_keeps_the_old_demo_and_does_not_block_the_next(settings, monkeypatch):
    demo.save(settings)
    folder = demo.folder_of(settings)

    def stop(*args):
        raise KeyboardInterrupt

    with monkeypatch.context() as patch:
        patch.setattr(demo.Library, "operator", stop)
        with pytest.raises(KeyboardInterrupt):
            demo.save(settings)
    assert (folder / "data" / "catalog.json").is_file()
    assert demo.save(settings) == ["demo-1-1"]
    assert sorted(p.name for p in settings.data.glob("demo*")) == ["demo"]


def test_a_demo_in_use_is_explained(settings, monkeypatch):
    def busy(self, target):
        raise PermissionError(13, "Access is denied")

    monkeypatch.setattr("pathlib.Path.rename", busy)
    with pytest.raises(demo.NotSaved, match="could not be replaced"):
        demo.save(settings)


def test_it_says_what_is_missing(settings):
    Store(settings.data).game("demo-1-1").unlink()
    with pytest.raises(demo.NotSaved, match="not there yet"):
        demo.save(settings)
    (settings.web / "index.html").unlink()
    with pytest.raises(demo.NotSaved, match="not built yet"):
        demo.save(settings)


def test_the_first_screen_is_saved_and_the_command_says_what_it_lacks(settings, monkeypatch, capsys):
    monkeypatch.setattr(cli, "_make_samples", lambda *args, **more: 0)
    monkeypatch.setattr(cli.settings_module, "load", lambda: settings)
    assert cli.main(["save-demo"]) == 1, "the build must not publish a first screen with a gap"
    found = read_json(demo.folder_of(settings) / "data" / "start.json")
    assert found == {"format": 1, "round": None, "throw": None, "summary": {"match": "demo-1-1"}, "tip": None}
    assert "no link to: round, throw, tip." in capsys.readouterr().err


TEAMS = [{"id": "demo-t1", "name": "Foxes"}, {"id": "demo-t2", "name": "Anvil"}]
PLAYERS = [{"id": "a", "name": "ann", "team": "demo-t1"}, {"id": "b", "name": "bob", "team": "demo-t2"}, {"id": "c", "name": "cat", "team": "demo-t1"}]


def a_game(n):
    return SimpleNamespace(id=f"demo-{n}-1", date=f"2026-01-0{n}", map_file="foundry", team_ids=("demo-t1", "demo-t2"))


def cast(name, t, ability="snake-bite", player="a", **change):
    return {"id": name, "t": t, "player": player, "ability": ability, "pos": [1, 2, 0], "view": [1, 0, 0], "precision": "good"} | change


def hit(t, amount, to="b", ability="snake-bite", player="a"):
    return {"t": t, "from": player, "to": to, "with": ability, "amount": amount}


def a_tip(beaten, did=((5, 1),), worked=10, **change):
    facts = [{"id": f"near-{i}", "beaten": one, "worked": other, "examples": [f"r{i}", f"q{i}", "x"]} for i, (one, other) in enumerate(did)]
    lines = [{"facts": [f"practice-{i}"], "rounds": f["examples"][:2]} for i, f in enumerate(facts, 1)]
    return {"team": "demo-t1", "side": "attack", "buy": "gun", "plan": "Lean A", "source": "team", "beaten": beaten, "worked": worked, "did": facts, "brief": {"lines": lines}} | change


@pytest.fixture
def first(tmp_path):
    """Writes the files of two matches and picks the links."""
    def pick(rounds=(), chances=(), tips=(), older=(), use3d=True):
        for n, (some, tried) in enumerate(((rounds, older), ((), tips)), 1):
            casts = [{"n": i, "decided": 60, "casts": c, "damage": d} for i, (c, d) in enumerate(some, 1)]
            write_json(tmp_path / "games" / f"demo-{n}-1.json", {"id": f"demo-{n}-1", "teams": TEAMS, "players": PLAYERS, "rounds": casts})
            write_json(tmp_path / "beaten" / f"demo-{n}-1.json", {"tips": list(tried)})
        for n, keys in enumerate(chances, 1):
            write_json(tmp_path / "win-chances" / f"demo-{n}-1.json", {"on": keys is not None, "learned": 900, "keyRounds": keys or []})
        write_json(tmp_path / "maps" / "foundry.json", {"check": {"use3d": use3d}})
        return start.pick(tmp_path, [a_game(1), a_game(2)])
    return pick


def test_the_first_screen_opens_the_biggest_swing_and_its_match(first):
    def key(n, swing):
        return {"n": n, "t": 12.5, "swing": swing, "text": f"Round {n}."}

    found = first(chances=([key(3, .2), key(4, .4)], [key(5, .3)]))
    assert found["round"] == {"match": "demo-1-1", "n": 4, "t": 12.5, "text": "Round 4.", "learned": 900} and found["summary"] == {"match": "demo-1-1"}
    found = first(chances=(None, None))
    assert found["round"] is None and found["summary"] == {"match": "demo-2-1"}, "without a round, the latest match"


def test_the_throw_is_one_that_surely_did_the_damage(first):
    good = ([cast("c1", 10)], [hit(12, 30), hit(13, 20)])
    assert first([good])["throw"] == {"match": "demo-1-1", "n": 1, "cast": "c1", "t": 10, "player": "ann", "ability": "Snake Bite", "amount": 50, "hurt": 1}
    for why, casts, hits in (
        ("two of them", [cast("c1", 10), cast("c2", 11)], [hit(12, 90)]),
        ("too late", [cast("c1", 10)], [hit(21, 90)]),
        ("before the throw", [cast("c1", 10)], [hit(9, 90)]),
        ("after the round", [cast("c1", 55)], [hit(61, 90)]),
        ("a teammate", [cast("c1", 10)], [hit(12, 90, to="c")]),
        ("no aim", [cast("c1", 10, view=[0, 0, 0])], [hit(12, 90)]),
        ("rough", [cast("c1", 10, precision="rough")], [hit(12, 90)]),
        ("aim says nothing", [cast("c1", 10, ability="orbital-strike")], [hit(12, 90, ability="orbital-strike")]),
        ("a gun", [cast("c1", 10)], [hit(12, 90, ability="spectre")]),
    ):
        assert first([(casts, hits), good])["throw"]["n"] == 2, why
    assert first([good], use3d=False)["throw"] is None


def test_the_tip_is_a_clear_one_from_the_latest_match(first):
    expected = {"team": "demo-t1", "name": "Foxes", "map": "foundry", "side": "attack", "plan": "Lean A", "beaten": 8, "worked": 10}
    assert first(tips=[a_tip(6, plan="Lean B"), a_tip(8)], older=[a_tip(20)])["tip"] == expected
    assert first(tips=[a_tip(9, side="defense", plan="2-3"), a_tip(8)])["tip"] == expected, "attack plans explain themselves"
    assert first(tips=[a_tip(9, side="defense", plan="2-3")])["tip"]["plan"] == "2-3"
    for why, other in (
        ("rounds of other teams", a_tip(9, source="others")), ("a low buy", a_tip(9, buy="low")), ("a mix", a_tip(9, plan="Spread out")),
        ("nothing to try", a_tip(9, did=())), ("no text", a_tip(9, brief=None)), ("more common when it worked", a_tip(9, did=((5, 1), (3, 6)))),
    ):
        assert first(tips=[other, a_tip(8)])["tip"] == expected, why
    assert first(tips=[a_tip(10, did=((5, 5),))])["tip"]["beaten"] == 10, "just as common is fine"
