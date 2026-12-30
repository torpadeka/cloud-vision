"""Import many maps at once. Works on Windows, and continues where a stopped run left off."""

from __future__ import annotations

import os
import time
from collections.abc import Callable, Iterable
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

from ..catalog import Game
from ..store import Store, remove_halves
from .build import FORMAT, ImportFailed, import_map

Done = Callable[[Game, dict | None, str | None], None]
"""Gets the map, its report, and what went wrong."""


def import_many(games: Iterable[Game], source: Path, store: Store, done: Done, again: bool = False, workers: int | None = None) -> int:
    """Import every map that isn't imported yet. Returns how many were already there."""
    games = list(games)
    remove_halves(store.root)
    ready = set() if again else store.games(FORMAT)
    todo = [g for g in games if g.id not in ready]
    # Big files first, so no single one is left running at the end.
    todo.sort(key=lambda g: -_size(source, g))
    if not todo:
        return len(games)
    pool = ProcessPoolExecutor(min(worker_count(workers), len(todo)))
    try:
        jobs = {pool.submit(_one, g, source, store.root): g for g in todo}
        for job in as_completed(jobs):
            report, problem = job.result()
            done(jobs[job], report, problem)
    finally:
        pool.shutdown(wait=True, cancel_futures=True)
    return len(games) - len(todo)


def _one(game: Game, source: Path, root: Path) -> tuple[dict | None, str | None]:
    """Runs in another process, so it must stay a top-level function."""
    try:
        return import_map(game, source, Store(root)), None
    except ImportFailed as error:
        return None, str(error)


def _size(source: Path, game: Game) -> int:
    path = source / "val" / f"events_{game.series}_grid.jsonl.zst"
    return path.stat().st_size if path.is_file() else 0


def worker_count(wanted: int | None = None) -> int:
    """How many programs to run at the same time. Two processor cores stay free, and Windows allows 61."""
    return min(wanted or max(1, (os.cpu_count() or 2) - 2), 60)


def clock(seconds: float) -> str:
    minutes, rest = divmod(round(seconds), 60)
    return f"{minutes} min {rest} s" if minutes else f"{rest} s"


def estimate(began: float, finished: int, total: int) -> str:
    """Time left, once enough is done to say."""
    return clock((time.perf_counter() - began) / finished * (total - finished)) if finished >= 5 else ""
