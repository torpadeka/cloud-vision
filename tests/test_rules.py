import random
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from types import SimpleNamespace

import numpy as np
import pytest

from cloudvision import cli
from cloudvision import library as libraries
from cloudvision.analysis import beaten, rules
from cloudvision.catalog import Game
from cloudvision.library import Library
from cloudvision.store import Store, write_json

from .test_beaten import seen
from .test_lineups import settings as two_games  # noqa: F401  (a fixture)
from .test_plans import ASCENT

SITES = {"ascent": ["A", "B"], "pearl": ["A", "B"]}


def play(lost, games=120, side="attack", maps=("ascent", "pearl")):
    """`lost` says how likely a round is beaten, from the map, whether recon was used, the money and whether it is a newer game."""
    luck = random.Random(3)
    groups, dates = [], {}
    for map_file in maps:
        for n in range(games):
            series = f"{map_file}{n:03}"
            dates[series] = f"2026-{1 + n // 28:02}-{1 + n % 28:02}"
            rounds = []
            for number in range(20):
                richer = luck.choice([-6000, -3000, 0, 3000, 6000])
                # The richer team has more of everything.
                recon = luck.random() < 0.5 + richer / 20_000
                beat = luck.random() < lost(map_file, recon, richer, n >= games / 2)
                did = {("recon", "A")} if recon else set()
                rounds.append(replace(seen(won=not beat, side=side, plan="Lean A" if side == "attack" else "2-3", did=did), id=f"{series}-1:{number}", game=f"{series}-1", richer=richer))
            groups.append((map_file, series, rounds))
    return groups, dates


def judged(lost, **more):
    groups, dates = play(lost, **more)
    side = more.get("side", "attack")
    return {one["id"]: one for one in rules.judge(rules.rows(groups, dates, SITES, side))["actions"]}


@pytest.fixture(autouse=True)
def few_shuffles(monkeypatch):
    monkeypatch.setattr(rules, "SHUFFLES", 3)


# What passes


@pytest.mark.parametrize("side", ["attack", "defense"])
def test_what_helps_on_every_map_passes(side):
    found = judged(lambda m, recon, richer, newer: 0.6 if recon else 0.4, side=side)
    assert found["recon"]["passed"] and found["recon"]["holdsOn"] == ["ascent", "pearl"]
    assert [a for a, one in found.items() if one["passed"]] == ["recon"]
    assert found["recon"]["all"]["newer"] == pytest.approx(0.2, abs=0.05)


@pytest.mark.parametrize("lost", [
    lambda m, recon, richer, newer: 0.5,
    lambda m, recon, richer, newer: 0.35 if recon else 0.65,
    lambda m, recon, richer, newer: 0.65 if recon and newer else 0.4 if recon else 0.5,
    lambda m, recon, richer, newer: 0.65 if recon and not newer else 0.5,
], ids=["nothing", "it hurts", "only in newer games", "only in older games"])
def test_what_does_not_help_in_both_halves_fails(lost):
    assert not judged(lost)["recon"]["passed"]


def test_what_only_the_richer_team_has_fails():
    one = judged(lambda m, recon, richer, newer: 0.5 + richer / 15_000)["recon"]
    assert one["all"]["passed"], "it looks like a rule"
    assert abs(one["likeMoney"]["newer"]) < 0.05 and not one["passed"]


def test_an_easier_map_is_no_proof():
    """Recon is used more on the map that is easier to defend, and helps on neither."""
    groups, dates = play(lambda m, recon, richer, newer: 0.7 if m == "ascent" else 0.3)
    groups = [(m, s, [one for n, one in enumerate(rounds) if bool(one.did) == (m == "ascent") or n % 4 == 0]) for m, s, rounds in groups]
    table = rules.rows(groups, dates, SITES, "attack")
    recon = table.actions.index("recon")
    used = table.did[:, recon]
    assert table.beaten[used].mean() - table.beaten[~used].mean() > 0.15
    assert abs(rules.difference(table, table.beaten, np.ones(len(used), bool))[0][recon]) < 0.05


def test_rounds_of_the_same_series_are_not_separate_proof():
    groups, dates = play(lambda m, recon, richer, newer: 0.6 if recon else 0.4, games=40)
    table = rules.rows(groups, dates, SITES, "attack")
    every = np.ones(len(table.beaten), bool)
    recon = table.actions.index("recon")
    error = rules.difference(table, table.beaten, every)[1][recon]
    # Every round four times, in the same series, tells nothing new.
    again = rules.rows([(m, s, rounds * 4) for m, s, rounds in groups], dates, SITES, "attack")
    assert rules.difference(again, again.beaten, np.ones(len(again.beaten), bool))[1][recon] == pytest.approx(error)


def test_a_rule_holds_only_on_maps_where_it_points_the_same_way():
    one = judged(lambda m, recon, richer, newer: (0.75 if recon else 0.35) if m == "ascent" else (0.45 if recon else 0.5))["recon"]
    assert one["passed"] and one["holdsOn"] == ["ascent"]


@pytest.mark.parametrize(("used", "rest", "holds"), [((60, 100), (50, 100), True), ((60, 99), (50, 100), False), ((60, 100), (50, 99), False), ((50, 100), (50, 100), False)])
def test_a_map_needs_enough_rounds(used, rest, holds):
    assert rules.holds({"with": used, "without": rest}) is holds


def test_the_proof_counts_everything_that_was_tested():
    assert rules.TESTED == 21 and rules.STRICT == pytest.approx(3.04, abs=0.01) and rules.RANGE == pytest.approx(1.96, abs=0.01)
    close = rules.Halves(np.array([0.01, 0.01]), np.array([0.25, 0.35]), np.array([0.1, 0.1]))
    assert close.passed.tolist() == [False, True]


# Which rounds count


@pytest.mark.parametrize("change", [{"buy": "low"}, {"enemy_buy": "low"}, {"even": False}, {"plan": "Spread out"}, {"side": "defense"}])
def test_rounds_that_would_mislead_are_left_out(change):
    groups = [("ascent", "s1", [seen(plan="Lean A"), replace(seen(n=2, plan="Lean A"), **change)])]
    assert len(rules.rows(groups, {"s1": "2026-01-01"}, SITES, "attack").beaten) == 1


def test_only_the_site_of_the_plan_counts_for_attack_and_any_site_for_defense():
    one = seen(plan="Lean A", near=(1, 3), did=[("smoke", "B")])
    table = rules.rows([("ascent", "s1", [one])], {"s1": "2026-01-01"}, SITES, "attack")
    assert not table.did.any()
    table = rules.rows([("ascent", "s1", [replace(one, side="defense", plan="2-3")])], {"s1": "2026-01-01"}, SITES, "defense")
    assert [a for a, done in zip(table.actions, table.did[0], strict=True) if done] == ["near-3", "smoke"]


def test_a_series_is_never_split_and_each_map_has_its_own_halves():
    groups = [(m, s, [seen(plan="Lean A")]) for m, s in (("ascent", "s1"), ("ascent", "s1"), ("ascent", "s2"), ("pearl", "s2"), ("pearl", "s3"))]
    table = rules.rows(groups, {"s1": "2026-01-01", "s2": "2026-01-02", "s3": "2026-01-03"}, SITES, "attack")
    assert table.newer.tolist() == [False, False, True, False, True]


def test_two_versions_of_a_map_are_never_mixed_but_are_one_map():
    groups = [(m, "s1", [seen(plan="Lean A")]) for m in ("abyss", "abyss-old")]
    table = rules.rows(groups, {"s1": "2026-01-01"}, {"abyss": ["A", "B"], "abyss-old": ["A", "B"]}, "attack")
    found = rules.judge(table)
    assert found["maps"] == 1 and list(found["actions"][0]["maps"]) == ["abyss", "abyss-old"]


# In the panel


def result(passed=True, holds_on=("ascent",), action="near-2"):
    one = {"id": action, "passed": passed, "with": [520, 1000], "without": [470, 1000], "holdsOn": list(holds_on)}
    return {"sides": [{"side": "attack", "rounds": 2000, "maps": 2, "actions": [one]}]}


def shown(tested, map_file="ascent", **change):
    tip = {"side": "attack", "buy": "gun", "plan": "Lean A"} | change
    [found] = rules.add({"tips": [tip]}, tested, map_file, ["A", "B"])["tips"]
    return found["rules"], found["noRule"]


def test_a_rule_is_shown_with_its_counts_where_it_holds():
    assert shown(result()) == (["With two or more defenders near the site at 10 seconds, defense won 52% of rounds, against 47% with fewer (2,000 rounds)."], None)
    assert shown(result(), "pearl") == ([], None)
    for change in ({"buy": "low"}, {"plan": "Spread out"}, {"side": "defense"}):
        assert shown(result(), **change) == ([], None)


def test_it_says_if_nothing_held_up():
    assert shown(result(passed=False, holds_on=())) == ([], "We tested 1 things that defenders do early, in 2,000 gun rounds on 2 maps. None of them held up as a general rule.")
    assert shown(None) == ([], None), "never tested"


@pytest.mark.parametrize(("side", "action", "start"), [
    ("attack", "operator", "With an Operator on defense, defense won 52%"),
    ("defense", "setup", "With utility used near a site before the barriers dropped, attack won 52%"),
    ("defense", "smoke", "With smoke used near a site in the first 20 seconds, attack won 52%"),
    ("defense", "near-3", "With three or more attackers near a site at 10 seconds, attack won 52%"),
])
def test_code_writes_every_sentence(side, action, start):
    [one] = result(action=action)["sides"][0]["actions"]
    assert rules.text(side, one).startswith(start)


def test_made_up_matches_show_no_real_numbers(two_games, monkeypatch):  # noqa: F811
    found = Library(two_games)
    games = found._catalog.games
    first = games["demo-1-1"]
    found.store.map(first.map_file).parent.mkdir(parents=True, exist_ok=True)
    found.store.map(first.map_file).write_text("{}")
    write_json(found.store.rule_test("real"), {"format": rules.FORMAT} | result(passed=False))
    monkeypatch.setattr(libraries, "load_map", lambda store, name: SimpleNamespace(areas=ASCENT, check={"usePlans": True}))
    monkeypatch.setattr(beaten, "read_match", lambda match, *_: [replace(seen(team="demo-t1", plan="Lean A"), game=match["id"])])
    assert found.beaten("demo-1-1")["tips"][0]["noRule"] is None
    for name in list(games):
        games[name] = replace(games[name], made_up=False)
    assert found.beaten("demo-1-1")["tips"][0]["noRule"].startswith("We tested")


# What a single team shows


def test_findings_of_single_teams_are_compared_with_chance(monkeypatch):
    groups, dates = play(lambda m, recon, richer, newer: 0.5, games=12)
    nothing = rules.per_team(groups, dates, SITES)
    assert nothing["groups"] == 2 and nothing["usual"] == 240
    groups, dates = play(lambda m, recon, richer, newer: 0.8 if recon else 0.2, games=12)
    clear = rules.per_team(groups, dates, SITES)
    assert clear["findings"] == 2 and clear["byChance"] < 0.5 and clear["held"] == clear["older"] == 2


# The command


def test_reads_all_maps_with_plans(tmp_path, monkeypatch):
    store = Store(tmp_path)
    maps = {"ascent": SimpleNamespace(areas=ASCENT, check={"usePlans": True}), "bind": None}
    monkeypatch.setattr(rules, "load", lambda store, name: maps[name])
    monkeypatch.setattr(rules, "read_match", lambda match, *_: [replace(seen(plan="Lean A"), game=match["id"])])
    games = [Game(f"g{n}-1", f"g{n}", "", 1, "ascent" if n < 3 else "bind", f"2026-01-0{n}", "", None, ("red", "blue")) for n in (1, 2, 3)]
    for game in games:
        write_json(store.game(game.id), {"id": game.id})
    with ThreadPoolExecutor(2) as pool:
        found = rules.run(games, {g.series: g.date for g in games}, store, pool)
    assert found["games"] == 2 and list(found["off"]) == ["bind"]
    assert [(side["side"], side["rounds"], side["newer"]) for side in found["sides"]] == [("attack", 2, 1), ("defense", 0, 0)]
    write_json(store.rule_test("real"), found)
    assert store.has_rule_test("real", rules.FORMAT)


def test_the_command_says_what_is_missing(two_games, monkeypatch, capsys):  # noqa: F811
    monkeypatch.setattr(cli.settings_module, "load", lambda: two_games)
    assert cli.main(["find-rules"]) == 1
    assert "import --all" in capsys.readouterr().err
