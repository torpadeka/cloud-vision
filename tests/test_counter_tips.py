"""Counter tips must remain traceable even if the model gives a fluent but false answer."""

import json

import httpx2
import pytest
from fastapi.testclient import TestClient

from cloudvision.ai.service import Off, Service
from cloudvision.ai.tips import brief, facts_for, validate
from cloudvision.ai.writer import Writer
from cloudvision.analysis import signs
from cloudvision.server.app import create_app
from cloudvision.settings import Settings
from cloudvision.store import Store

HERE = "http://127.0.0.1:8710"
ROUNDS = ["game-a:3", "game-b:3"]
SERVICE = Service("https://ai.example/v1", "test-model", "test-key")


def plan():
    return {
        "plan": "Lean A", "side": "attack", "source": "team", "beaten": 6, "worked": 9,
        "watch": [{"round": r} for r in ROUNDS],
        "did": [{"id": "recon-A", "text": "Recon used near A in the first 20 seconds",
                 "rounds": ROUNDS, "beaten": 5, "worked": 2}],
        "ended": [{"id": "first-kill", "text": "The defenders got the first kill", "rounds": ROUNDS}],
    }


@pytest.mark.parametrize("answer", [
    "Stack A to win these rounds.",
    "Try winning the opening duel.",
    "Rehearse getting the first kill.",
    "Practice defusing the spike.",
    "Practice planting the spike.",
    "Try eliminating everyone.",
    "Let the time run out.",
    "This is the best answer.",
    "Recon wins more rounds.",
    "Using recon always helps.",
    "A flash guarantees the opening duel.",
    "They will win with this setup.",
    "This should raise the chance to win.",
    "This works on every map.",
    "This is why they won.",
    "Try using recon near B in the first 20 seconds.",
    "Try using recon near A in the first 10 seconds.",
    "Try using a smoke near A in the first 20 seconds.",
    "Try using recon near A in the last 20 seconds.",
    "Try using recon near A in the first 20 seconds and rotate.",
    "Try using recon near A in the first 20 seconds. It works.",
    "Try using recon near A in the first 20 seconds. Round 12.",
    "Try using recon near A in the first 20 seconds. Ｗｉｎ.",
    "Do not use recon near A in the first 20 seconds.",
    "",
])
def test_bad_answer_is_removed(answer):
    assert validate(answer, ["practice-1"], facts_for(plan()))


def test_only_actions_with_rounds_can_be_practiced():
    tip = plan()
    facts = facts_for(tip)
    line = "Try using recon near A in the first 20 seconds."
    assert validate(line, ["practice-1"], facts) is None
    for cites in ([], ["first-kill"], ["watch"], ["practice-1", "spot"], ["practice-2"]):
        assert validate(line, cites, facts)
    assert validate(facts[1].text.replace("5 of 6", "2 of 6"), ["beaten-1"], facts)
    tip["did"] = [*tip["ended"], dict(tip["did"][0], rounds=[])]
    assert not any(f.id.startswith("practice") for f in facts_for(tip))
    assert brief(tip | {"source": None}) is None


def test_spot_uses_the_teams_lineup_even_when_the_drill_comes_from_other_teams():
    spot = {"place": "A Main", "t": 2, "throws": [
        {"round": f"own:{n}", "t": t} for n, t in [(1, 3), (1, -12.4), (2, 2), (3, 4), (4, 5), (5, 0)]
    ]}
    lineups = {"abilities": [{"agent": "astra", "ability": "gravity-well", "player": "p", "side": "attack", "spots": [spot]}]}
    plans = {f"own:{n}": "Lean A" if n < 5 else "Spread out" for n in range(1, 6)}
    cue, = signs.find(lineups, "attack", "Lean A", plans, for_tip=True)
    assert cue["times"] == {"own:1": -12.4, "own:2": 2}
    tip = plan() | {"source": "others", "sign": cue}
    lines = brief(tip)["lines"]
    assert "Astra using Gravity Well from A Main" in lines[0]["text"] and "4 of 5" in lines[0]["text"]
    assert lines[0]["rounds"] == ("own:1", "own:2")
    assert lines[-1]["rounds"] == tuple(ROUNDS)
    spot["throws"][2]["t"] = 11
    assert not signs.find(lineups, "attack", "Lean A", plans, for_tip=True)
    spot["throws"][2]["t"] = 2
    spot["place"] = None
    assert not signs.find(lineups, "attack", "Lean A", plans, for_tip=True)


def test_same_comparison_is_required_even_when_the_model_rephrases_it():
    tip = plan()
    tip["did"][0].update(same=True, beaten=6, worked=9)
    facts = facts_for(tip)
    text = facts[1].text.replace("In these rounds,", "In the sample,")
    assert "6 of 6 when beaten, 9 of 9, just as common when it worked" in text
    assert validate(text, ["beaten-1"], facts) is None
    assert validate(text.replace(", just as common", ""), ["beaten-1"], facts)
    assert validate("Try using recon because it worked.", ["practice-1"], facts)
    assert "just as common when it worked" in brief(tip)["lines"][1]["text"]


def test_position_drills_can_cover_two_distinct_sites():
    tip = plan() | {"plan": "Other shapes", "side": "defense"}
    tip["did"] = [dict(tip["did"][0], id=f"near-{site}-3") for site in "AB"]
    lines = brief(tip)["lines"]
    assert "Other shapes" not in lines[0]["text"]
    assert "near A" in lines[-2]["text"] and "near B" in lines[-1]["text"]


def test_without_wins_or_a_lineup():
    tip = plan() | {"worked": 0}
    tip["did"][0]["worked"] = 0
    lines = brief(tip)["lines"]
    assert "3 attackers toward A at 10 seconds" in lines[0]["text"]
    assert "no wins to compare" in lines[1]["text"]
    assert "0 of 0" not in lines[1]["text"]


def test_big_counts_keep_examples_and_limit_each_section():
    tip = plan()
    tip["did"] = [dict(tip["did"][0], id=key, rounds=[], examples=ROUNDS) for key in ["near-A-2", "near-A-3", "smoke-A", "operator"]]
    lines = brief(tip)["lines"]
    assert [line["kind"] for line in lines] == ["Spot it", "When it was beaten", "When it was beaten", "Watch", "Test in practice", "Test in practice"]
    assert all(list(line["rounds"]) == ROUNDS for line in lines)
    assert "smoke" in lines[-1]["text"]


def test_write_from_evidence_only_and_reuse_checked_lines(tmp_path, monkeypatch):
    sent = []
    tip = plan()

    def respond(request):
        sent.append(json.loads(request.content))
        lines = [
            {"text": "Rehearse planting the spike.", "facts": ["practice-1"]},
            {"text": "Try using recon near A in the first 20 seconds.", "facts": ["practice-1"]},
            {"text": "Rehearse using recon near A in the first 20 seconds.", "facts": ["practice-1"]},
        ]
        return httpx2.Response(200, json={"model": "reviewer", "choices": [
            {"message": {"content": json.dumps({"lines": lines})}, "finish_reason": "stop"},
        ]})

    settings = Settings(tmp_path, tmp_path / "grid", tmp_path / "out", SERVICE)
    writer = Writer(SERVICE, Store(settings.data), httpx2.MockTransport(respond))
    app = create_app(settings, writer=writer)
    monkeypatch.setattr(app.state.library, "is_ready", lambda game: game == "demo")
    monkeypatch.setattr(app.state.library, "beaten", lambda game: {"tips": [dict(tip)]})
    with TestClient(app, base_url=HERE, headers={"origin": HERE}) as client:
        def read():
            return client.get("/data/beaten/demo.json").json()["tips"][0]["brief"]

        original = read()
        url = f'/api/ai/tips/demo/{original["key"]}'
        assert client.post(url, headers={"origin": "https://elsewhere.example"}).status_code == 403
        assert not sent
        written = client.post(url).json()
        assert written == read()
        assert len(sent) == 1
        assert "game-a" not in json.dumps(sent) and "first kill" not in json.dumps(sent)
        assert "Test in practice" in sent[0]["messages"][0]["content"]
        assert len(written["lines"]) == len(original["lines"]) == 4
        assert written["lines"][-1]["model"] == "reviewer"
        assert written["lines"][-1]["text"].startswith("Try using recon")
        assert written["lines"][:-1] == original["lines"][:-1]
        writer.service = Off()
        off = read()
        assert not off["canWrite"] and off["lines"] == original["lines"]
        assert [line["rounds"] for line in off["lines"]] == [line["rounds"] for line in written["lines"]]
        writer.service = SERVICE
        tip["worked"] += 1
        assert read()["lines"][-1]["model"] is None
        assert client.post(url).status_code == 409
        assert len(sent) == 1
