from dataclasses import replace

import pytest
from fastapi.testclient import TestClient

from cloudvision import catalog, demo
from cloudvision.importer.build import import_map
from cloudvision.library import Library
from cloudvision.server.app import create_app
from cloudvision.settings import Settings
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
        for path in saved:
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
