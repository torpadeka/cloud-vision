"""The site meter: how likely each plant site is, second by second, in rounds the model never learned from.

One map at a time. The values are worked out ahead of the replay and saved. No model is kept.
The meter is on only where it beats a model that counts attackers near each site.
"""

from __future__ import annotations

import zlib
from collections.abc import Iterator, Sequence
from concurrent.futures import Executor
from dataclasses import dataclass

import numpy as np

from ..catalog import Game
from ..importer.build import FORMAT as GAME_FORMAT
from ..maps import file as map_file_of
from ..store import Store, read_json, write_json
from .site_inputs import TIMES, Attack, read_attacks

FORMAT = 1
REPEATS = 5
FOLDS = 5
SURE = 70
"""Percent. From here on, the meter names a site."""
TEST_AT = 20
"""Seconds. The test that switches the meter on looks at this moment."""
RESAMPLES = 4000
MODEL = {
    "max_iter": 220, "learning_rate": 0.05, "max_leaf_nodes": 16, "min_samples_leaf": 60, "l2_regularization": 3,
    "random_state": 0, "early_stopping": False,
}


@dataclass(frozen=True)
class Table:
    """All moments of all rounds of a map, one row each."""

    inputs: np.ndarray
    counts: np.ndarray
    t: np.ndarray
    site: np.ndarray
    """Number of the planted site, or -1."""
    series: np.ndarray
    learn: np.ndarray
    """True for rows the models may learn from."""


def splits(series: np.ndarray) -> Iterator[tuple[np.ndarray, np.ndarray]]:
    """Which rows to learn from and which to score, split by series, so no model scores a series it saw."""
    names = sorted(set(series.tolist()))
    folds = min(FOLDS, len(names))
    for repeat in range(REPEATS):
        order = sorted(names, key=lambda s: zlib.crc32(f"{repeat}{s}".encode()))
        dealt = {s: i % folds for i, s in enumerate(order)}
        fold = np.array([dealt[s] for s in series.tolist()])
        for n in range(folds):
            yield fold != n, fold == n


def judge(sites: list[str], planted: np.ndarray, series: np.ndarray, meter: np.ndarray, counting: np.ndarray) -> dict:
    """Test the whole percents of both models at one moment, one row for each round, against where the spike went."""
    right = meter.argmax(axis=1) == planted
    simple = counting.argmax(axis=1) == planted
    sure = meter.max(axis=1) >= SURE
    # Whole series are drawn again, because the rounds of one series are alike.
    _, group = np.unique(series, return_inverse=True)
    gain = np.bincount(group, right.astype(float) - simple)
    size = np.bincount(group)
    drawn = np.random.default_rng(0).integers(0, len(size), (RESAMPLES, len(size)))
    low, high = np.percentile(gain[drawn].sum(axis=1) / size[drawn].sum(axis=1), [2.5, 97.5])
    by_site = {name: {"found": int(right[planted == n].sum()), "planted": int((planted == n).sum())} for n, name in enumerate(sites)}
    weak = min((name for name in sites if by_site[name]["planted"]), key=lambda s: by_site[s]["found"] / by_site[s]["planted"])
    return {
        "test": {
            "rounds": len(planted), "right": int(right.sum()), "counting": int(simple.sum()),
            "sure": int(sure.sum()), "sureRight": int(right[sure].sum()), "weak": {"site": weak, **by_site[weak]},
        },
        "range": [float(low), float(high)],
        "bySite": by_site,
        "always": max(found["planted"] for found in by_site.values()),
    }


def passes(result: dict) -> bool:
    """On only if the whole range of the gain is above zero and a sure meter is right at least 70% of the time."""
    test = result["test"]
    return result["range"][0] > 0 and test["sure"] > 0 and 100 * test["sureRight"] >= SURE * test["sure"]


def run(
    games: Sequence[Game], store: Store, pool: Executor, workers: int, practice: tuple[Store, Sequence[Game]] | None = None
) -> dict:
    """Test the meter on one map file and write its values, or remove them if it fails.

    Takes all games of the map file, and reads those that are imported. The map must be built.
    `practice` holds more imported games on this map with the folder they are in. The models learn
    and are tested on them like on the others, but no values are saved for them.
    """
    name = games[0].map_file
    gm = map_file_of.load(store, name)
    ready = [g for g in games if store.has_game(g.id, GAME_FORMAT)]
    sites = gm.areas.names
    sources = [(store, ready), *([practice] if practice else [])]
    result = {
        "format": FORMAT, "map": name, "passed": False, "why": None, "games": sum(len(found) for _, found in sources),
        "sites": sites, "learned": 0,
    }
    attacks: list[Attack] = []
    if len(sites) < 2:
        result["why"] = "Fewer than two plant sites are known."
    else:
        jobs = [
            pool.submit(read_attacks, store.root, source.root, name, found[i::workers])
            for source, found in sources
            for i in range(workers)
            if found[i::workers]
        ]
        attacks = sorted((a for job in jobs for a in job.result()), key=lambda a: (a.game, a.number))
        result["learned"] = sum(a.learns > 0 for a in attacks)

    percent = None
    if attacks:
        table = _table(attacks)
        result["why"] = _too_little(table)
        if not result["why"]:
            meter, counting = _predict(table, len(sites), pool)
            for t in (10, TEST_AT, 40):
                at = table.learn & (table.t == t)
                if not at.any():
                    continue
                found = judge(sites, table.site[at], table.series[at], meter[at], counting[at])
                if t == TEST_AT:
                    result |= found
                else:
                    result[f"at{t}"] = {k: found["test"][k] for k in ("rounds", "right", "counting")}
            result["passed"] = passes(result)
            percent = meter
    elif not result["why"]:
        result["why"] = "No round with positions."

    _save(store, games, ready, result, attacks, percent)
    return result


def _table(attacks: list[Attack]) -> Table:
    def per_row(value) -> np.ndarray:
        return np.array([value(a, i) for a in attacks for i in range(len(a.inputs))])

    return Table(
        inputs=np.array([row for a in attacks for row in a.inputs], float),
        counts=np.array([row for a in attacks for row in a.counts], float),
        t=per_row(lambda a, i: TIMES[i]),
        site=per_row(lambda a, i: -1 if a.site is None else a.site),
        series=per_row(lambda a, i: a.series),
        learn=per_row(lambda a, i: i < a.learns),
    )


def _too_little(table: Table) -> str | None:
    """Why this map can't be tested, or None."""
    if not (table.learn & (table.t == TEST_AT)).any():
        return f"No round with a plant late enough to test at {TEST_AT} seconds."
    if len(set(table.series.tolist())) < 2:
        return "Only one series, so there is nothing unseen to test on."
    if any(len(set(table.site[table.learn & learn].tolist())) < 2 for learn, _ in splits(table.series)):
        return "Too few plants on more than one site."
    return None


def _predict(table: Table, sites: int, pool: Executor) -> tuple[np.ndarray, np.ndarray]:
    """Whole percents of the meter and the counting model for every row, from models that never saw its series."""
    jobs = [
        (score, pool.submit(_fit, table.inputs, table.counts, table.site, table.learn & learn, score, sites))
        for learn, score in splits(table.series)
    ]
    total = np.zeros((2, len(table.t), sites))
    for score, job in jobs:
        total[:, score] += job.result()
    meter, counting = np.rint(100 * total / REPEATS).astype(int)
    return meter, counting


def _fit(inputs: np.ndarray, counts: np.ndarray, site: np.ndarray, learn: np.ndarray, score: np.ndarray, sites: int) -> np.ndarray:
    """One split, both models. Runs in another process, so it must stay a top-level function."""
    from sklearn.ensemble import HistGradientBoostingClassifier
    from threadpoolctl import threadpool_limits

    chances = np.zeros((2, int(score.sum()), sites))
    with threadpool_limits(1):  # the processes already share the cores
        for number, table in enumerate((inputs, counts)):
            model = HistGradientBoostingClassifier(**MODEL).fit(table[learn], site[learn])
            chances[number][:, model.classes_] = model.predict_proba(table[score])
    return chances


def _save(store: Store, games: Sequence[Game], ready: list[Game], result: dict, attacks: list[Attack], percent: np.ndarray | None) -> None:
    """One file per game where the meter is on, none where it is off, and the test of the map."""
    rounds: dict[str, dict[str, list]] = {}
    planted: dict[str, dict[str, str]] = {}
    if result["passed"]:
        row = 0
        for a in attacks:
            if a.shown:
                rounds.setdefault(a.game, {})[str(a.number)] = percent[row : row + a.shown].tolist()
                if a.site is not None:
                    planted.setdefault(a.game, {})[str(a.number)] = result["sites"][a.site]
            row += len(a.inputs)
    written = {g.id for g in ready} if result["passed"] else set()
    for g in games:
        if g.id in written:
            write_json(store.site_chances(g.id), {
                "format": FORMAT, "id": g.id, "map": result["map"], "sites": result["sites"], "learned": result["learned"],
                "test": result["test"], "rounds": rounds.get(g.id, {}), "planted": planted.get(g.id, {}),
            })
        else:
            store.site_chances(g.id).unlink(missing_ok=True)
    write_json(store.site_test(result["map"]), result)


def is_done(games: Sequence[Game], store: Store) -> bool:
    """True if this map file was tested, and every game has values where the meter is on."""
    path = store.site_test(games[0].map_file)
    if not store.has_site_test(games[0].map_file, FORMAT):
        return False
    return not read_json(path)["passed"] or all(store.has_site_chances(g.id, FORMAT) for g in games)
