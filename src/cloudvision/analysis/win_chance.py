"""The win chance: how likely the attackers win after every kill, plant and defuse, from rounds of other series.

One model for all maps, trained four times without a quarter of the series. A series is only ever
scored by the model that didn't see it. The values are worked out ahead and saved. No model is kept.
"""

from __future__ import annotations

import zlib
from collections.abc import Sequence
from concurrent.futures import Executor
from pathlib import Path

import numpy as np

from ..catalog import Game
from ..importer.build import FORMAT as GAME_FORMAT
from ..store import Store, read_json, write_json
from . import key_rounds
from .key_rounds import Chances
from .win_inputs import GameRows, read_games

FORMAT = 1
MODELS = 4
MOST_ERROR = 0.145
"""Brier score: the average squared distance between the chance and what happened. Lower is better."""
MOST_OFF = 5
"""Percentage points a 10-point step may be off."""
ENOUGH = 500
"""Moments. Smaller steps say too little to be tested."""
MODEL = {
    "max_iter": 160, "learning_rate": 0.06, "max_leaf_nodes": 16, "min_samples_leaf": 80, "l2_regularization": 2,
    "random_state": 0, "early_stopping": False,
    # One more player alive never lowers a team's chance.
    "monotonic_cst": [1, -1, 0, 0, 0, 0, 0],
}
START, BEFORE, AFTER, CLOCK = range(4)


def split(series: Sequence[str]) -> dict[str, int]:
    """Which model scores a series: the one that doesn't learn from it."""
    order = sorted(set(series), key=lambda s: zlib.crc32(s.encode()))
    return {s: n % MODELS for n, s in enumerate(order)}


def run(games: Sequence[Game], store: Store, pool: Executor, workers: int, extra: Sequence[GameRows] = ()) -> dict:
    """Test the win chance on these games and write swings and key rounds for every map that passes.

    Takes all games, and reads those that are imported. `extra` holds more rounds to learn from and
    to test on, for which nothing is saved. Made-up and real games must never be mixed.
    """
    ready = [g for g in games if store.has_game(g.id, GAME_FORMAT)]
    parts = [pool.submit(read_games, store.root, ready[i::workers]) for i in range(workers) if ready[i::workers]]
    played = sorted((g for part in parts for g in part.result()), key=lambda g: g.game)
    everything = [*played, *extra]
    result = {"format": FORMAT, "games": len(everything), "rounds": sum(len(g.rounds) for g in everything), "passed": False, "why": None, "maps": {}}
    model_of = split([g.series for g in everything])
    if len(model_of) < MODELS:
        result["why"] = f"Needs matches from at least {MODELS} series to test on unseen ones."
        return result

    table = _Table(everything, model_of)
    chance, counting = table.predict(pool)
    result |= judge(table, chance, counting, np.ones(len(chance), bool))
    for name in sorted({g.map_file for g in played}):
        number = table.maps.index(name)
        result["maps"][name] = {"games": sum(g.map_file == name for g in everything)} | judge(table, chance, counting, table.map == number)
    matches = {g.game: g for g in played}
    jobs = [
        pool.submit(_save, store.root, [(table.chances(matches[i], chance), _page(result, table, matches[i])) for i in part])
        for n in range(workers)
        if (part := [*matches][n::workers])
    ]
    for job in jobs:
        job.result()
    return result


class _Table:
    """All moments of all rounds, one row each."""

    def __init__(self, games: Sequence[GameRows], model_of: dict[str, int]):
        self.maps = sorted({g.map_file for g in games})
        rounds = [(g, r) for g in games for r in g.rounds]
        sizes = np.array([len(r.start) + 2 * len(r.steps) + len(r.clock) for _, r in rounds])

        def per_round(value) -> np.ndarray:
            return np.repeat([value(g, r) for g, r in rounds], sizes)

        self.inputs = np.concatenate([part for _, r in rounds for part in (r.start, r.before, r.after, r.clock)])
        self.kind = np.concatenate([np.repeat((START, BEFORE, AFTER, CLOCK), (len(r.start), len(r.steps), len(r.steps), len(r.clock))) for _, r in rounds])
        self.over = np.concatenate([np.concatenate((np.zeros(1 + len(r.steps), bool), r.over, np.zeros(len(r.clock), bool))) for _, r in rounds])
        self.won = per_round(lambda g, r: r.attack_won)
        self.model = per_round(lambda g, r: model_of[g.series])
        self.map = per_round(lambda g, r: self.maps.index(g.map_file))
        self.first = {(g.game, r.number): int(n) for (g, r), n in zip(rounds, np.cumsum(sizes) - sizes, strict=True)}
        self.model_of = model_of
        self.learned = [sum(model_of[g.series] != model for g, _ in rounds) for model in range(MODELS)]

    def predict(self, pool: Executor) -> tuple[np.ndarray, np.ndarray]:
        """The chance and the simple count for every row, each from a model that never saw the series."""
        # A row right before a kill is there because of the kill, so learning from it would be looking ahead.
        learn = (self.kind != BEFORE) & ~self.over
        jobs = [pool.submit(_fit, self.inputs[learn & (self.model != m)], self.won[learn & (self.model != m)], self.inputs[self.model == m]) for m in range(MODELS)]
        chance, counting = np.zeros(len(self.won)), np.zeros(len(self.won))
        for model, job in enumerate(jobs):
            score = self.model == model
            chance[score] = job.result()
            seen = learn & ~score & (self.kind != CLOCK)
            counting[score] = _count(self.inputs[seen], self.won[seen], self.inputs[score])
        for values in (chance, counting):
            values[self.over] = self.won[self.over]
        return chance.round(3), counting

    def chances(self, game: GameRows, values: np.ndarray) -> list[Chances]:
        """The values of one game, round by round."""
        found = []
        for rows in game.rounds:
            at, count = self.first[game.game, rows.number], len(rows.steps)
            start, *steps = values[at : at + 1 + 2 * count].tolist()
            found.append(Chances(rows, start, steps[:count], steps[count:]))
        return found


def _fit(inputs: np.ndarray, won: np.ndarray, score: np.ndarray) -> np.ndarray:
    """One model. Runs in another process, so it must stay a top-level function."""
    from sklearn.ensemble import HistGradientBoostingClassifier
    from threadpoolctl import threadpool_limits

    with threadpool_limits(2):  # the processes already share the cores
        return HistGradientBoostingClassifier(**MODEL).fit(inputs, won).predict_proba(score)[:, 1]


def _count(inputs: np.ndarray, won: np.ndarray, score: np.ndarray) -> np.ndarray:
    """The simple way: how often attackers won with this many players alive, with or without a plant."""

    def state(rows: np.ndarray) -> np.ndarray:
        attackers, defenders, planted = rows[:, :3].astype(int).T
        return (attackers * 11 + defenders) * 2 + planted

    seen = state(inputs)
    rounds, wins = np.bincount(seen, minlength=242), np.bincount(seen, won, minlength=242)
    return ((wins + 0.5) / (rounds + 1))[state(score)]


def judge(table: _Table, chance: np.ndarray, counting: np.ndarray, where: np.ndarray) -> dict:
    """Test both on the start of a round and every kill, plant, defuse and revive.

    After the last kill the result is certain, which makes every model look better. So the same
    test also runs on the moments in which the round was still open, and the steps only use those.
    """
    moments = where & ((table.kind == START) | (table.kind == AFTER))
    still_open = moments & ~table.over

    def error(values: np.ndarray, rows: np.ndarray) -> float:
        return round(float(((values[rows] - table.won[rows]) ** 2).mean()), 4) if rows.any() else 1.0

    steps, step_of = [], np.minimum((chance[still_open] * 10).astype(int), 9)
    for n in range(10):
        said, won = chance[still_open][step_of == n], table.won[still_open][step_of == n]
        if len(won):
            steps.append({"from": 10 * n, "moments": len(won), "said": round(100 * float(said.mean()), 1), "won": int(won.sum())})
    test = {
        "moments": int(moments.sum()), "error": error(chance, moments), "counting": error(counting, moments),
        "open": int(still_open.sum()), "openError": error(chance, still_open), "openCounting": error(counting, still_open), "steps": steps,
    }
    return {"test": test, "passed": passes(test)}


def passes(test: dict) -> bool:
    return (
        test["error"] <= MOST_ERROR
        and test["error"] < test["counting"]
        and test["openError"] < test["openCounting"]
        and all(off(step) <= MOST_OFF for step in test["steps"] if step["moments"] >= ENOUGH)
    )


def off(step: dict) -> float:
    """How far a 10-point step is from what happened, in points."""
    return abs(step["said"] - 100 * step["won"] / step["moments"])


def _page(result: dict, table: _Table, game: GameRows) -> dict:
    """What the page needs besides the rounds. The steps are those of all maps, because one model serves them all."""
    shown = result["passed"] and result["maps"][game.map_file]["passed"]
    return {
        "format": FORMAT, "id": game.game, "map": game.map_file, "on": shown,
        "learned": table.learned[table.model_of[game.series]], "steps": result["test"]["steps"] if shown else [],
    }


def _save(root: Path, games: list[tuple[list[Chances], dict]]) -> None:
    """One file per game, also where the test failed, so the page can say why. Runs in another process."""
    store = Store(root)
    for rounds, page in games:
        found = {"rounds": {}, "keyRounds": []}
        if page["on"]:
            found = {
                "rounds": {str(c.rows.number): key_rounds.swings(c) for c in rounds},
                "keyRounds": key_rounds.find(read_json(store.game(page["id"])), rounds),
            }
        write_json(store.win_chances(page["id"]), page | found)
