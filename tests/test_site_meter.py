from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pytest

from cloudvision import catalog, settings
from cloudvision.analysis import site_meter
from cloudvision.analysis.site_inputs import TIMES, moment
from cloudvision.importer.build import FORMAT as GAME_FORMAT
from cloudvision.importer.build import import_map
from cloudvision.maps import file as map_file
from cloudvision.maps.areas import Ground, Site, learn
from cloudvision.sample import make
from cloudvision.store import Store, read_json, write_json
from cloudvision.timeline import last_seen

from .test_maps import shape_of, stand


def up_to(rnd, t):
    """The round with everything after T deleted."""
    return rnd | {
        "positions": {p: [s for s in samples if s[0] <= t] for p, samples in rnd["positions"].items()},
        **{key: [e for e in rnd[key] if e["t"] <= t] for key in ("kills", "revives", "casts", "damage")},
        **{key: rnd[key] if rnd[key] and rnd[key]["t"] <= t else None for key in ("plant", "defuse")},
    }


def assert_nothing_later_is_used(match, gm):
    team_of = {p["id"]: p["team"] for p in match["players"]}
    for rnd in match["rounds"]:
        for t in (0, 5, 20, 40):
            for whole, cut in zip(moment(rnd, team_of, gm, t), moment(up_to(rnd, t), team_of, gm, t), strict=True):
                np.testing.assert_array_equal(whole, cut, err_msg=f"round {rnd['n']} at {t} s")


@pytest.fixture(scope="module")
def one(tmp_path_factory):
    """One imported made-up match, and a map with two sites that covers where its players went."""
    folder, store = tmp_path_factory.mktemp("sample"), Store(tmp_path_factory.mktemp("out"))
    game, series = make.play(make.fixtures()[0], folder)
    make.write_table(folder / "meta" / "games.csv", [game])
    make.write_table(folder / "val" / "series.csv", [series])
    [entry] = catalog.read((folder, True)).usable(made_up=True)
    import_map(entry, folder, store)
    match = read_json(store.game(entry.id))
    spots = np.array([s[1:] for r in match["rounds"] for samples in r["positions"].values() for s in samples])
    (left, bottom), (right, top) = spots.min(axis=0), spots.max(axis=0)
    ground = Ground(shape_of(stand(left, bottom, right, top)))
    sites = [Site("A", (left + 500, top - 500)), Site("B", (right - 500, top - 500))]
    areas = learn("foundry", [], sites, ground)
    write_json(store.map("foundry"), map_file.pack("foundry", True, 1, ground.shape, areas, {}))
    return entry, match, store


def test_the_inputs_never_use_anything_later(one):
    _, match, store = one
    gm = map_file.load(store, "foundry")
    assert any(r["casts"] for r in match["rounds"])
    assert_nothing_later_is_used(match, gm)


def test_utility_is_not_placed_by_the_casts_own_position(one):
    """The importer works that position out with a sample from after the cast."""
    _, match, store = one
    gm, team_of = map_file.load(store, "foundry"), {p["id"]: p["team"] for p in match["players"]}
    for rnd in match["rounds"]:
        moved = rnd | {"casts": [c | {"pos": [0.0, 0.0, 0.0]} for c in rnd["casts"]]}
        for whole, other in zip(moment(rnd, team_of, gm, 40), moment(moved, team_of, gm, 40), strict=True):
            np.testing.assert_array_equal(whole, other)


def test_last_seen_is_never_a_later_position():
    rnd = {
        "positions": {"p": [[2.0, 100.0, 0.0], [4.0, 200.0, 0.0], [6.0, -50_000.0, 0.0], [12.0, 900.0, 0.0]]},
        "kills": [{"t": 10.0, "victim": "p"}],
        "revives": [],
    }
    assert [last_seen(rnd, "p", t) for t in (1, 2, 3.9, 4, 8)] == [None, (100.0, 0.0), (100.0, 0.0), (200.0, 0.0), (200.0, 0.0)]
    assert last_seen(rnd, "p", 30) == (200.0, 0.0), "a dead player stays where last recorded before dying"
    assert last_seen(rnd, "nobody", 30) is None


def test_last_seen_copes_with_samples_out_of_order():
    samples = [[1.0, 1.0, 0.0], [5.0, 5.0, 0.0], [3.0, 3.0, 0.0], [9.0, 9.0, 0.0], [4.0, 4.0, 0.0]]
    for t, x in ((2, 1.0), (3.5, 3.0), (4.5, 4.0), (6, 5.0), (9, 9.0)):
        whole = {"positions": {"p": samples}, "kills": [], "revives": []}
        assert last_seen(whole, "p", t) == (x, 0.0)


@pytest.mark.parametrize("count", [2, 3, 8, 23])
def test_no_model_scores_a_series_it_learned_from(count):
    series = np.repeat([f"s{n}" for n in range(count)], 4)
    scored = np.zeros(len(series), int)
    for learn_rows, score_rows in site_meter.splits(series):
        assert learn_rows.any() and not set(series[learn_rows]) & set(series[score_rows])
        scored += score_rows
    assert (scored == site_meter.REPEATS).all(), "every row gets one value in each repeat"


def judged(meter_right, counting_right, percent=90, series=10, rounds=20):
    """A test in which each model is right in this many of the rounds of every series."""
    planted = np.tile(np.arange(rounds) % 2, series)

    def answers(right):
        said = np.where(np.tile(np.arange(rounds) < right, series), planted, 1 - planted)
        return np.where(said[:, None] == [0, 1], percent, 100 - percent)

    names = np.repeat(np.arange(series), rounds)
    return site_meter.judge(["A", "B"], planted, names, answers(meter_right), answers(counting_right))


def test_a_meter_that_beats_counting_and_is_right_when_sure_is_on():
    result = judged(16, 12)
    assert site_meter.passes(result)
    assert result["test"] | {"weak": None} == {"rounds": 200, "right": 160, "counting": 120, "sure": 200, "sureRight": 160, "weak": None}


@pytest.mark.parametrize(("result", "why"), [
    (judged(16, 16), "the range of the gain touches zero"),
    (judged(12, 16), "counting is better"),
    (judged(13, 8), "sure but right in only 65%"),
    (judged(16, 12, percent=60), "never sure"),
])
def test_otherwise_it_is_off(result, why):
    assert not site_meter.passes(result), why


def test_a_map_that_fails_loses_its_old_values(one):
    entry, _, store = one
    other = store.site_chances("other-1")
    for path in (store.site_chances(entry.id), other):
        write_json(path, {"format": site_meter.FORMAT})
    with ThreadPoolExecutor(2) as pool:
        first = site_meter.run([entry], store, pool, 2)
        again = site_meter.run([entry], store, pool, 2)
    assert first == again and not first["passed"] and "one series" in first["why"]
    assert not store.site_chances(entry.id).exists() and other.exists(), "only the games of this map file"
    assert store.has_site_test("foundry", site_meter.FORMAT) and site_meter.is_done([entry], store)


@pytest.mark.grid
def test_real_rounds_never_use_anything_later():
    s = settings.load()
    store = Store(s.data)
    games = [g for g in catalog.read((s.grid, False)).usable("haven") if store.has_game(g.id, GAME_FORMAT)][:3]
    gm = map_file.load(store, games[0].map_file) if games else None
    if gm is None:
        pytest.skip("needs imported Haven games and their map, see: uv run cloudvision build-map haven")
    for game in games:
        assert_nothing_later_is_used(read_json(store.game(game.id)), gm)
