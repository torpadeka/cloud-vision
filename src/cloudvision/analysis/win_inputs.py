"""What the win chance may know about a round at one moment: only what had happened by then."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from ..catalog import Game
from ..store import Store, read_json

TICK = 5
"""Seconds. Between kills the models also learn from the clock. Without it, they misjudge a spike that is about to explode."""
ATTACKERS, DEFENDERS, PLANTED, SINCE_PLANT, TIME, ATTACK_LOADOUT, DEFENSE_LOADOUT = range(7)
"""The columns of the inputs."""


@dataclass(frozen=True)
class Step:
    """One thing that changed a round."""

    t: float
    kind: str
    """kill, plant, defuse or revive"""
    player: str | None
    """Who did it. None if the data doesn't say who planted."""
    victim: str | None = None


@dataclass(frozen=True)
class RoundRows:
    """A round as the models read it. `start` has one row, the others one for each step."""

    number: int
    attack_won: bool
    steps: list[Step]
    start: np.ndarray
    before: np.ndarray
    after: np.ndarray
    over: np.ndarray
    """True for steps that ended the round, so there is nothing left to estimate."""
    clock: np.ndarray


@dataclass(frozen=True)
class GameRows:
    game: str
    series: str
    map_file: str
    rounds: list[RoundRows]


def read_round(rnd: dict, team_of: dict[str, str]) -> RoundRows | None:
    """None for a round that was given away when the barriers dropped."""
    if rnd["decided"] <= 0:
        return None
    team = {info["side"]: tid for tid, info in rnd["teams"].items()}
    alive = {side: sum(team_of[p] == tid for p in rnd["positions"]) for side, tid in team.items()}
    side_of = {p: "attack" if team_of[p] == team["attack"] else "defense" for p in rnd["positions"]}
    loadouts = [rnd["teams"][team[side]]["loadout"] for side in ("attack", "defense")]
    planted: float | None = None

    def row(t: float) -> list[float]:
        return [alive["attack"], alive["defense"], planted is not None, 0 if planted is None else t - planted, t, *loadouts]

    start, before, after, over, clock = [row(0)], [], [], [], []
    steps, tick = [], TICK
    for step in steps_of(rnd):
        if over and over[-1]:
            break
        while tick < step.t:
            clock.append(row(tick))
            tick += TICK
        steps.append(step)
        before.append(row(step.t))
        if step.kind == "kill":
            alive[side_of[step.victim]] -= 1
        elif step.kind == "revive":
            alive[side_of[step.victim]] += 1
        elif step.kind == "plant":
            planted = step.t
        after.append(row(step.t))
        over.append(step.kind == "defuse" or not alive["defense"] or (not alive["attack"] and planted is None))
    while tick < rnd["decided"]:
        clock.append(row(tick))
        tick += TICK
    return RoundRows(rnd["n"], rnd["winner"] == team["attack"], steps, *map(_table, (start, before, after)), np.array(over, bool), _table(clock))


def steps_of(rnd: dict) -> list[Step]:
    """Everything that changed the round before it was decided, in order."""
    steps = [Step(k["t"], "kill", k["killer"], k["victim"]) for k in rnd["kills"]]
    steps += [Step(r["t"], "revive", r["by"], r["player"]) for r in rnd["revives"]]
    steps += [Step(rnd[what]["t"], what, rnd[what]["player"]) for what in ("plant", "defuse") if rnd[what]]
    return sorted((s for s in steps if s.t <= rnd["decided"]), key=lambda s: s.t)


def _table(rows: list[list[float]]) -> np.ndarray:
    return np.array(rows, np.float32).reshape(-1, 7)


def read_match(match: dict, map_file: str) -> GameRows:
    team_of = {p["id"]: p["team"] for p in match["players"]}
    rounds = [rows for rnd in match["rounds"] if (rows := read_round(rnd, team_of))]
    return GameRows(match["id"], match["seriesId"], map_file, rounds)


def read_games(root: Path, games: Sequence[Game]) -> list[GameRows]:
    """Every round of these imported games. Runs in another process, so it must stay a top-level function."""
    store = Store(root)
    return [read_match(read_json(store.game(g.id)), g.map_file) for g in games]
