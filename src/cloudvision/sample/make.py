"""Creates the made-up matches and their map in the output folder when they are missing."""

from __future__ import annotations

import hashlib
import os
import shutil
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from itertools import combinations
from pathlib import Path

from ..catalog import read
from ..importer.bulk import import_many
from ..maps.build import build_maps
from ..maps.file import FORMAT as MAP_FORMAT
from ..maps.flat import FORMAT as DRAWING_FORMAT
from ..store import Store
from .arena import foundry
from .grid_file import GridFile, write_table
from .match import play_map
from .teams import TEAMS

EVENT = "Made-up Cup"
FIRST_DAY = datetime(2026, 11, 20, 17, 0, tzinfo=UTC)


@dataclass(frozen=True)
class Fixture:
    series: str
    stage: str
    starts: datetime
    teams: tuple[int, int]


@dataclass
class Progress:
    """How far the made-up matches are, as the page sees it."""

    state: str = "waiting"  # waiting, running, done or failed
    share: float = 0.0
    problem: str | None = None

    def for_page(self) -> dict:
        return {"state": self.state, "progress": round(self.share, 2), "problem": self.problem}

    def finish(self) -> None:
        if self.state != "failed":
            self.state, self.share = "done", 1.0


def fixtures() -> list[Fixture]:
    """Every team meets every other team, then the first two and the last two meet again."""
    pairs = [*combinations(range(len(TEAMS)), 2), (0, 1), (2, 3)]
    return [
        Fixture(f"demo-{n}", "Group stage" if n <= 6 else "Playoffs", FIRST_DAY + timedelta(days=2 * n), pair)
        for n, pair in enumerate(pairs, 1)
    ]


def make(folder: Path, store: Store, progress: Progress, again: bool = False) -> None:
    """Play and import all made-up matches, then build their map. Does nothing if all of it is already there."""
    todo = fixtures()
    stamp = folder / "generator.txt"
    version = _version()
    fresh = not again and stamp.is_file() and stamp.read_text() == version
    progress.state = "running"
    try:
        if not fresh:
            shutil.rmtree(folder, ignore_errors=True)
            rows = _play_all(todo, folder, progress)
            write_table(folder / "meta" / "games.csv", [game for game, _ in rows])
            write_table(folder / "val" / "series.csv", [series for _, series in rows])
        progress.share = 0.45
        problems = []

        def done(game, report, problem) -> None:
            progress.share += 0.45 / len(todo)
            if problem:
                problems.append(f"{game.id}: {problem}")

        games = read((folder, True)).usable(made_up=True)
        import_many(games, folder, store, done, again=not fresh, workers=_workers())
        if problems:
            raise OSError(problems[0])
        name = foundry().name
        if not fresh or not store.has_map(name, MAP_FORMAT) or not store.has_drawing(name, DRAWING_FORMAT):
            with ProcessPoolExecutor(min(_workers(), len(todo))) as pool:
                build_maps(games, folder, store, pool, lambda name, check: None)
        stamp.write_text(version)
    except OSError as error:
        progress.state, progress.problem = "failed", f"The made-up matches could not be created: {error}"


def _play_all(todo: list[Fixture], folder: Path, progress: Progress) -> list[tuple[dict, dict]]:
    rows = {}
    with ProcessPoolExecutor(min(_workers(), len(todo))) as pool:
        jobs = {pool.submit(play, f, folder): f for f in todo}
        for job in as_completed(jobs):
            rows[jobs[job].series] = job.result()
            progress.share += 0.45 / len(todo)
    return [rows[f.series] for f in todo]


def play(fixture: Fixture, folder: Path) -> tuple[dict, dict]:
    """Play one match and write its files. Returns its rows for the two index files."""
    arena = foundry()
    one, two = (TEAMS[i] for i in fixture.teams)
    played = play_map(arena, (one, two), seed=fixture.series)
    file = GridFile(fixture.series, arena, fixture.starts)
    game = file.add_map(1, played)
    file.save(folder)
    a, b = played.score
    starts = fixture.starts.isoformat().replace("+00:00", "Z")
    return (
        {
            "title": "val", "series_id": fixture.series, "game_id": game, "game_number": 1, "map": arena.name, "patch": "", "started_at": starts,
            "finished": True, "winner_team_id": one.id if a > b else two.id,
            "team1_id": one.id, "team1_name": one.name, "team1_side": "attacker", "team1_score": a,
            "team2_id": two.id, "team2_name": two.name, "team2_side": "defender", "team2_score": b,
            "session": 1, "session_valid": True,
        },
        {
            "series_id": fixture.series, "event": EVENT, "stage": fixture.stage, "scheduled_start": starts, "teams": f"{one.name} vs {two.name}",
            "file": f"val/events_{fixture.series}_grid.jsonl.zst", "ability_supplement": f"val-ability-supplements/{fixture.series}.jsonl.zst",
        },
    )


def _workers() -> int:
    return min(8, max(1, (os.cpu_count() or 2) - 1))


def _version() -> str:
    """Changes with the code of the generator and the map builder, so old made-up matches and maps are replaced."""
    here = Path(__file__).parent
    files = [*sorted(here.glob("*.py")), *sorted((here.parent / "maps").glob("*.py"))]
    code = b"".join(p.read_bytes().replace(b"\r\n", b"\n") for p in files)
    return hashlib.sha256(code).hexdigest()
