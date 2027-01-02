"""Creates the made-up matches, their map, their site meter, their similar rounds and their key rounds in the output folder when they are missing."""

from __future__ import annotations

import hashlib
import os
import shutil
from concurrent.futures import Executor, ProcessPoolExecutor, as_completed
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from itertools import combinations
from pathlib import Path

from ..analysis import similar, site_meter, win_chance
from ..catalog import Game, read
from ..importer.build import FORMAT as GAME_FORMAT
from ..importer.bulk import import_many
from ..maps.build import build_maps
from ..maps.file import FORMAT as MAP_FORMAT
from ..maps.flat import FORMAT as DRAWING_FORMAT
from ..maps.positions import Round, only_rounds
from ..store import Store, read_json, write_json
from .arena import arena_on
from .extra import play_extra
from .grid_file import GridFile, write_table
from .match import play_map
from .teams import TEAMS

EVENT = "Made-up Cup"
MADE_UP = "made-up"
"""The name of the win chance's test on made-up matches."""
FIRST_DAY = datetime(2026, 11, 20, 17, 0, tzinfo=UTC)
PRACTICE = 40
"""Matches that only test the map's areas, the site meter and similar rounds. Eight are too few for that. Fixed ahead: don't change it to get a result."""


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


def practice_fixtures() -> list[Fixture]:
    """The same pairs of teams over and over, on the days before the matches in the list."""
    pairs = list(combinations(range(len(TEAMS)), 2))
    return [
        Fixture(f"practice-{n}", "Practice", FIRST_DAY - timedelta(days=PRACTICE + 1 - n), pairs[(n - 1) % len(pairs)])
        for n in range(1, PRACTICE + 1)
    ]


def make(folder: Path, store: Store, progress: Progress, again: bool = False, map_file: Path | None = None) -> None:
    """Play and import all made-up matches, build their map, run the site meter and save the setups for similar rounds. Does nothing if all of it is already there.

    With `map_file`, they are played on that finished real map, which is copied instead of built. `store` must then hold no real
    matches, because the made-up ones would get mixed into the results of that map.
    """
    todo = fixtures()
    stamp = folder / "generator.txt"
    version = _version(map_file)
    fresh = not again and stamp.is_file() and stamp.read_text() == version
    progress.state = "running"
    try:
        if not fresh:
            shutil.rmtree(folder, ignore_errors=True)
            _write(todo, folder, progress, 0.45, map_file)
            for f in todo:  # they belong to the old matches
                store.win_chances(f"{f.series}-1").unlink(missing_ok=True)
        progress.share = 0.45
        games = _import_all(folder, store, progress, 0.45, again=not fresh)
        name = arena_on(map_file).name
        if map_file:
            _copy_map(map_file, name, store)
        build = not map_file and (not fresh or not store.has_map(name, MAP_FORMAT) or not store.has_drawing(name, DRAWING_FORMAT))
        anew = build or not fresh
        meter, alike = anew or not site_meter.is_done(games, store), anew or not similar.is_done(games, store)
        if meter or alike:
            extra = practice(folder, again, map_file)
            with ProcessPoolExecutor(_workers()) as pool:
                if build:
                    build_maps(games, folder, store, pool, lambda name, check: None, practice_rounds(extra, pool))
                if meter:
                    site_meter.run(games, store, pool, _workers(), extra)
                if alike:
                    similar.run(games, store, pool, _workers(), extra)
        stamp.write_text(version)
    except OSError as error:
        progress.state, progress.problem = "failed", f"The made-up matches could not be created: {error}"


def find_key_rounds(folder: Path, store: Store, again: bool = False, map_file: Path | None = None) -> dict | None:
    """Work out the win chance of the made-up matches, from made-up rounds only. Returns the test, or None if it is already there.

    Takes about a minute, because it plays hundreds of extra matches. So it runs after the matches can be opened.
    """
    games = read((folder, True)).usable(made_up=True)
    version, test = _version(map_file), store.win_test(MADE_UP)
    done = test.is_file() and read_json(test).get("version") == version and all(store.has_win_chances(g.id, win_chance.FORMAT) for g in games)
    if not games or not again and done or not all(store.has_game(g.id, GAME_FORMAT) for g in games):
        return None
    with ProcessPoolExecutor(_workers()) as pool:
        result = win_chance.run(games, store, pool, _workers(), play_extra(pool, map_file))
    write_json(test, result | {"version": version})
    return result


def practice(folder: Path, again: bool = False, map_file: Path | None = None) -> tuple[Store, list[Game]]:
    """The practice matches, played and imported if they are missing or old.

    They lie in their own folder next to the made-up matches in `folder`, imports included, so
    they are never in the match list or in the map.
    """
    own = folder.with_name("sample-practice")
    stamp = own / "generator.txt"
    version = _version(map_file)
    fresh = not again and stamp.is_file() and stamp.read_text() == version
    if not fresh:
        shutil.rmtree(own, ignore_errors=True)
        _write(practice_fixtures(), own, Progress(), 0, map_file)
    store = Store(own)
    games = _import_all(own, store, Progress(), 0, again=not fresh)
    stamp.write_text(version)
    return store, games


def practice_rounds(extra: tuple[Store, list[Game]], pool: Executor) -> list[Round]:
    """Rounds the made-up map was not built from, to test its areas."""
    store, games = extra
    return only_rounds(games, store, pool)


def _copy_map(map_file: Path, name: str, store: Store) -> None:
    """The map and its flat drawing, which lie next to each other like on the site."""
    for source, target in ((map_file, store.map(name)), (map_file.parents[1] / "drawings" / map_file.name, store.drawing(name))):
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)


def _write(todo: list[Fixture], folder: Path, progress: Progress, share: float, map_file: Path | None = None) -> None:
    """Play these matches and write their files with the two index files."""
    rows = _play_all(todo, folder, progress, share, map_file)
    write_table(folder / "meta" / "games.csv", [game for game, _ in rows])
    write_table(folder / "val" / "series.csv", [series for _, series in rows])


def _import_all(folder: Path, store: Store, progress: Progress, share: float, again: bool) -> list[Game]:
    games = read((folder, True)).usable(made_up=True)
    problems = []

    def done(game, report, problem) -> None:
        progress.share += share / len(games)
        if problem:
            problems.append(f"{game.id}: {problem}")

    import_many(games, folder, store, done, again=again, workers=_workers())
    if problems:
        raise OSError(problems[0])
    return games


def _play_all(todo: list[Fixture], folder: Path, progress: Progress, share: float, map_file: Path | None = None) -> list[tuple[dict, dict]]:
    rows = {}
    with ProcessPoolExecutor(min(_workers(), len(todo))) as pool:
        jobs = {pool.submit(play, f, folder, map_file): f for f in todo}
        for job in as_completed(jobs):
            rows[jobs[job].series] = job.result()
            progress.share += share / len(todo)
    return [rows[f.series] for f in todo]


def play(fixture: Fixture, folder: Path, map_file: Path | None = None) -> tuple[dict, dict]:
    """Play one match and write its files. Returns its rows for the two index files."""
    arena = arena_on(map_file)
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


def _version(map_file: Path | None = None) -> str:
    """Changes with the code of the generator, the map builder and the analysis, and with the real map, so old made-up files are replaced."""
    here = Path(__file__).parent
    files = [*sorted(here.glob("*.py")), *(p for part in ("maps", "analysis") for p in sorted((here.parent / part).glob("*.py")))]
    code = b"".join(p.read_bytes().replace(b"\r\n", b"\n") for p in files) + (map_file.read_bytes() if map_file else b"")
    return hashlib.sha256(code).hexdigest()
