import pytest

from cloudvision import catalog
from cloudvision.analysis import players
from cloudvision.importer.build import import_map
from cloudvision.sample import make
from cloudvision.store import Store, read_json

RED, BLUE = [f"r{n}" for n in range(1, 6)], [f"b{n}" for n in range(1, 6)]
TEAM_OF = dict.fromkeys(RED, "red") | dict.fromkeys(BLUE, "blue")


def round_of(*kills, revives=(), winner="red", decided=90.0, n=1, red="attack", who=TEAM_OF):
    """Kills are (time, killer, victim)."""
    def kind(a, b):
        return "self" if a == b else "team" if TEAM_OF[a] == TEAM_OF[b] else "enemy"

    return {
        "n": n, "decided": decided, "winner": winner, "positions": dict.fromkeys(who, ()),
        "teams": {"red": {"side": red}, "blue": {"side": "defense" if red == "attack" else "attack"}},
        "kills": [{"t": t, "killer": a, "victim": b, "kind": kind(a, b)} for t, a, b in kills],
        "revives": [{"t": t, "player": p, "by": by} for t, p, by in revives],
    }


def counted(*rounds, chances=None):
    match = {"id": "t1-1", "players": [{"id": p, "team": team} for p, team in TEAM_OF.items()], "rounds": list(rounds)}
    return {p["id"]: p for p in players.count(match, chances)["players"]}


# Opening duels


def test_the_opening_duel_is_the_first_kill_by_an_enemy():
    got = counted(round_of((3, "r5", "r5"), (4, "r1", "r2"), (9, "b1", "r1"), (12, "r3", "b1")))
    assert got["b1"]["openingWon"] == got["r1"]["openingLost"] == [{"n": 1, "t": 9}]
    assert sum(len(p["openingWon"]) + len(p["openingLost"]) for p in got.values()) == 2


def test_kills_after_the_round_was_decided_count_for_nothing():
    got = counted(round_of((31, "r1", "b1"), (33, "b2", "r1"), decided=30))
    assert all(not p["openingWon"] and not p["trades"] and not p["clutches"] for p in got.values())


# Trades


@pytest.mark.parametrize(("later", "trade"), [(34, True), (35.0, True), (35.001, False), (30, True)], ids=["4 s", "exactly 5 s", "1 ms too late", "same moment"])
def test_a_trade_within_5_seconds(later, trade):
    got = counted(round_of((30.0, "b1", "r1"), (later, "r2", "b1")))
    assert got["r2"]["trades"] == ([{"n": 1, "t": later}] if trade else [])


def test_5_seconds_are_not_lost_to_rounding():
    """Times are whole milliseconds, but 9.1 - 4.1 is a little less and 5.3 - 0.3 a little more or less than 5."""
    for ms in range(1, 60_000, 37):
        assert counted(round_of((ms / 1000, "b1", "r1"), ((ms + 5000) / 1000, "r2", "b1")))["r2"]["trades"]


def test_what_is_not_a_trade():
    assert not counted(round_of((30, "b1", "r1"), (32, "r2", "b2")))["r2"]["trades"], "another enemy"
    assert not counted(round_of((30, "b1", "r1"), (32, "r1", "b1")))["r1"]["trades"], "the dead player's own fire"
    assert not counted(round_of((30, "b1", "b2"), (32, "r2", "b1")))["r2"]["trades"], "b1 killed their own teammate"
    assert not counted(round_of((30, "r2", "b1"), (32, "b1", "r1")))["r2"]["trades"], "the teammate died later"


def test_one_kill_is_one_trade_even_for_two_teammates():
    got = counted(round_of((30, "b1", "r1"), (31, "b1", "r3"), (32, "r2", "b1")))
    assert got["r2"]["trades"] == [{"n": 1, "t": 32}]


# Clutches


def wipe(team, killer, start, leave=1):
    return [(start + n, killer, p) for n, p in enumerate(team[leave:])]


def test_a_clutch_opens_when_the_player_was_alone():
    rnd = round_of(*wipe(BLUE, "r1", 10, leave=2), *wipe(RED, "b1", 20), (40, "r1", "b1"), (50, "r1", "b2"))
    got = counted(rnd)
    assert got["r1"]["clutches"] == [{"n": 1, "t": 23, "against": 2, "won": True}]
    assert got["b2"]["clutches"] == [{"n": 1, "t": 40, "against": 1, "won": False}], "in the end both were alone"


def test_the_last_kill_of_a_round_makes_no_clutch():
    rnd = round_of(*wipe(RED, "b1", 10), *wipe(BLUE, "r1", 20, leave=0), decided=24)
    assert [c["against"] for c in counted(rnd)["r1"]["clutches"]] == [5]
    assert [c["against"] for c in counted(rnd)["b5"]["clutches"]] == [1], "alone for the last second"


def test_dying_at_the_same_moment():
    """The order of the recording decides. Nobody is alone against nobody."""
    both_last = round_of(*wipe(BLUE, "r1", 10), *wipe(RED, "b1", 20), (40, "r1", "b1"), (40, "b1", "r1"), decided=40)
    assert counted(both_last)["r1"]["clutches"] == [{"n": 1, "t": 23, "against": 1, "won": True}]


def test_a_revive_ends_a_clutch():
    got = counted(round_of(*wipe(RED, "b1", 20), revives=[(30, "r2", "r1")]))
    assert not got["r1"]["clutches"]
    got = counted(round_of(*wipe(RED, "b1", 20), (35, "b1", "r1"), revives=[(30, "r2", "r1")]))
    assert not got["r1"]["clutches"] and got["r2"]["clutches"] == [{"n": 1, "t": 35, "against": 5, "won": True}]


def test_a_player_who_revives_themselves_starts_again():
    got = counted(round_of(*wipe(RED, "b1", 20), (30, "b1", "r1"), (40, "r1", "b1"), revives=[(32, "r1", "r1")]))
    assert len(got["r1"]["clutches"]) == 1


# Round swing


def chances_of(*rounds, on=True):
    def steps(found):
        return [dict(zip(("t", "kind", "player", "victim", "before", "after"), s, strict=True)) for s in found]

    return {"on": on, "rounds": {str(n): {"steps": steps(found)} for n, found in enumerate(rounds, 1)}}


def test_swing_goes_to_who_did_it_and_from_who_died():
    chances = chances_of(
        [(10, "kill", "r1", "b1", 0.5, 0.7), (20, "plant", "r2", None, 0.7, 0.8), (30, "kill", "b2", "r1", 0.8, 0.5), (40, "defuse", "b2", None, 0.4, 0.0)],
        [(10, "kill", "r1", "b1", 0.5, 0.4)],
    )
    got = counted(round_of(), round_of(n=2, red="defense"), chances=chances)
    swing = {p: one["swing"] for p, one in got.items()}
    assert swing["r1"] == {"points": 0.0, "rounds": 2}, "+20 and -30 on attack, +10 on defense"
    assert swing["b1"] == {"points": -15.0, "rounds": 2} and swing["b2"] == {"points": 35.0, "rounds": 2}
    assert swing["r2"] == {"points": 5.0, "rounds": 2} and swing["r3"] == {"points": 0.0, "rounds": 2}


def test_only_the_killer_pays_for_a_teammate_and_nobody_gets_an_unnamed_plant():
    chances = chances_of([(10, "kill", "r1", "r2", 0.5, 0.4), (20, "kill", "r3", "r3", 0.4, 0.3), (30, "plant", None, None, 0.3, 0.5)])
    swing = {p: one["swing"]["points"] for p, one in counted(round_of(), chances=chances).items()}
    assert {p: points for p, points in swing.items() if points} == {"r1": -10.0, "r3": -10.0}


def test_a_substitute_counts_only_their_own_rounds():
    four = [p for p in TEAM_OF if p != "r5"]
    got = counted(round_of(), round_of(n=2, who=four), chances=chances_of([], []))
    assert got["r5"]["rounds"] == [1] and got["r5"]["swing"]["rounds"] == 1 and got["r1"]["rounds"] == [1, 2]


@pytest.mark.parametrize("chances", [None, {"on": False, "rounds": {}}])
def test_without_a_win_chance_the_other_numbers_stay(chances):
    got = counted(round_of((9, "r1", "b1")), chances=chances)
    assert got["r1"]["swing"] is None and got["r1"]["openingWon"]


# Made-up matches


def test_the_made_up_matches_have_trades_and_clutches(tmp_path):
    folder, out = tmp_path / "sample", Store(tmp_path / "out")
    game, series = make.play(make.fixtures()[1], folder)
    make.write_table(folder / "meta" / "games.csv", [game])
    make.write_table(folder / "val" / "series.csv", [series])
    [entry] = catalog.read((folder, True)).usable(made_up=True)
    import_map(entry, folder, out)
    match = read_json(out.game(entry.id))
    got = players.count(match, None)["players"]
    assert len(got) == 10 and any(p["trades"] for p in got)
    assert {c["won"] for p in got for c in p["clutches"]} == {True, False}
    assert sum(len(p["openingWon"]) for p in got) == sum(len(p["openingLost"]) for p in got) == len(match["rounds"])
