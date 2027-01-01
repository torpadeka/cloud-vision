"""What the site meter may know about an attack at one moment: only what was recorded by then."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from ..catalog import Game
from ..maps import file as map_file_of
from ..maps.areas import site_of
from ..maps.file import GameMap
from ..store import Store, read_json
from ..timeline import death, last_seen

TIMES = range(0, 61, 5)
"""Seconds after the barriers drop at which the meter has a value."""
BEFORE_PLANT = 3
"""Seconds. Later than this before the plant, the models don't learn, because the site is in plain view."""

UTILITY = (
    "dark-cover poison-cloud sky-smoke nebula nova-pulse cloudburst ruse cyber-cage high-tide cove stars",  # smoke
    "recon-bolt haunt owl-drone prowler trailblazer wingman seize spycam",  # info
    "paranoia blindside flashpoint fault-line aftershock relay-bolt flash/drive curveball leer guiding-light blast-pack paint-shells "
    "tailwind updraft fast-lane high-gear gravity-well hot-hands incendiary snake-bite frag/ment shock-bolt nanoswarm boom-bot",  # hit
    "shrouded-step gatecrash rendezvous fakeout",  # move
)
GROUP = {ability: number for number, group in enumerate(UTILITY) for ability in group.split()}
NO_WAY = 999.0
"""Meters. Stands in for a site that can't be reached on foot."""


@dataclass(frozen=True)
class Attack:
    """One round as the meter reads it. `inputs` and `counts` hold one row for each of the first moments in `TIMES`."""

    game: str
    series: str
    number: int
    site: int | None
    """Which site the spike went to, or None without a plant position."""
    shown: int
    """How many moments get a value: those before the plant and before the round is decided."""
    learns: int
    """How many moments the models learn from. None without a plant position."""
    inputs: list[list[float]]
    counts: list[list[float]]


def moment(rnd: dict, team_of: dict[str, str], gm: GameMap, t: float) -> tuple[list[float], list[float]]:
    """The inputs of the meter and of the counting model at time T.

    Utility is placed where its caster was last recorded when casting. The cast's own position
    is not used, because the importer works it out with a sample from after the cast.
    """
    team = {info["side"]: tid for tid, info in rnd["teams"].items()}
    attackers = [p for p in rnd["positions"] if team_of[p] == team["attack"]]
    defenders = [p for p in rnd["positions"] if team_of[p] == team["defense"]]
    alive = [p for p in attackers if death(rnd, p, t) is None]
    spots = [spot for p in alive if (spot := last_seen(rnd, p, t))]
    sites = len(gm.areas.sites)

    in_place, near = np.zeros(len(gm.places)), np.zeros(sites)
    walks = []
    for spot in spots:
        if (place := gm.place_number(*spot)) is not None:
            in_place[place] += 1
        meters = gm.areas.meters(*spot)
        walks.append(np.where(np.isfinite(meters), meters, NO_WAY))
        near[int(np.argmin(walks[-1]))] += 1
    closest = np.full((sites, 5), np.nan)
    mean = np.full(sites, np.nan)
    if walks:
        sorted_walks = np.sort(np.array(walks[:5]).T, axis=1)
        closest[:, : sorted_walks.shape[1]] = sorted_walks
        mean = np.nanmean(closest, axis=1)

    used = np.zeros((len(UTILITY), sites))
    for cast in rnd["casts"]:
        if -3 <= cast["t"] <= t and cast["player"] in attackers and cast["ability"] in GROUP and (spot := last_seen(rnd, cast["player"], cast["t"])):
            used[GROUP[cast["ability"]], int(np.argmin(gm.areas.meters(*spot)))] += 1

    attack, defense = rnd["teams"][team["attack"]], rnd["teams"][team["defense"]]
    inputs = [
        t, attack["loadout"], defense["loadout"], attack["buy"] == "pistol",
        len(alive), sum(death(rnd, p, t) is None for p in defenders),
        *in_place, *closest.ravel(), *mean, *used.ravel(),
    ]
    return [float(v) for v in inputs], [float(t), *near.tolist()]


def read_attacks(map_root: Path, games_root: Path, map_file: str, games: Sequence[Game]) -> list[Attack]:
    """Every round with positions in these imported games. Runs in another process, so it must stay a top-level function."""
    store = Store(games_root)
    gm = map_file_of.load(Store(map_root), map_file)
    names = gm.areas.names
    found = []
    for game in games:
        match = read_json(store.game(game.id))
        team_of = {p["id"]: p["team"] for p in match["players"]}
        for rnd in match["rounds"]:
            if not any(rnd["positions"].values()):
                continue
            plant = rnd["plant"]
            name = site_of(gm.areas.sites, plant and plant["pos"])
            shown = sum(t < rnd["decided"] and (not plant or t < plant["t"]) for t in TIMES)
            learns = 0 if name is None else sum(t <= plant["t"] - BEFORE_PLANT for t in TIMES)
            rows = [moment(rnd, team_of, gm, t) for t in TIMES[: max(shown, learns)]]
            found.append(Attack(
                game.id, game.series, rnd["n"], None if name is None else names.index(name), shown, learns,
                [inputs for inputs, _ in rows], [counts for _, counts in rows],
            ))
    return found
