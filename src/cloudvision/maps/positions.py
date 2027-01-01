"""Where players stood on one map, collected from many games.

Ability files give the exact 3D position of whoever used an ability. Match files give the
position of every living player, but only in 2D. Nothing else is used to build a map.
"""

from __future__ import annotations

from collections.abc import Iterable
from concurrent.futures import Executor
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import orjson

from ..catalog import Game
from ..importer.feed import lines
from ..store import Store, read_json
from ..timeline import where

EARLY = 10.0
"""Seconds after the barriers drop. Plans are read from where everyone stands at this moment."""


@dataclass
class Round:
    """What the area rules learn from: who stood where early on, and where the spike went."""

    game: int
    attack: list[tuple[float, float]]
    defense: list[tuple[float, float]]
    plant: tuple[float, float] | None
    gun: bool
    """Both teams bought guns, and it is not a pistol round."""
    teams: dict[str, str] = field(default_factory=dict)
    """Side to team ID."""
    winner: str = ""


@dataclass
class Positions:
    games: list[Game]
    """Oldest first. The numbers in the arrays below point into this list."""
    casts: np.ndarray
    """x, y, z, speed in x, y and z, game. In cm and cm per second."""
    seen: np.ndarray
    """x, y, game."""
    rounds: list[Round]

    def only(self, games: set[int]) -> Positions:
        """The same, from some of the games."""
        keep = np.array(sorted(games), np.float32)
        return Positions(
            self.games,
            self.casts[np.isin(self.casts[:, 6], keep)],
            self.seen[np.isin(self.seen[:, 2], keep)],
            [r for r in self.rounds if r.game in games],
        )

    @property
    def used(self) -> list[int]:
        """Games that have any position."""
        return sorted({int(g) for g in np.unique(self.casts[:, 6])} | {r.game for r in self.rounds})


def collect(games: Iterable[Game], source: Path, store: Store, pool: Executor) -> Positions:
    """Read all games of one map. They must be imported already."""
    games = sorted(games, key=lambda g: (g.date, g.id))
    parts = list(pool.map(_read, games, [source] * len(games), [store.root] * len(games), chunksize=4))
    casts, seen, rounds = [], [], []
    for n, (cast, spots, found) in enumerate(parts):
        casts.append(np.column_stack([cast, np.full(len(cast), n, np.float32)]))
        seen.append(np.column_stack([spots, np.full(len(spots), n, np.float32)]))
        for r in found:
            r.game = n
        rounds += found
    return Positions(games, np.concatenate(casts), np.concatenate(seen), rounds)


def only_rounds(games: Iterable[Game], store: Store, pool: Executor) -> list[Round]:
    """Just the rounds of these imported games, without the exact positions that shape a map."""
    return [r for found in pool.map(_read_rounds, [store.game(g.id) for g in games], chunksize=4) for r in found]


def _read_rounds(path: Path) -> list[Round]:
    """Runs in another process, so it must stay a top-level function."""
    match = read_json(path)
    team = {p["id"]: p["team"] for p in match["players"]}
    return [_round(r, team) for r in match["rounds"]]


def _read(game: Game, source: Path, root: Path) -> tuple[np.ndarray, np.ndarray, list[Round]]:
    """Runs in another process, so it must stay a top-level function."""
    match = read_json(Store(root).game(game.id))
    team = {p["id"]: p["team"] for p in match["players"]}
    spots = [s[1:3] for r in match["rounds"] for samples in r["positions"].values() for s in samples]
    seen = np.unique(np.array(spots, np.float32).reshape(-1, 2), axis=0)
    return _cast_frames(source, game), seen, [_round(r, team) for r in match["rounds"]]


def _cast_frames(source: Path, game: Game) -> np.ndarray:
    """The two recorded moments around every cast. The estimate between them is left out."""
    found = set()
    path = source / "val-ability-supplements" / f"{game.series}.jsonl.zst"
    for line in lines(path, game.game_id.encode()):
        row = orjson.loads(line)
        if row["game_id"] != game.game_id:
            continue
        for frame in (row["frame_before"], row["frame_after"]):
            if frame and frame.get("position") and frame.get("velocity"):
                p, v = frame["position"], frame["velocity"]
                found.add((p["x"], p["y"], p["z"], v["x"], v["y"], v["z"]))
    return np.array(sorted(found), np.float32).reshape(-1, 6)


def _round(r: dict, team: dict[str, str]) -> Round:
    sides = {info["side"]: team for team, info in r["teams"].items()}
    early: dict[str, list] = {"attack": [], "defense": []}
    for player in r["positions"]:
        spot = where(r, player, EARLY).pos
        if spot is not None:
            early[r["teams"][team[player]]["side"]].append(spot)
    plant = r.get("plant") or {}
    return Round(
        game=0,
        attack=early["attack"],
        defense=early["defense"],
        plant=tuple(plant["pos"]) if plant.get("pos") else None,
        gun=all(info["buy"] == "gun" for info in r["teams"].values()),
        teams=sides,
        winner=r["winner"],
    )
