import time

import httpx2
import pytest
from fastapi.testclient import TestClient

from cloudvision.ai.facts import MADE_UP
from cloudvision.ai.service import Off, Service
from cloudvision.ai.writer import Writer
from cloudvision.analysis.win_chance import FORMAT as WIN_FORMAT
from cloudvision.library import Library
from cloudvision.server.app import create_app
from cloudvision.settings import Settings
from cloudvision.store import write_json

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


def test_player_numbers_of_an_imported_match(client):
    assert client.get("/data/players/77-1.json").status_code == 404
    client.post("/api/games/77-1/import")
    wait_for(client, "77-1")
    counts = client.get("/data/players/77-1.json").json()
    assert (counts["id"], counts["hasSwing"], len(counts["players"])) == ("77-1", False, 10)


def test_plans_of_an_imported_match_say_why_they_are_missing(client):
    assert client.get("/data/plans/77-1.json").status_code == 404
    client.post("/api/games/77-1/import")
    wait_for(client, "77-1")
    found = client.get("/data/plans/77-1.json").json()
    assert found["id"] == "77-1" and found["groups"] == [] and found["why"].startswith("Plans need the map of")


def test_utility_of_an_imported_match(client):
    assert client.get("/data/utility/77-1.json").status_code == 404
    client.post("/api/games/77-1/import")
    wait_for(client, "77-1")
    found = client.get("/data/utility/77-1.json").json()
    assert found["id"] == "77-1" and not found["hasPlaces"] and len(found["damage"]) == 10


def test_landings_of_an_imported_match(client):
    assert client.get("/data/landings/77-1.json").status_code == 404
    client.post("/api/games/77-1/import")
    wait_for(client, "77-1")
    found = client.get("/data/landings/77-1.json").json()
    casts = {str(r["n"]): {c["id"] for c in r["casts"]} for r in client.get("/data/games/77-1.json").json()["rounds"]}
    assert found["id"] == "77-1" and {n: set(labels) for n, labels in found["rounds"].items()} == casts


def test_operator_of_an_imported_match(client):
    assert client.get("/data/operator/77-1.json").status_code == 404
    client.post("/api/games/77-1/import")
    wait_for(client, "77-1")
    found = client.get("/data/operator/77-1.json").json()
    assert found["id"] == "77-1" and not found["hasPlaces"] and len(found["sides"]) == 4


def test_win_chances_in_an_older_format_count_as_missing(client):
    path = client.app.state.library.store.win_chances("77-1")
    for content, status in (({"format": 0, "id": "77-1"}, 404), ({"format": WIN_FORMAT, "id": "77-1"}, 200)):
        write_json(path, content)
        assert client.get("/data/win-chances/77-1.json").status_code == status
    assert client.get("/data/win-chances/..%2Fgames%2F77-1.json").status_code == 404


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


def ai_client(tmp_path, service, handler=None):
    settings = Settings(project=tmp_path / "project", grid=tmp_path / "grid", data=tmp_path / "data", ai=service)
    library = Library(settings)
    writer = Writer(service, library.store, httpx2.MockTransport(handler)) if handler else None
    return TestClient(create_app(settings, library, writer), base_url=HERE)


@pytest.mark.parametrize(("key", "end"), [("test-key-abcd1234", "1234"), ("short-key", None), (None, None)], ids=["long", "short", "none"])
def test_ai_status_never_holds_the_key(tmp_path, key, end):
    reply = ai_client(tmp_path, Service("https://ai.example/v1", "m", key)).get("/api/ai")
    assert reply.json() == {"on": True, "service": "ai.example", "url": "https://ai.example/v1", "model": "m", "keyEnd": end, "problem": None,
                            "kind": "other", "hasKey": bool(key), "source": "env", "inEnv": True}
    assert not key or key not in reply.text


def test_ai_off(tmp_path):
    client = ai_client(tmp_path, Off("Add CLOUDVISION_AI_URL to .env."))
    assert client.get("/api/ai").json() == {
        "on": False, "service": None, "url": None, "model": None, "keyEnd": None, "problem": "Add CLOUDVISION_AI_URL to .env.",
        "kind": "off", "hasKey": False, "source": "env", "inEnv": False,
    }
    test = client.post("/api/ai/test", headers={"origin": HERE}).json()
    assert (test["passed"], test["removed"], test["cost"]) == (0, 0, None)
    assert len(test["text"]["lines"]) == len(MADE_UP)


def test_ai_test_from_our_own_page_only(tmp_path):
    sent = []

    def answer(request):
        sent.append(request)
        content = '{"lines": [{"text": "kestrel won the opening duel.", "facts": ["test-3"]}]}'
        return httpx2.Response(200, json={"choices": [{"finish_reason": "stop", "message": {"content": content}}], "usage": {"cost": 0.5}})

    client = ai_client(tmp_path, Service("https://ai.example/v1", "m"), answer)
    assert client.post("/api/ai/test", headers={"origin": "https://evil.example"}).status_code == 403
    assert not sent
    test = client.post("/api/ai/test", headers={"origin": HERE}).json()
    assert test["text"] == {
        "lines": [{"text": "kestrel won the opening duel.", "facts": ["test-3"], "rounds": ["test-1:3"], "model": "m"}], "problem": None,
    }
    assert (test["passed"], test["removed"], test["cost"]) == (1, 0, 0.5)
    assert isinstance(test["seconds"], float)
