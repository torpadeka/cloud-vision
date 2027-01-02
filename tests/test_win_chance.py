from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy

import numpy as np
import pytest

from cloudvision import catalog, settings
from cloudvision.analysis import key_rounds, win_chance
from cloudvision.analysis.key_rounds import Chances
from cloudvision.analysis.win_inputs import read_match, read_round
from cloudvision.importer.build import FORMAT as GAME_FORMAT
from cloudvision.importer.build import import_map
from cloudvision.sample import extra, make
from cloudvision.sample.arena import foundry
from cloudvision.sample.match import play_map
from cloudvision.sample.teams import TEAMS as MADE_UP_TEAMS
from cloudvision.store import Store, read_json, write_json

RED, BLUE = [f"r{n}" for n in range(1, 6)], [f"b{n}" for n in range(1, 6)]
TEAM_OF = dict.fromkeys(RED, "red") | dict.fromkeys(BLUE, "blue")
MATCH = {
    "id": "t1-1", "seriesId": "t1",
    "teams": [{"id": "red", "name": "Red"}, {"id": "blue", "name": "Blue"}],
    "players": [{"id": p, "name": p.upper(), "team": team} for p, team in TEAM_OF.items()],
}


def round_of(*kills, plant=None, defuse=None, revives=(), winner="red", decided=60.0, n=1):
    """Red attacks. Kills are (time, killer, victim)."""
    return {
        "id": f"t1-1:{n}", "n": n, "decided": decided, "winner": winner,
        "teams": {"red": {"side": "attack", "loadout": 20_000}, "blue": {"side": "defense", "loadout": 9_000}},
        "positions": dict.fromkeys(TEAM_OF, ()),
        "kills": [{"t": t, "killer": a, "victim": b} for t, a, b in kills],
        "revives": [{"t": t, "player": p, "by": by} for t, p, by in revives],
        "plant": plant and {"t": plant[0], "player": plant[1]},
        "defuse": defuse and {"t": defuse[0], "player": defuse[1]},
    }


def chances(rnd, start, *pairs):
    rows = read_round(rnd, TEAM_OF)
    assert len(rows.steps) == len(pairs)
    return Chances(rows, start, [b for b, _ in pairs], [a for _, a in pairs])


@pytest.fixture(scope="module")
def one(tmp_path_factory):
    """One made-up match, played and imported."""
    folder, out = tmp_path_factory.mktemp("sample"), Store(tmp_path_factory.mktemp("out"))
    game, series = make.play(make.fixtures()[0], folder)
    make.write_table(folder / "meta" / "games.csv", [game])
    make.write_table(folder / "val" / "series.csv", [series])
    [entry] = catalog.read((folder, True)).usable(made_up=True)
    import_map(entry, folder, out)
    return entry, read_json(out.game(entry.id)), out


# What the model may know


def test_a_round_is_read_step_by_step():
    rows = read_round(round_of((12, "r1", "b1"), (40, "b2", "r1"), plant=(31, "r2"), revives=[(20, "b1", "b3")], decided=47), TEAM_OF)
    assert [s.kind for s in rows.steps] == ["kill", "revive", "plant", "kill"]
    assert rows.start.tolist() == [[5, 5, 0, 0, 0, 20_000, 9_000]]
    assert rows.before[:, :5].tolist() == [[5, 5, 0, 0, 12], [5, 4, 0, 0, 20], [5, 5, 0, 0, 31], [5, 5, 1, 9, 40]]
    assert rows.after[:, :5].tolist() == [[5, 4, 0, 0, 12], [5, 5, 0, 0, 20], [5, 5, 1, 0, 31], [4, 5, 1, 9, 40]]
    assert rows.clock[:, 4].tolist() == [5, 10, 15, 20, 25, 30, 35, 40, 45]
    assert rows.clock[:, 3].tolist() == [0, 0, 0, 0, 0, 0, 4, 9, 14] and not rows.over.any()


def test_only_the_step_that_ends_a_round_is_over_and_later_ones_dont_count():
    wiped = [(10 + n, "r1", b) for n, b in enumerate(BLUE)]
    rows = read_round(round_of(*wiped, (14, "r1", "r2"), (16, "r1", "r3"), decided=14), TEAM_OF)
    assert rows.over.tolist() == [False] * 4 + [True]
    dead_attackers = [(40 + n, "b1", r) for n, r in enumerate(RED)]
    assert read_round(round_of(*dead_attackers, winner="blue", decided=44), TEAM_OF).over[-1]
    after_plant = read_round(round_of(*dead_attackers, plant=(30, "r1"), defuse=(60, "b1"), winner="blue"), TEAM_OF)
    assert after_plant.over.tolist() == [False] * 6 + [True], "with the spike down, the round goes on until the defuse"


def test_a_round_that_was_given_away_has_no_chances():
    assert read_round(round_of(decided=0.0), TEAM_OF) is None


def test_the_inputs_never_use_anything_later(one):
    _, match, _ = one
    team_of = {p["id"]: p["team"] for p in match["players"]}
    for rnd in match["rounds"]:
        whole = read_round(rnd, team_of)
        for i, step in enumerate(whole.steps):
            cut = deepcopy(rnd) | {"winner": "nobody"}
            for name in ("kills", "revives"):
                cut[name] = [e for e in rnd[name] if e["t"] <= step.t]
            for name in ("plant", "defuse"):
                cut[name] = rnd[name] if rnd[name] and rnd[name]["t"] <= step.t else None
            np.testing.assert_array_equal(read_round(cut, team_of).after[i], whole.after[i])


def test_extra_matches_are_read_like_imported_ones(one):
    _, match, _ = one
    fixture = make.fixtures()[0]
    played = play_map(foundry(), tuple(MADE_UP_TEAMS[i] for i in fixture.teams), seed=fixture.series)
    imported, direct = read_match(match, "foundry"), read_match(extra.as_match(played, fixture.series), "foundry")
    assert len(imported.rounds) == len(direct.rounds) > 12
    for a, b in zip(imported.rounds, direct.rounds, strict=True):
        assert (a.number, a.attack_won, [(s.kind, s.player, s.victim) for s in a.steps]) == (b.number, b.attack_won, [(s.kind, s.player, s.victim) for s in b.steps])
        for name in ("start", "before", "after", "clock"):
            np.testing.assert_allclose(getattr(a, name), getattr(b, name), atol=0.01)


# The test of the model


def test_no_model_scores_a_series_it_learned_from(monkeypatch, one):
    """Every row carries its series in the loadout, so each model can report what it saw."""
    _, _, store = one
    games = []
    for series in range(9):
        rounds = [read_round(round_of((12, "r1", "b1"), n=n, winner=("red", "blue")[n % 2]), TEAM_OF) for n in range(1, 5)]
        for r in rounds:
            for rows in (r.start, r.before, r.after, r.clock):
                rows[:, 5] = series
        games.append(win_chance.GameRows(f"g{series}-1", f"s{series}", "foundry", rounds))
    seen = []

    def fit(inputs, won, score):
        seen.append((set(inputs[:, 5]), set(score[:, 5])))
        return np.full(len(score), 0.5)

    monkeypatch.setattr(win_chance, "_fit", fit)
    with ThreadPoolExecutor(1) as pool:
        win_chance.run([], store, pool, 1, games)
    assert len(seen) == win_chance.MODELS and all(learned and not learned & scored for learned, scored in seen)
    assert sorted(s for _, scored in seen for s in scored) == list(range(9)), "every series is scored once"


def test_too_few_series_say_why_and_save_nothing(one):
    entry, _, store = one
    with ThreadPoolExecutor(1) as pool:
        result = win_chance.run([entry], store, pool, 1)
    assert not result["passed"] and "4 series" in result["why"] and not store.win_chances(entry.id).exists()


def outcome(**change):
    steps = [{"from": 10 * n, "moments": 1000, "said": 10 * n + 5.0, "won": 100 * n + 50} for n in range(10)]
    return {"error": 0.13, "counting": 0.14, "openError": 0.146, "openCounting": 0.157, "steps": steps} | change


def test_a_good_model_passes_and_small_steps_are_not_tested():
    assert win_chance.passes(outcome())
    assert win_chance.passes(outcome(error=0.145, counting=0.146)), "0.145 is still allowed"
    assert win_chance.passes(outcome(steps=[{"from": 70, "moments": 499, "said": 75.0, "won": 300}]))


@pytest.mark.parametrize("change", [
    {"error": 0.1451, "counting": 0.16},
    {"counting": 0.13},
    {"openCounting": 0.146},
    {"steps": [{"from": 70, "moments": 500, "said": 75.0, "won": 349}]},
], ids=["too far off", "counting is as good", "counting is as good while the round is open", "a step is 5.2 points off"])
def test_otherwise_it_is_off(change):
    assert not win_chance.passes(outcome(**change))


def test_a_failed_test_hides_everything(one, monkeypatch):
    """The steps and credits of a match must not stay readable on a map that failed."""
    entry, match, store = one
    more = [win_chance.GameRows(f"x{n}-1", f"x{n}", "foundry", read_match(match, "foundry").rounds) for n in range(5)]
    monkeypatch.setattr(win_chance, "_fit", lambda inputs, won, score: np.full(len(score), 0.5))
    with ThreadPoolExecutor(2) as pool:
        result = win_chance.run([entry], store, pool, 2, more)
    saved = read_json(store.win_chances(entry.id))
    assert not result["passed"] and store.has_win_chances(entry.id, win_chance.FORMAT)
    assert (saved["on"], saved["rounds"], saved["keyRounds"], saved["steps"]) == (False, {}, [], [])


# Round swing


def test_nothing_gets_lost():
    rnd = round_of((10, "r1", "b1"), (25, "b2", "r1"), plant=(40, "r2"), revives=[(30, "r1", "r3")], decided=85)
    swing = key_rounds.swings(chances(rnd, 0.5, (0.45, 0.6), (0.55, 0.4), (0.4, 0.5), (0.48, 0.7)))
    assert [s["kind"] for s in swing["steps"]] == ["kill", "kill", "plant"], "a revive gets no credit"
    credits = sum(s["after"] - s["before"] for s in swing["steps"])
    assert credits == pytest.approx(0.15 - 0.15 + 0.22)
    # The clock: -0.05, -0.05, 0, -0.02 and the explosion from 0.7 to 1. The revive: 0.1.
    assert swing["notCredited"] == pytest.approx(0.28)
    assert swing["start"] + credits + swing["notCredited"] == pytest.approx(swing["end"]) == 1


def test_a_quiet_round_is_all_not_credited():
    swing = key_rounds.swings(chances(round_of(winner="blue", decided=100), 0.48))
    assert swing == {"start": 0.48, "end": 0.0, "steps": [], "notCredited": -0.48}


# Key rounds


def found(*rounds):
    return key_rounds.find(MATCH | {"rounds": [r for r, _ in rounds]}, [c for _, c in rounds])


def simple(n, before, after, winner="red", start=0.5):
    rnd = round_of((20, "r1", "b1"), n=n, winner=winner)
    return rnd, chances(rnd, start, (before, after))


def test_the_three_largest_swings_and_every_comeback():
    key = found(
        simple(1, 0.5, 0.6), simple(2, 0.4, 0.8), simple(3, 0.5, 0.75), simple(4, 0.5, 0.7), simple(5, 0.5, 0.65),
        simple(6, 0.18, 0.19), simple(7, 0.5, 0.81, winner="blue"), simple(8, 0.5, 0.2, winner="red"),
    )
    assert [(k["n"], k["why"]) for k in key] == [(2, "swing"), (7, "comeback"), (8, "swing"), (6, "comeback")]
    assert [k["id"] for k in key][:1] == ["t1-1:2"] and key[0]["t"] == 20


def test_exactly_20_percent_is_not_a_comeback():
    rounds = [simple(n, 0.3, 0.9) for n in (1, 2, 3)]
    assert [k["n"] for k in found(*rounds, simple(4, 0.25, 0.2))] == [1, 2, 3]
    assert [k["n"] for k in found(*rounds, simple(4, 0.25, 0.199))] == [1, 2, 3, 4]


@pytest.mark.parametrize(("rnd", "start", "pairs", "text"), [
    (round_of((20, "r1", "b1")), 0.5, [(0.35, 0.78)], "R1 killed B1 in a 5v5. Red went from 35% to 78%."),
    (round_of((20, "b1", "r1"), winner="blue"), 0.5, [(0.6, 0.4)], "B1 killed R1 in a 5v5. Blue went from 40% to 60%."),
    (round_of(plant=(30, "r2")), 0.5, [(0.4, 0.62)], "R2 planted in a 5v5. Red went from 40% to 62%."),
    (round_of(plant=(30, None)), 0.5, [(0.4, 0.62)], "Someone planted in a 5v5. Red went from 40% to 62%."),
    (round_of((20, "r1", "r1")), 0.5, [(0.6, 0.4)], "R1 died without an enemy in a 5v5. Red went from 60% to 40%."),
    (round_of((20, "r1", "r2")), 0.5, [(0.6, 0.4)], "R1 killed their teammate R2 in a 5v5. Red went from 60% to 40%."),
    (round_of((40, "r1", "b1"), plant=(30, "r2")), 0.5, [(0.5, 0.52), (0.5, 0.9)], "R1 killed B1 in a 5v5 after the plant. Red went from 50% to 90%."),
    (round_of(plant=(30, "r2"), defuse=(60, "b1"), winner="blue"), 0.5, [(0.5, 0.6), (0.69, 0.0)], "B1 defused in a 5v5 and won the round. Blue had 31%."),
], ids=["kill", "defender", "plant", "nobody named", "self", "teammate", "after the plant", "defuse"])
def test_one_line_on_what_happened(rnd, start, pairs, text):
    [key] = found((rnd, chances(rnd, start, *pairs)))
    assert key["text"] == text and key["why"] == "swing"


def test_a_comeback_opens_at_its_lowest_moment():
    rnd = round_of((20, "r1", "b1"), (25, "r1", "b2"), (30, "b3", "r1"), (35, "b3", "r2"), winner="blue", decided=70)
    [key] = found((rnd, chances(rnd, 0.5, (0.5, 0.7), (0.7, 0.88), (0.85, 0.6), (0.6, 0.3))))
    assert (key["t"], key["text"]) == (25, "Blue won from 12%, in a 3v5.")


def test_a_round_won_by_the_spike_alone():
    rnd = round_of(*[(40 + n, "b1", r) for n, r in enumerate(RED)], plant=(30, "r1"), decided=75)
    [key] = found((rnd, chances(rnd, 0.5, (0.5, 0.7), (0.7, 0.6), (0.6, 0.5), (0.5, 0.4), (0.4, 0.3), (0.3, 0.004))))
    assert key["text"] == "Red won from under 1%, with nobody left alive after the plant."


# Made-up and real matches


@pytest.fixture(scope="module")
def made_up(tmp_path_factory):
    """All listed made-up matches and the extra ones, with their own win chance."""
    root = tmp_path_factory.mktemp("made-up")
    folder, store = root / "sample-grid", Store(root)
    make._write(make.fixtures(), folder, make.Progress(), 0)
    games = make._import_all(folder, store, make.Progress(), 0, again=True)
    return make.find_key_rounds(folder, store), games, store, folder


def test_the_made_up_matches_pass_with_their_own_model(made_up):
    result, games, store, folder = made_up
    assert result["passed"] and result["games"] == len(games) + extra.GAMES and [*result["maps"]] == ["foundry"]
    saved = [read_json(store.win_chances(g.id)) for g in games]
    assert all(s["on"] and len(s["keyRounds"]) >= 3 for s in saved)
    assert {s["learned"] for s in saved} < set(range(result["rounds"])), "always fewer rounds than there are"
    assert make.find_key_rounds(folder, store) is None, "the next start has nothing to do"


def test_without_made_up_matches_nothing_is_played(tmp_path, monkeypatch):
    monkeypatch.setattr(make, "play_extra", lambda *args: pytest.fail("played for nothing"))
    assert make.find_key_rounds(tmp_path / "sample-grid", Store(tmp_path), again=True) is None


def test_new_made_up_matches_drop_the_old_key_rounds(tmp_path, monkeypatch):
    """Until the new ones are worked out, the old ones would name rounds that are gone."""
    store = Store(tmp_path)
    mine, other = store.win_chances("demo-3-1"), store.win_chances("2748743-1")
    for path in (mine, other):
        write_json(path, {"format": win_chance.FORMAT})
    monkeypatch.setattr(make, "_write", lambda *_: None)
    monkeypatch.setattr(make, "_import_all", lambda *_, **__: (_ for _ in ()).throw(OSError("stop here")))
    make.make(tmp_path / "sample-grid", store, make.Progress())
    assert not mine.exists() and other.exists()


def test_the_made_up_matches_have_a_comeback(made_up):
    _, games, store, _ = made_up
    key = [k for g in games for k in read_json(store.win_chances(g.id))["keyRounds"]]
    assert {"comeback", "swing"} == {k["why"] for k in key}


def test_every_credit_adds_up_and_a_kill_never_helps_the_enemy(made_up):
    _, games, store, _ = made_up
    for g in games:
        match, saved = read_json(store.game(g.id)), read_json(store.win_chances(g.id))
        team_of = {p["id"]: p["team"] for p in match["players"]}
        assert len(saved["rounds"]) == len(match["rounds"])
        for rnd in match["rounds"]:
            swing = saved["rounds"][str(rnd["n"])]
            credits = sum(s["after"] - s["before"] for s in swing["steps"])
            assert swing["start"] + credits + swing["notCredited"] == pytest.approx(swing["end"])
            assert swing["end"] == (rnd["teams"][rnd["winner"]]["side"] == "attack")
            for s in swing["steps"]:
                if s["kind"] == "kill":
                    up = rnd["teams"][team_of[s["victim"]]]["side"] == "defense"
                    assert (s["after"] - s["before"]) * (1 if up else -1) >= 0


@pytest.mark.grid
def test_real_matches_pass_on_every_map_with_50_games():
    s = settings.load()
    store = Store(s.data)
    path = store.win_test("real")
    if not path.is_file():
        pytest.skip("needs the saved test, see: uv run cloudvision win-chance")
    result = read_json(path)
    assert result["passed"] and result["test"]["error"] <= 0.145 and result["test"]["error"] < result["test"]["counting"]
    assert all(one["passed"] for one in result["maps"].values() if one["games"] >= 50)
    games = [g for g in catalog.read((s.grid, False)).usable("haven") if store.has_game(g.id, GAME_FORMAT)][:5]
    for g in games:
        saved = read_json(store.win_chances(g.id))
        assert saved["on"] and len(saved["keyRounds"]) >= 3 and saved["learned"] < result["rounds"]
