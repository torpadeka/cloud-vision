import time

import pytest
from fastapi.testclient import TestClient

from cloudvision.library import Library
from cloudvision.server.app import create_app
from cloudvision.settings import Settings

from .feed import Feed, save, table

HERE = "http://127.0.0.1:8710"


@pytest.fixture
def client(tmp_path):
    """The app with one small match, and one that can't be opened."""
    grid = tmp_path / "grid"
    feed = Feed(series="77")
    feed.round(0, 1)
    feed.finish(80)
    [game] = save(grid, feed)

    def row(number, game_id, valid):
        return {
            "title": "val", "series_id": "77", "game_id": game_id, "game_number": number, "map": "foundry", "started_at": "2026-01-02T12:00:00Z",
            "finished": "True", "team1_id": "m1", "team1_name": "One", "team1_score": 1, "team2_id": "m2", "team2_name": "Two", "team2_score": 0,
            "session": "1", "session_valid": valid,
        }

    table(grid / "meta" / "games.csv", [row(1, game.game_id, "True"), row(2, "other", "False")])
    table(grid / "val" / "series.csv", [{"series_id": "77", "event": "Cup", "stage": "", "scheduled_start": "2026-01-02", "teams": "One vs Two"}])
    settings = Settings(project=tmp_path / "project", grid=grid, data=tmp_path / "data")
    library = Library(settings)
    with TestClient(create_app(settings, library), base_url=HERE) as c:
        yield c
    library.close()


def wait_for(client, map_id):
    for _ in range(100):
        job = client.get(f"/api/games/{map_id}/import").json()
        if job["state"] in ("done", "failed"):
            return job
        time.sleep(0.05)
    raise AssertionError("the import never ended")


def test_import_then_open(client):
    listed = client.get("/data/catalog.json").json()["series"][0]["games"]
    assert [(g["id"], g["ready"]) for g in listed] == [("77-1", False), ("77-2", False)]
    assert client.get("/data/games/77-1.json").status_code == 404
    assert client.post("/api/games/77-1/import").status_code == 202
    assert wait_for(client, "77-1") == {"state": "done", "progress": 1.0, "problem": None}
    assert client.get("/data/games/77-1.json").json()["id"] == "77-1"
    assert client.get("/data/reports/77-1.json").json()["counts"]["rounds"] == 1
    assert client.get("/data/catalog.json").json()["series"][0]["games"][0]["ready"]


def test_import_says_why_it_failed(client):
    assert client.post("/api/games/77-2/import").json()["problem"] == "GRID marked this match as not valid."
    assert client.post("/api/games/nope/import").json()["state"] == "failed"
    grid = client.app.state.library.settings.grid
    (grid / "val" / "events_77_grid.jsonl.zst").write_bytes(b"broken")
    client.post("/api/games/77-1/import")
    assert "can't be read" in wait_for(client, "77-1")["problem"]


@pytest.mark.parametrize("path", ["/data/games/..%2F..%2Fsecret.json", "/data/games/77-9.json", "/data/reports/%2e%2e.json", "/api/unknown", "/data/.env"])
def test_unknown_files_are_not_served(client, path):
    assert client.get(path).status_code in (404, 405)


def test_other_websites_are_kept_out(client):
    assert client.get("/api/status", headers={"host": "evil.example"}).status_code == 403
    assert client.post("/api/games/77-1/import", headers={"origin": "https://evil.example"}).status_code == 403
    assert client.post("/api/games/77-1/import", headers={"origin": HERE}).status_code == 202


def test_status_and_missing_web_app(client):
    status = client.get("/api/status").json()
    assert status["app"] == "cloudvision" and status["hasGrid"] and status["samples"]["state"] == "waiting"
    assert "npm --prefix web run build" in client.get("/").text
