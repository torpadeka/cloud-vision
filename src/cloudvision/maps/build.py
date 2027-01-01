"""Builds the file of a map from all its games: shape, sites, areas, place names and tests."""

from __future__ import annotations

from collections.abc import Callable, Iterable
from concurrent.futures import Executor
from pathlib import Path

import numpy as np

from ..catalog import Game
from ..store import Store, write_json
from . import check, flat, places
from .areas import Areas, Ground, find_sites, learn
from .file import pack
from .places import Place
from .positions import Positions, Round, collect
from .shape import Shape, build
from .versions import map_of

Done = Callable[[str, dict], None]
"""Gets the name of the map file and its test results, plus `movedAfter`: the last day before an area changed."""


def build_maps(games: Iterable[Game], source: Path, store: Store, pool: Executor, done: Done, unseen: list[Round] | None = None) -> None:
    """Build every map, in every version, that these games were played on. The games must be imported already.

    With `unseen`, the areas are tested on these rounds of other games. Otherwise the newest games test them.
    """
    by_map: dict[str, list[Game]] = {}
    for g in games:
        by_map.setdefault(g.map_file, []).append(g)
    jobs = []
    for name in sorted(by_map, key=lambda m: -len(by_map[m])):
        found = collect(by_map[name], source, store, pool)
        jobs.append((name, pool.submit(finish, name, found, store.root, unseen)))
    for name, job in jobs:
        done(name, job.result())


def finish(name: str, positions: Positions, root: Path, unseen: list[Round] | None = None) -> dict:
    """Everything after reading. Runs in another process, so it must stay a top-level function."""
    store = Store(root)
    made_up = all(g.made_up for g in positions.games)
    if made_up:
        positions.casts = np.concatenate([positions.casts, _walkabout(name, len(positions.games))])
    shape = build(positions.casts, positions.seen)
    sites = find_sites(name, positions.rounds)
    ground = Ground(shape)
    areas = learn(name, positions.rounds, sites, ground)
    moved, after = check.moved(positions)
    results = _checks(name, positions, shape, areas, unseen) | {"movedArea": moved}
    write_json(store.map(name), pack(name, made_up, len(positions.games), shape, areas, results))
    known = known_places(name, store, made_up)
    write_json(store.drawing(name), flat.pack(name, made_up, shape, sites, known))
    if known:
        write_json(store.places(name), {"format": 1, "map": name, **places.by_square(known, ground)})
    return results | {"movedAfter": after}


def _walkabout(name: str, first_game: int) -> np.ndarray:
    from ..sample import arena, walkabout

    return walkabout.walkabout(arena.ARENAS[name](), first_game)


def known_places(name: str, store: Store, made_up: bool) -> list[Place]:
    if made_up:
        from ..sample.arena import NAMES
        from ..sample.grid_file import grid_xyz

        spots = {place: grid_xyz((*at, 0.0)) for place, at in NAMES.get(name, {}).items()}
        return [Place(place, (at["x"], at["y"])) for place, at in spots.items()]
    return places.load(store, map_of(name))


def _checks(name: str, positions: Positions, shape: Shape, areas: Areas, unseen: list[Round] | None) -> dict:
    height = check.heights(positions)
    area = check.areas(name, positions, shape) if unseen is None else check.areas_on(areas, unseen)
    floor = ~np.isnan(shape.floor)
    return {
        "heldBack": height.games,
        "onFloor": round(height.on_floor, 4),
        "onOwnSquare": round(height.own_square, 4),
        "within30cm": round(height.within, 4),
        "guessedFloor": round(float((shape.guessed[floor] > 0).mean()), 3) if floor.any() else 1.0,
        "guessedSeen": round(_guessed_seen(positions, shape), 3),
        "changedArea": check.changed(positions),
        "use3d": height.passed,
        "why2d": height.why_2d(len(positions.games)),
        "areaRounds": area.rounds,
        "areaHit": round(area.hit, 3),
        "areaBase": round(area.base, 3),
        "areaLearned": round(area.learned, 3),
        "usePlans": area.passed and len(areas.sites) >= 2,
    }


def _guessed_seen(positions: Positions, shape: Shape) -> float:
    """Share of players' 2D positions that stand on a guessed height."""
    i, j = np.floor((positions.seen[:, :2] - shape.origin) / 50).astype(int).T
    ok = (i >= 0) & (i < shape.floor.shape[0]) & (j >= 0) & (j < shape.floor.shape[1])
    ok[ok] = ~np.isnan(shape.floor[i[ok], j[ok]])
    return float((shape.guessed[i[ok], j[ok]] > 0).mean()) if ok.any() else 0.0
