import pytest

from cloudvision.analysis import operator

TEAM_OF = {"r1": "red", "r2": "red", "b1": "blue", "b2": "blue"}


def place(x, y):
    return "A Main" if x < 1000 else "B Main" if x < 2000 else None


def round_of(n=1, operators=(), kills=(), spots=None, red="attack", winner="red", decided=90.0, who=tuple(TEAM_OF)):
    """Kills are (time, killer, victim, with, the killer's x)."""
    return {
        "n": n, "decided": decided, "winner": winner, "revives": [],
        "teams": {"red": {"side": red}, "blue": {"side": "defense" if red == "attack" else "attack"}},
        "gear": {p: {"items": ["classic", "operator"] if p in operators else ["vandal", "classic"]} for p in who},
        "positions": {p: [(-5.0, (spots or {}).get(p, 500.0), 0.0)] for p in who},
        "kills": [
            {"t": t, "killer": a, "victim": b, "with": w, "kind": "enemy" if TEAM_OF[a] != TEAM_OF[b] else "team", "killerPos": None if x is None else [x, 0.0]}
            for t, a, b, w, x in kills
        ],
    }


def profile(*rounds, place=place):
    match = {"id": "t1-1", "teams": [{"id": "red"}, {"id": "blue"}], "players": [{"id": p, "team": t} for p, t in TEAM_OF.items()], "rounds": list(rounds)}
    found = operator.profile(match, place)
    return {(s["team"], s["side"]): s for s in found["sides"]} | {"hasPlaces": found["hasPlaces"]}


def test_who_held_it_in_how_many_rounds_and_how_they_ended():
    got = profile(round_of(1, ["r1"]), round_of(2, ["r1"], winner="blue"), round_of(3, ["r2"]), round_of(4), round_of(5, ["r1"], red="defense"))
    red = got["red", "attack"]
    assert red["rounds"] == 4 and red["holders"] == [{"player": "r1", "rounds": [1, 2], "won": [1]}, {"player": "r2", "rounds": [3], "won": [3]}]
    assert got["red", "defense"]["holders"] == [{"player": "r1", "rounds": [5], "won": [5]}]


def test_a_team_that_never_had_one():
    blue = profile(round_of(1, ["r1"]))["blue", "defense"]
    assert blue["rounds"] == 1 and not any(blue[k] for k in ("holders", "early", "kills", "won", "lost"))


def test_spots_at_10_seconds_are_grouped_by_place():
    got = profile(*(round_of(n, ["r1"], spots={"r1": x}) for n, x in enumerate((100.0, 300.0, 900.0, 1500.0), 1)))["red", "attack"]["early"]
    assert [(s["place"], s["rounds"], s["pos"]) for s in got] == [("A Main", 3, [300, 0]), ("B Main", 1, [1500, 0])]
    assert got[0]["times"] == [{"n": n, "t": 10.0} for n in (1, 2, 3)]


def test_places_without_a_name_are_not_thrown_together():
    got = profile(*(round_of(n, ["r1"], spots={"r1": x}) for n, x in enumerate((2100.0, 2400.0, 9000.0), 1)))["red", "attack"]["early"]
    assert [(s["place"], s["rounds"]) for s in got] == [(None, 2), (None, 1)]
    assert profile(round_of(1, ["r1"]), place=None)["red", "attack"]["early"][0]["place"] is None


def test_kills_with_it_also_after_picking_one_up():
    kills = [(5, "r1", "b1", "operator", 500.0), (8, "r1", "b2", "sheriff", 500.0)]
    got = profile(round_of(1, ["r1"], kills), round_of(2, [], [(5, "r2", "b1", "operator", 1500.0), (6, "r2", "b2", "operator", 1500.0)]))["red", "attack"]
    assert [(s["player"], s["rounds"], [t["t"] for t in s["times"]]) for s in got["kills"]] == [("r1", 1, [5]), ("r2", 1, [5, 6])]
    assert [h["player"] for h in got["holders"]] == ["r1"], "only who started the round with it"


def test_kills_after_the_round_was_decided_count_for_nothing():
    got = profile(round_of(1, ["r1"], [(31, "r1", "b1", "operator", 500.0)], decided=30))["red", "attack"]
    assert not got["kills"] and not got["won"]


@pytest.mark.parametrize(("operators", "red", "blue"), [
    (["r1"], ("won", 1), ("won", 0)), (["b1"], ("won", 0), ("lost", 1)), (["r1", "b1"], ("won", 1), ("lost", 1)), (["r2", "b2"], ("won", 0), ("lost", 0)),
])
def test_opening_duels_of_the_operator_player(operators, red, blue):
    kills = [(5, "r1", "b1", "operator", 1500.0), (6, "b2", "r1", "vandal", 100.0)]
    got = profile(round_of(1, operators, kills))
    assert len(got["red", "attack"][red[0]]) == red[1] and len(got["blue", "defense"][blue[0]]) == blue[1]
    assert not got["red", "attack"]["lost"], "only the first kill is the opening duel"


def test_a_lost_duel_says_who_from_where_and_with_what():
    lost = profile(round_of(1, ["r1"], [(5, "b1", "r1", "vandal", 1500.0)]), round_of(2, ["r1"], [(7, "b2", "r1", None, None)]))["red", "attack"]["lost"]
    assert lost == [
        {"n": 1, "t": 5, "killer": "b1", "victim": "r1", "with": "vandal", "place": "B Main"},
        {"n": 2, "t": 7, "killer": "b2", "victim": "r1", "with": None, "place": None},
    ]


def test_two_operators_in_one_team():
    got = profile(round_of(1, ["r1", "r2"]))["red", "attack"]
    assert [h["player"] for h in got["holders"]] == ["r1", "r2"] and [s["rounds"] for s in got["early"]] == [1, 1]
