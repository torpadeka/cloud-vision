import pytest

from cloudvision.analysis import utility


def round_of(casts=(), damage=(), n=1, plant=None, decided=90.0, red="attack", who=("r1", "r2", "b1")):
    """Casts are (time, player, ability, x), and damage is (time, from, to, with, amount)."""
    return {
        "n": n, "decided": decided, "plant": plant and {"t": plant}, "positions": dict.fromkeys(who, ()),
        "teams": {"red": {"side": red}, "blue": {"side": "defense" if red == "attack" else "attack"}},
        "casts": [{"t": t, "player": p, "ability": a, "pos": None if x is None else [x, 0.0, 0.0]} for t, p, a, x in casts],
        "damage": [{"t": t, "from": a, "to": b, "with": w, "amount": amount} for t, a, b, w, amount in damage],
    }


def counted(*rounds, place=lambda x, y: "A Main" if x < 10 else "B Main"):
    players = [{"id": p, "team": team} for p, team in (("r1", "red"), ("r2", "red"), ("b1", "blue"))]
    return utility.count({"id": "t1-1", "players": players, "rounds": list(rounds)}, place)


def rows(*rounds, **more):
    return [(r["player"], r["side"], r["ability"], r["place"], r["part"], r["rounds"], r["of"]) for r in counted(*rounds, **more)["rows"]]


@pytest.mark.parametrize(("t", "plant", "part"), [
    (-0.001, None, "before"), (0.0, None, "early"), (19.999, None, "early"), (20.0, None, "later"), (80.0, None, "later"),
    (29.999, 30.0, "later"), (30.0, 30.0, "planted"), (15.0, 14.0, "planted"),
])
def test_parts_of_the_round(t, plant, part):
    assert utility.part_of(round_of(plant=plant), t) == part


def test_rounds_are_counted_out_of_the_players_own_rounds_on_that_side():
    screen = (-5, "r1", "toxic-screen", 1)
    got = counted(round_of([screen]), round_of([screen, (-4, "r1", "toxic-screen", 1)], n=2), round_of(n=3), round_of(n=4, who=("r2", "b1")), round_of([screen], n=5, red="defense"))
    first, second = got["rows"]
    assert (first["side"], first["rounds"], first["of"]) == ("attack", 2, 3), "two throws in one round are one round"
    assert first["throws"] == [{"n": 1, "t": -5}, {"n": 2, "t": -5}, {"n": 2, "t": -4}]
    assert (second["side"], second["rounds"], second["of"]) == ("defense", 1, 1)


def test_player_ability_place_and_part_are_never_mixed():
    got = rows(round_of([(-5, "r1", "haunt", 1), (-5, "r2", "haunt", 1), (-5, "r1", "prowler", 1), (-5, "r1", "haunt", 20), (5, "r1", "haunt", 1)]))
    assert len(got) == len(set(got)) == 5 and all(r[5] == 1 for r in got)


def test_the_most_used_comes_first():
    got = rows(round_of([(1, "r1", "haunt", 1), (1, "b1", "turret", 1)]), round_of([(1, "b1", "turret", 1)], n=2))
    assert [(r[2], r[5]) for r in got] == [("turret", 2), ("haunt", 1)]


def test_utility_after_the_round_was_decided_counts_for_nothing():
    found = counted(round_of([(31, "r1", "haunt", 1)], [(31, "r1", "b1", "snake-bite", 50)], decided=30))
    assert not found["rows"] and not any(d["amount"] for d in found["damage"])


def test_an_unknown_place_stays_unknown():
    assert rows(round_of([(1, "r1", "haunt", None)]))[0][3] is None
    found = counted(round_of([(1, "r1", "haunt", 1)]), place=None)
    assert found["rows"][0]["place"] is None and not found["hasPlaces"]


def test_damage_by_abilities_only():
    hits = [(5.0, "r1", "b1", "snake-bite", 40), (5.5, "r1", "b1", "snake-bite", 60), (6, "r1", "b1", "vandal", 160), (7, "r1", "b1", "unknown", 9), (8, "r1", "b1", "shock-bolt", 30)]
    found = counted(round_of(damage=hits), round_of(damage=[(9, "r1", "b1", "snake-bite", 10)], n=2))["damage"]
    assert found[0] == {"player": "r1", "amount": 140, "hits": [
        {"n": 1, "t": 5.0, "ability": "snake-bite", "amount": 100}, {"n": 1, "t": 8, "ability": "shock-bolt", "amount": 30}, {"n": 2, "t": 9, "ability": "snake-bite", "amount": 10},
    ]}
    assert [(d["player"], d["amount"]) for d in found[1:]] == [("r2", 0), ("b1", 0)]


def test_hurting_a_teammate_or_yourself_is_no_damage_dealt():
    assert not any(d["amount"] for d in counted(round_of(damage=[(5, "r1", "r2", "snake-bite", 40), (5, "r1", "r1", "snake-bite", 40)]))["damage"])
