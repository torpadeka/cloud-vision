import json
from dataclasses import replace
from types import SimpleNamespace

import numpy as np
import pytest
from fastapi.testclient import TestClient

from cloudvision import catalog, demo, site_files
from cloudvision.ai import player_plan
from cloudvision.ai.service import Off
from cloudvision.ai.writer import Writer
from cloudvision.importer.build import FORMAT, import_map
from cloudvision.server.app import create_app
from cloudvision.settings import Settings
from cloudvision.store import Store, read_json, write_json

from .feed import Feed, save, table
from .test_ai import OTHER, Fake, leak, reply
from .test_plans import ALL_A, ASCENT, HAVEN, LOTUS, SPOT, TWO_THREE
from .test_playbook import ALL_B, game, one, place, swapped


def cast(t, player="r0", x=500.0, ability="poison-cloud"):
    return {"id": "c1", "t": t, "player": player, "ability": ability, "slot": "ABILITY_1", "pos": [x, 0.0, 0.0], "view": [1.0, 0.0, 0.0], "precision": "exact"}


def toxic():
    return cast(-16.0, "r1", 1500.0, "toxic-screen")


def op(*players):
    return {p: {"items": ["operator"]} for p in players}


def red_defends(**more):
    return swapped(*one(ALL_A, TWO_THREE, **more))


def usual_games():
    """Red attacks in 7 gun rounds and defends in 3."""
    return [
        game(
            1,
            one(plant="A", gear=op("r0"), casts=[cast(-3.0), toxic()]),
            one(plant="A", gear=op("r0"), casts=[cast(-3.0)]),
            one(plant="B", casts=[cast(-3.0)]),
            one(ALL_B, casts=[cast(-3.0), toxic()]),
            red_defends(),
            r0="mosswire", r1="edith",
        ),
        game(
            2,
            one(plant="A", gear=op("r0"), casts=[cast(-3.0), toxic()]),
            one(casts=[cast(12.0)]),
            one(ALL_B, plant="B"),
            red_defends(),
            red_defends(),
            r0="mosswire", r1="edith",
        ),
    ]


def game_map(areas=ASCENT, place=place, plans=True):
    check = {"usePlans": plans, "areaRounds": 200, "areaHit": 0.5, "areaBase": 0.45}
    return SimpleNamespace(areas=areas, check=check, place=place)


def lines(matches, areas=ASCENT, place=place, plans=True):
    return player_plan.of_team(list(matches), "red", "Northwind", areas.map, game_map(areas, place, plans))


def said(plan, side="attack"):
    return [(f.label, f.text) for f in plan.sides[side]]


SIGN = (
    "When mosswire (Viper) used Poison Cloud from Left, usually 3 s before the barriers dropped, the team had 4 or 5 players toward A at 10 seconds"
    " in 5 of 6 gun rounds. In 1 of those 6 rounds the lineup came after 10 seconds, too late to be a sign."
)
ATTACK = [
    ("Most used plan", "Northwind had 4 or 5 players toward A at 10 seconds in 5 of 7 gun rounds."),
    ("Spot it", SIGN),
    ("Plants", "They planted on A in 3 and on B in 2 of 7 gun rounds."),
    ("Operator", "mosswire started with an Operator in 3 of 7 rounds. At 10 seconds they were in Left in 3 of them."),
    ("Repeated lineup", "edith (Viper) used Toxic Screen from the same spot in Right, usually 16 s before the barriers dropped, in 3 of 7 rounds."),
]
DEFENSE = [("Most used plan", "Northwind had 2 players near A and 3 near B at 10 seconds in 3 of 3 gun rounds.")]


def test_the_lines_of_both_sides():
    plan = lines(usual_games())
    assert said(plan) == ATTACK
    assert said(plan, "defense") == DEFENSE
    page = plan.for_page()
    assert (page["format"], page["team"], page["name"], page["games"]) == (1, "red", "Northwind", [{"id": "g1-1"}, {"id": "g2-1"}])
    assert [(line["rounds"], line["t"], line["model"]) for line in page["sides"]["attack"]] == [
        (["g1-1:1", "g1-1:2", "g1-1:3", "g2-1:1", "g2-1:2"], 10.0, None),
        (["g1-1:1", "g1-1:2", "g1-1:3", "g2-1:1", "g2-1:2"], -3.0, None),
        (["g1-1:1", "g1-1:2", "g2-1:1", "g1-1:3", "g2-1:3"], 10.0, None),
        (["g1-1:1", "g1-1:2", "g2-1:1"], 10.0, None),
        (["g1-1:1", "g1-1:4", "g2-1:1"], -16.0, None),
    ]
    assert lines(usual_games()[::-1]) == plan


def test_every_line_of_the_code_passes_the_checks_of_an_ai_line():
    for facts in lines(usual_games()).sides.values():
        assert [player_plan.validate(f.text, (f.id,), facts) for f in facts] == [None] * len(facts)


LEAN_A, SPREAD = (5, 5, 5, 15, 15), (5, 5, 15, 15, 10)


def test_the_two_most_used_plans_in_at_least_three_rounds():
    plan = lines([game(1, *[one()] * 4, *[one(ALL_B)] * 3), game(2, *[one(LEAN_A)] * 3, one(SPREAD), one(SPREAD))])
    assert said(plan)[:2] == [
        ("Most used plan", "Northwind had 4 or 5 players toward A at 10 seconds in 4 of 12 gun rounds."),
        ("Also used", "Northwind had 4 or 5 players toward B at 10 seconds in 3 of 12 gun rounds."),
    ]
    assert len(said(plan)) == 2, "neither the third plan with 3 rounds nor the one with 2"


def test_an_operator_needs_three_rounds_and_lineups_come_most_rounds_first():
    # Four spots of one ability, used in 6, 5, 4 and 3 rounds.
    rounds = [one(gear=op("r0") if n < 2 else {}, casts=[cast(-3.0, x=500.0 + 300 * spot) for spot, most in enumerate((6, 5, 4, 3)) if n < most]) for n in range(6)]
    found = lines([game(1, *rounds[::2]), game(2, *rounds[1::2])], plans=False)
    assert [(f.label, f.text.split()[-4]) for f in found.sides["attack"]] == [("Repeated lineup", "6"), ("Repeated lineup", "5"), ("Repeated lineup", "4")]


def test_at_most_six_lines():
    # Two plans, each with a sign, then plants and the Operator. The third lineup is cut.
    a = [one(plant="A", gear=op("r0"), casts=[cast(-3.0), cast(-20.0, x=100.0)])] * 2
    b = [one(ALL_B, casts=[cast(-3.0, x=1500.0), cast(-20.0, x=100.0)])] * 2
    found = lines([game(1, *a, *b), game(2, *a, *b)])
    assert [f.label for f in found.sides["attack"]] == ["Most used plan", "Also used", "Spot it", "Spot it", "Plants", "Operator"]


def test_a_spot_that_is_a_sign_is_not_repeated():
    assert "Poison Cloud" not in " ".join(text for label, text in said(lines(usual_games())) if label == "Repeated lineup")


# Attackers halfway between the sites of the two-site map belong to neither.
OPEN = replace(ASCENT, attack=np.where(np.arange(len(ASCENT.attack))[:, None] == 20, -1, ASCENT.attack))


def haven_defense(spots):
    attack, defense, more = swapped(*one())
    return attack, defense, more | {"positions": {f"r{i}": [(-5.0, *SPOT[a])] for i, a in enumerate(spots)}}


def four_rounds(areas, side, spots):
    """Four gun rounds in two games, with the side standing like this. On Haven, a letter is a player's area, see test_plans."""
    def stood():
        if side == "attack":
            return one(spots) if areas is not HAVEN else one(positions={f"r{i}": [(-5.0, *SPOT[a])] for i, a in enumerate(spots)})
        if areas is not HAVEN:
            return swapped(*one(ALL_A, spots))
        return haven_defense(spots)

    return lines([game(1, stood(), stood()), game(2, stood(), stood())], areas)


@pytest.mark.parametrize(("areas", "side", "spots", "what"), [
    (HAVEN, "attack", "CCCCA", "4 or 5 players toward C"),
    (HAVEN, "attack", "CCCAA", "3 players toward C"),
    (HAVEN, "attack", "BBBCA", "fewer than 3 players toward A or C"),
    (HAVEN, "defense", "AABCC", "2 players near A, 1 near B and 2 near C"),
    (HAVEN, "defense", ["A", "A", "C", "C", "Mid"], "2 players near A, 2 near C and 1 elsewhere"),
    (HAVEN, "defense", "AAACC", "3 players near A and 2 near C"),
    (HAVEN, "defense", "AACCC", "2 players near A and 3 near C"),
    (OPEN, "attack", SPREAD, "fewer than 3 players toward A or B"),
    (LOTUS, "attack", (5, 5, 15, 15, 25), "fewer than 3 players toward A, B or C"),
    (ASCENT, "defense", (5, 5, 15, 10, 10), "2 players near A, 1 near B and 2 between the sites"),
    (ASCENT, "defense", ALL_A, "5 players near A"),
    (ASCENT, "defense", (5, 15, 15, 15, 15), "1 player near A and 4 near B"),
    (ASCENT, "defense", (15, 15, 15, 15, 10), "4 players near B and 1 between the sites"),
    (LOTUS, "defense", (5, 15, 15, 25, 25), "1 player near A, 2 near B and 2 near C"),
])
def test_a_plan_is_told_by_where_the_players_were(areas, side, spots, what):
    assert said(four_rounds(areas, side, spots), side)[0] == ("Most used plan", f"Northwind had {what} at 10 seconds in 4 of 4 gun rounds.")


def test_a_shape_without_words_is_left_out():
    assert said(four_rounds(HAVEN, "defense", "BBBAC"), "defense") == []


def test_haven_skipping_the_largest_group_does_not_promote_the_next_plan():
    other = [haven_defense("BBBAC") for _ in range(5)]
    balanced = [haven_defense("AABCC") for _ in range(3)]
    plan = lines([game(1, *other), game(2, *balanced)], HAVEN)
    assert said(plan, "defense") == [
        ("Plan used", "Northwind had 2 players near A, 1 near B and 2 near C at 10 seconds in 3 of 8 gun rounds.")
    ]


def test_plants_without_a_position_come_last():
    nowhere = one()
    nowhere[2]["plant"] = {"t": 30.0, "player": None, "pos": None}
    found = lines([game(1, nowhere, nowhere, one(plant="B")), game(2, one())])
    assert ("Plants", "They planted on B in 1 and on an unknown site in 2 of 4 gun rounds.") in said(found)


@pytest.mark.parametrize("without", [{"plans": False}, {"areas": LOTUS, "plans": False}])
def test_without_plans_the_operator_and_the_lineups_stay(without):
    found = lines(usual_games(), **without)
    assert [f.label for f in found.sides["attack"]] == ["Operator", "Repeated lineup", "Repeated lineup"]
    assert found.sides["defense"] == []


@pytest.mark.parametrize(("name", "spoken"), [(None, "from the same spot,"), ("near B", "from the same spot near B,")])
def test_places_without_a_name(name, spoken):
    found = lines(usual_games(), place=lambda x, y: name)
    operator, lineup = (next(f.text for f in found.sides["attack"] if f.label == label) for label in ("Operator", "Repeated lineup"))
    assert spoken in lineup
    assert operator.endswith("At 10 seconds they were near B in 3 of them." if name else "in 3 of 7 rounds.")


def test_kayo_and_a_lineup_during_the_round():
    matches = [game(n, one(casts=[cast(20.0, ability="zero-point")]), one(casts=[cast(20.0, ability="zero-point")])) for n in (1, 2)]
    for match in matches:
        match["players"] = [p | {"agent": "kay/o"} for p in match["players"]]
    assert said(lines(matches, plans=False)) == [
        ("Repeated lineup", "r0 (KAY/O) used ZERO/point from the same spot in Left, usually 20 s into the round, in 4 of 4 rounds."),
    ]


# The server. Three made-up matches of the same teams, of which the first two have the rounds above.

HOST = "http://127.0.0.1:8710"
OWN = {"origin": HOST}
NAME = "demo-t1_demo-1-1_demo-2-1"


@pytest.fixture
def settings(tmp_path, monkeypatch):
    found = Settings(project=tmp_path / "project", grid=tmp_path / "grid", data=tmp_path / "data", ai=OTHER)
    rows, index = [], []
    for n in (1, 2, 3):
        feed = Feed(series=f"demo-{n}", game_id=f"game-{n}")
        feed.round(0, 1)
        feed.finish(80)
        [made] = save(found.samples, feed)
        rows.append({
            "title": "val", "series_id": f"demo-{n}", "game_id": made.game_id, "game_number": 1, "map": "foundry", "started_at": f"2026-01-0{n}T12:00:00Z",
            "finished": "True", "team1_id": "demo-t1", "team1_name": "Foxes", "team1_score": 1, "team2_id": "demo-t2", "team2_name": "Anvil", "team2_score": 0,
            "session": "1", "session_valid": "True",
        })
        index.append({"series_id": f"demo-{n}", "event": "Cup", "stage": "", "scheduled_start": "2026-01-02", "teams": "Foxes vs Anvil"})
    table(found.samples / "meta" / "games.csv", rows)
    table(found.samples / "val" / "series.csv", index)
    store = Store(found.data)
    for made in catalog.read((found.samples, True)).usable(made_up=True):
        import_map(made, found.samples, store, lambda part: None)
    for n, match in enumerate([*usual_games(), game(3, one())], 1):
        text = json.dumps({"format": FORMAT} | match | {"madeUp": True}).replace(f"g{n}-1", f"demo-{n}-1").replace('"red"', '"demo-t1"').replace('"blue"', '"demo-t2"')
        store.game(f"demo-{n}-1").write_text(json.dumps(json.loads(text), separators=(",", ":")), encoding="utf-8")
    found.web.mkdir(parents=True)
    (found.web / "index.html").write_text("<title>CloudVision</title>")
    monkeypatch.setattr("cloudvision.library.load_map", lambda store, name: game_map())
    return found


def client(settings, fake=None):
    store = Store(settings.data)
    return TestClient(create_app(settings, writer=Writer(settings.ai, store, (fake or Fake()).transport)), base_url=HOST, headers=OWN)


def test_the_server_and_the_demo_say_the_same(settings, monkeypatch):
    # The other files of the demo need far more of a match than these rounds have.
    monkeypatch.setattr(demo, "COUNTED", ())
    demo.save(settings)
    site = demo.folder_of(settings)
    folder = site / "data" / "player-plans"
    assert len(list(folder.iterdir())) == 8, "two teams, each with four choices of games"
    with client(settings) as server:
        for file in folder.iterdir():
            assert server.get(f"/data/player-plans/{file.name}").json() == read_json(file)
        page = server.get(f"/data/player-plans/{NAME}.json").json()
        assert [line["text"] for line in page["sides"]["attack"]] == [text.replace("Northwind", "Foxes") for _, text in ATTACK]
    assert site_files.check(site) == []

    real = read_json(folder / f"{NAME}.json") | {"team": "52324"}
    write_json(folder / "52324_demo-1-1_demo-2-1.json", real)
    assert [p.path for p in site_files.check(site)] == ["data/player-plans/52324_demo-1-1_demo-2-1.json"]


@pytest.mark.parametrize("name", ["demo-t1", "demo-t1_demo-1-1", "demo-t9_demo-1-1_demo-2-1", "demo-t1_demo-1-1_demo-9-1", "demo-t1_..%2F_demo-1-1"])
def test_what_cant_be_counted_is_not_found(settings, name):
    with client(settings) as server:
        assert server.get(f"/data/player-plans/{name}.json").status_code == 404
        assert server.get(f"/api/ai/player-plans/{name}").status_code == 404
        assert server.post(f"/api/ai/player-plans/{name}/attack").status_code in (404, 405)


def test_an_unknown_side_is_not_found(settings):
    with client(settings) as server:
        assert server.post(f"/api/ai/player-plans/{NAME}/middle").status_code == 404
        for path in ("demo-t1/foundry/middle", "demo-t9/foundry/attack", "demo-t1/abyss/attack", "demo-t1/..%2F..%2Fx/attack"):
            assert server.get(f"/api/our-plans/{path}").status_code == 404, path
            assert server.put(f"/api/our-plans/{path}", json={"text": "x"}).status_code in (404, 405), path
    assert not (settings.data / "our-plans").exists()


PLAN = "Northwind had 4 or 5 players toward A at 10 seconds in 5 of 7 gun rounds.".replace("Northwind", "Foxes")
BETTER = "Foxes had 4 or 5 players toward A at 10 seconds in 5 of 7 gun rounds, and they had it."
PLANTS = "They planted on A in 3 and on B in 2 of 7 gun rounds."
URL = f"/api/ai/player-plans/{NAME}"


def answer(*found, **more):
    return reply([(text, [fact]) if isinstance(fact, str) else (text, fact) for text, fact in found], **more)


def test_a_draft_is_a_draft_until_the_coach_accepts_it(settings):
    fake = Fake(answer((BETTER, "attack-1"), ("A second line of the same fact: " + PLAN, "attack-1")), answer((PLANTS.replace("They", "In 7 of 7 gun rounds they"), "attack-3"), (PLAN, "attack-1")))
    with client(settings, fake) as server:
        assert server.get(URL).json() == {"on": True, "problem": None, "drafts": {"attack": None, "defense": None}}
        assert not fake.requests
        draft = server.post(f"{URL}/attack").json()
        assert draft["problem"] is None
        draft = draft["draft"]
        assert draft["accepted"] is False
        assert [(line["text"], line["model"]) for line in draft["lines"]][:2] == [(BETTER, "served-model"), (SIGN, None)]
        assert len(draft["lines"]) == 5 and draft["lines"][0]["facts"] == ["attack-1"] and draft["lines"][0]["label"] == "Most used plan"
        assert server.get(URL).json()["drafts"] == {"attack": draft, "defense": None}

        stale = server.put(f"{URL}/attack/{'0' * 64}")
        assert stale.status_code == 409 and stale.json()["problem"]
        assert server.put(f"{URL}/attack/{draft['key']}").json() == {"draft": draft | {"accepted": True}}
        assert server.get(URL).json()["drafts"]["attack"]["accepted"] is True

        newer = server.post(f"{URL}/attack").json()["draft"]
        assert newer["accepted"] is False and newer["key"] != draft["key"]
        assert server.put(f"{URL}/attack/{draft['key']}").status_code == 409

        assert server.delete(f"{URL}/attack").json() == {"draft": None}
        assert server.get(URL).json()["drafts"]["attack"] is None
        assert server.put(f"{URL}/attack/{newer['key']}").status_code == 409
    sent = json.loads(fake.bodies[0]["messages"][1]["content"])
    assert [f["id"] for f in sent] == [f"attack-{n}" for n in range(1, 6)]
    assert "one line for each fact" in fake.bodies[0]["messages"][0]["content"]


def test_a_failed_write_keeps_the_accepted_draft(settings):
    fake = Fake(answer((BETTER, "attack-1")), leak(500))
    with client(settings, fake) as server:
        key = server.post(f"{URL}/attack").json()["draft"]["key"]
        server.put(f"{URL}/attack/{key}")
        failed = server.post(f"{URL}/attack").json()
    assert "failed" in failed["problem"] and (failed["draft"]["key"], failed["draft"]["accepted"]) == (key, True)


def test_a_cut_off_answer_leaves_the_lines_of_the_code(settings):
    with client(settings, Fake(answer((BETTER, "attack-1"), finish="length"))) as server:
        found = server.post(f"{URL}/attack").json()
        assert found["draft"] is None and "fixed shape" in found["problem"]
        assert server.get(f"/data/player-plans/{NAME}.json").json()["sides"]["attack"][0]["text"] == PLAN


BAD = {
    "invented number": (PLAN.replace("5 of 7", "6 of 7"), "attack-1"),
    "swapped numbers": (PLANTS.replace("on A in 3 and on B in 2", "on A in 2 and on B in 3"), "attack-3"),
    "swapped sites": (PLANTS.replace("on A in 3 and on B in 2", "on B in 3 and on A in 2"), "attack-3"),
    "swapped within a line": (PLAN.replace("10 seconds in 5 of 7", "5 seconds in 10 of 7"), "attack-1"),
    "two facts": (PLAN, ["attack-1", "attack-3"]),
    "no count": ("Foxes had 4 or 5 players toward A at 10 seconds.", "attack-1"),
    "no warning": (SIGN.split(" In 1 of those")[0], "attack-2"),
    "too long": (PLAN + " they had it" * 20, "attack-1"),
}


@pytest.mark.parametrize("bad", BAD.values(), ids=BAD)
def test_a_bad_line_is_removed_and_the_code_line_kept(settings, bad):
    good = (PLANTS.replace("They", "In it they"), "attack-3") if "attack-3" not in bad[1] else (BETTER, "attack-1")
    with client(settings, Fake(answer(bad, good))) as server:
        draft = server.post(f"{URL}/attack").json()["draft"]
    assert [line["facts"][0] for line in draft["lines"] if line["model"]] == [good[1]]
    assert [line["text"] for line in draft["lines"] if not line["model"]] == [
        text.replace("Northwind", "Foxes") for n, (_, text) in enumerate(ATTACK, 1) if f"attack-{n}" != good[1]
    ]


def test_no_ai_line_means_no_draft(settings):
    with client(settings, Fake(answer((BAD["invented number"])))) as server:
        found = server.post(f"{URL}/attack").json()
    assert found["draft"] is None and "removed every line" in found["problem"]


def test_ai_off_means_no_drafts(settings):
    fake = Fake(answer((BETTER, "attack-1")))
    with client(settings, fake) as server:
        server.post(f"{URL}/attack")
    with client(replace(settings, ai=Off()), fake) as server:
        assert server.get(URL).json() == {"on": False, "problem": None, "drafts": {"attack": None, "defense": None}}
        assert server.post(f"{URL}/attack").json() == {"draft": None, "problem": "AI text is off."}
        assert server.get(f"/data/player-plans/{NAME}.json").status_code == 200
    assert len(fake.requests) == 1


OURS = "  Hold B with three.\r\n\tmosswire \U0001f525 watches Left. Secret call: pineapple. \n\n"
TEXT = "/api/our-plans/demo-t1/foundry/attack"


def test_the_coach_keeps_their_own_text_and_no_ai_reads_it(settings):
    fake = Fake(answer((BETTER, "attack-1")))
    with client(settings, fake) as server:
        assert server.get(TEXT).json() == {"text": ""}
        assert server.put(TEXT, json={"text": OURS}).json() == {"text": OURS}
        server.put("/api/our-plans/demo-t1/foundry/defense", json={"text": "Other side."})
        assert server.post(f"{URL}/attack").json()["draft"]
        other = server.post("/api/ai/player-plans/demo-t1_demo-2-1_demo-3-1/attack").json()
        server.delete(f"{URL}/attack")
        assert server.get(TEXT).json() == {"text": OURS}
        assert server.get("/api/our-plans/demo-t1/foundry/defense").json() == {"text": "Other side."}
        assert server.get("/api/our-plans/demo-t2/foundry/attack").json() == {"text": ""}
    assert other and len(fake.requests) >= 2
    assert not any("pineapple" in r.content.decode() or "Other side" in r.content.decode() for r in fake.requests)


def test_only_the_apps_own_page_saves_a_text(settings):
    with client(settings) as server:
        for origin in ("https://evil.example", ""):
            assert server.put(TEXT, json={"text": "x"}, headers={"origin": origin}).status_code == 403
        assert server.put(TEXT, json={"text": "a" * 1001}).status_code == 422
        assert server.put(TEXT, json={"text": "a" * 1000}).status_code == 200


@pytest.mark.parametrize("damage", [b"{", b"[]", b'{"text": 1}', b""], ids=["half", "list", "number", "empty file"])
def test_a_damaged_text_never_looks_empty(settings, damage):
    with client(settings) as server:
        server.put(TEXT, json={"text": OURS})
        Store(settings.data).our_plan("demo-t1", "foundry", "attack").write_bytes(damage)
        found = server.get(TEXT)
    assert found.status_code == 500 and "could not be read" in found.json()["problem"]
