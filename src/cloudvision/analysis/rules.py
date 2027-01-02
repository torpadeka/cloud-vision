"""Is there anything that helps against a plan for every team? Most of what looks like it is chance, so a rule has to pass a test.

The matches of each map are split into an older and a newer half. A rule passes only if what it says held in both, and if
the newer half alone makes chance unlikely. Then it has to pass again among rounds with a similar difference in money:
an Operator, for example, is mostly bought by the team that has more of it. And because many things are tested, the proof
has to be strong enough for all of them together. Nothing is learned from either half. The method and all results are in
the design of `add-counter-tips`.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable, Sequence
from concurrent.futures import Executor
from dataclasses import dataclass
from pathlib import Path
from statistics import NormalDist

import numpy as np

from ..catalog import Game
from ..maps.file import load
from ..maps.versions import map_of
from ..store import Store, read_json
from .beaten import NUMBER, OTHER, TYPES, Seen, enough, read_match, site_of_plan, things
from .plans import why_off

FORMAT = 1
CHANCE = 0.05
"""How likely chance alone may let a rule through, over everything that is tested."""
RANGE = NormalDist().inv_cdf(1 - CHANCE / 2)
"""Standard errors on each side, for a 95% range."""
FEWEST = 100
"""Rounds with and without it that a map needs, or its direction is a coin flip."""
SHUFFLES = 500
AT_ONCE = 50
"""Games read by one process before it reports back."""
MONEY = 5
"""Equally large groups of rounds, by how much richer the other team was."""

Group = tuple[str, str, list[Seen]]
"""Map file, series and rounds of one game, or of several in the same series."""


@dataclass(frozen=True)
class Rows:
    """Rounds of one side, one per row."""

    side: str
    """Of the team whose plan it was."""
    actions: list[str]
    maps: list[str]
    map_of: np.ndarray
    series_of: np.ndarray
    newer: np.ndarray
    beaten: np.ndarray
    money: np.ndarray
    """The group by money of each round, from 0 to MONEY - 1."""
    did: np.ndarray
    """Rows x actions."""


def actions(side: str) -> list[str]:
    """What is tested. Attackers who go for one site make it clear which site counts. Otherwise it is any site."""
    return [*(["near-2"] if side == "attack" else []), "near-3", *TYPES, "setup", "operator"]


TESTED = sum(len(actions(side)) for side in OTHER)
STRICT = NormalDist().inv_cdf(1 - CHANCE / 2 / TESTED)
"""Like RANGE, for everything that is tested together."""


def did(one: Seen, action: str, sites: list[str]) -> bool:
    if action == "operator":
        return one.operator
    kind, _, least = action.partition("-")
    return any(one.near[s] >= int(least) if kind == "near" else (kind, s) in one.did for s in sites)


def counts(one: Seen) -> bool:
    """Both teams had guns and nobody was dead at 20 seconds. Otherwise money and early kills would pass as a rule."""
    return one.buy == one.enemy_buy == "gun" and one.even


def rows(groups: Sequence[Group], dates: dict[str, str], sites: dict[str, list[str]], side: str) -> Rows:
    maps = sorted({g[0] for g in groups})
    series = sorted({g[1] for g in groups}, key=lambda s: (dates[s], s))
    newer = set()
    for map_file in maps:
        here = [s for s in series if any(g[0] == map_file and g[1] == s for g in groups)]
        newer |= {(map_file, s) for s in here[(len(here) + 1) // 2 :]}
    names = actions(side)
    found = []
    for map_file, one_series, rounds in groups:
        for one in rounds:
            if one.side != side or not counts(one):
                continue
            site = site_of_plan(one.plan, sites[map_file])
            if side == "attack" and not site:
                continue
            at = [site] if site else sites[map_file]
            found.append((maps.index(map_file), series.index(one_series), (map_file, one_series) in newer, not one.won, one.richer, [did(one, a, at) for a in names]))
    column = list(zip(*found, strict=True)) or [[]] * 6
    richer = np.array(column[4], float)
    limits = np.quantile(richer, np.arange(1, MONEY) / MONEY) if len(richer) else []
    return Rows(
        side, names, maps, np.array(column[0], int), np.array(column[1], int), np.array(column[2], bool), np.array(column[3], bool),
        np.searchsorted(limits, richer, side="right"), np.array(column[5], bool).reshape(len(found), len(names)),
    )


def difference(table: Rows, beaten: np.ndarray, use: np.ndarray, money: bool = False) -> tuple[np.ndarray, np.ndarray]:
    """How much more often the plan was beaten with each action than without it, and the standard error.

    Rounds are only compared within a map, because some maps are easier to defend, and with `money` also within a group by
    money. Rounds of a series are no separate proof, so the error counts whole series.
    """
    like = table.map_of * MONEY + table.money if money else table.map_of
    map_of, series_of, done, lost = like[use], table.series_of[use], table.did[use].astype(float), beaten[use].astype(float)
    maps, teams = len(table.maps) * (MONEY if money else 1), int(table.series_of.max(initial=0)) + 1

    def per_map(values: np.ndarray) -> np.ndarray:
        total = np.zeros((maps, values.shape[1]))
        np.add.at(total, map_of, values)
        return total

    with_it, without = per_map(done), per_map(1 - done)
    both = (with_it > 0) & (without > 0)
    weight = np.where(both, with_it * without / np.maximum(with_it + without, 1), 0)
    share = weight / np.maximum(weight.sum(0), 1e-9)
    won_with = per_map(done * lost[:, None]) / np.maximum(with_it, 1)
    won_without = per_map((1 - done) * lost[:, None]) / np.maximum(without, 1)
    pull = share[map_of] * (done * (lost[:, None] - won_with[map_of]) / np.maximum(with_it, 1)[map_of] - (1 - done) * (lost[:, None] - won_without[map_of]) / np.maximum(without, 1)[map_of])
    by_series = np.zeros((teams, done.shape[1]))
    np.add.at(by_series, series_of, pull)
    return (share * (won_with - won_without)).sum(0), np.sqrt((by_series**2).sum(0))


@dataclass(frozen=True)
class Halves:
    older: np.ndarray
    newer: np.ndarray
    error: np.ndarray

    @property
    def passed(self) -> np.ndarray:
        return (self.older > 0) & (self.newer - STRICT * self.error > 0)


def halves(table: Rows, beaten: np.ndarray, money: bool) -> Halves:
    return Halves(difference(table, beaten, ~table.newer, money)[0], *difference(table, beaten, table.newer, money))


def judge(table: Rows) -> dict:
    """Every action with its numbers, and how many would pass by chance."""
    found = [halves(table, table.beaten, money) for money in (False, True)]
    random = np.random.default_rng(0)
    chance = []
    for _ in range(SHUFFLES):
        mixed = table.beaten.copy()
        for m in range(len(table.maps)):
            for half in (False, True):
                here = np.flatnonzero((table.map_of == m) & (table.newer == half))
                mixed[here] = mixed[random.permutation(here)]
        chance.append(int((halves(table, mixed, False).passed & halves(table, mixed, True).passed).sum()))
    return {
        "side": table.side, "maps": len({map_of(name) for name in table.maps}), "rounds": len(table.beaten), "newer": int(table.newer.sum()), "byChance": sum(chance) / SHUFFLES,
        "actions": [_result(table, n, action, *found) for n, action in enumerate(table.actions)],
    }


def _result(table: Rows, n: int, action: str, plain: Halves, money: Halves) -> dict:
    ok = bool(plain.passed[n] and money.passed[n])

    def numbers(one: Halves) -> dict:
        new, far = float(one.newer[n]), RANGE * float(one.error[n])
        return {"older": float(one.older[n]), "newer": new, "range": [new - far, new + far], "passed": bool(one.passed[n])}

    def count(rows: np.ndarray) -> dict:
        done = table.did[rows, n]
        lost = table.beaten[rows]
        return {"with": [int((lost & done).sum()), int(done.sum())], "without": [int((lost & ~done).sum()), int((~done).sum())]}

    maps = {name: count(table.map_of == m) for m, name in enumerate(table.maps)}
    return {
        "id": action, "passed": ok, "all": numbers(plain), "likeMoney": numbers(money),
        **count(np.ones(len(table.beaten), bool)),
        "maps": maps, "holdsOn": [name for name, one in maps.items() if ok and holds(one)],
    }


def holds(one: dict) -> bool:
    (beaten, rounds), (other, rest) = one["with"], one["without"]
    return min(rounds, rest) >= FEWEST and beaten * rest > other * rounds


def text(side: str, one: dict) -> str:
    """With both counts, and only what happened. It doesn't say that it works."""
    they, winner = ("defenders", "defense") if side == "attack" else ("attackers", "attack")
    kind, _, least = one["id"].partition("-")
    place = "the site" if side == "attack" else "a site"
    against = "without"
    if kind == "near":
        what, against = f"{NUMBER[int(least)].lower()} or more {they} near {place} at 10 seconds", "with fewer"
    elif kind == "operator":
        what = f"an Operator on {winner}"
    elif kind == "setup":
        what = f"utility used near {place} before the barriers dropped"
    else:
        what = f"{TYPES[kind].lower()} used near {place} in the first 20 seconds"
    (beaten, rounds), (other, others) = one["with"], one["without"]
    return f"With {what}, {winner} won {beaten / rounds:.0%} of rounds, against {other / others:.0%} {against} ({rounds + others:,} rounds)."


def add(found: dict, tested: dict | None, map_file: str, sites: list[str]) -> dict:
    """Put the rules that hold on this map under the plans they were tested for. If nothing passed on any map, say that."""
    sides = {one["side"]: one for one in tested["sides"]} if tested else {}
    for tip in found["tips"]:
        tip |= {"rules": [], "noRule": None}
        side = sides.get(tip["side"])
        if not side or not side["rounds"] or tip["buy"] != "gun" or (tip["side"] == "attack" and not site_of_plan(tip["plan"], sites)):
            continue
        passed = [one for one in side["actions"] if one["passed"]]
        tip["rules"] = [text(tip["side"], one) for one in passed if map_file in one["holdsOn"]]
        if not passed:
            they = "defenders" if tip["side"] == "attack" else "attackers"
            tip["noRule"] = f"We tested {len(side['actions'])} things that {they} do early, in {side['rounds']:,} gun rounds on {side['maps']} maps. None of them held up as a general rule."
    return found


def run(games: Sequence[Game], dates: dict[str, str], store: Store, pool: Executor) -> dict:
    """Test everything on all these games. Maps without plans are left out."""
    by_map: dict[str, list[Game]] = defaultdict(list)
    for game in games:
        by_map[game.map_file].append(game)
    sites, off, jobs = {}, {}, []
    for map_file, here in sorted(by_map.items()):
        game_map = load(store, map_file)
        if why := why_off(here[0].map, game_map):
            off[map_file] = why
            continue
        sites[map_file] = game_map.areas.names
        jobs += [pool.submit(_read, store.root, map_file, here[n : n + AT_ONCE]) for n in range(0, len(here), AT_ONCE)]
    groups = [group for job in jobs for group in job.result()]
    return {
        "format": FORMAT, "games": len(groups), "off": off,
        "sides": [judge(rows(groups, dates, sites, side)) for side in ("attack", "defense")], "teams": per_team(groups, dates, sites),
    }


def _read(root: Path, map_file: str, games: list[Game]) -> list[Group]:
    store = Store(root)
    areas = load(store, map_file).areas
    return [(map_file, game.series, read_match(read_json(store.game(game.id)), map_file, areas)) for game in games]


# What the counts of a single team are worth

OFTEN, MORE = 0.60, 0.15
"""A finding was there in most of the beaten rounds, and clearly more often than when the plan worked."""
GROUP_SHUFFLES = 50


def per_team(groups: Iterable[Group], dates: dict[str, str], sites: dict[str, list[str]]) -> dict:
    """Looks for what one team's beaten rounds have in common, as a coach would, and how much of it is chance."""
    plans: dict[tuple, list[tuple[str, Seen]]] = defaultdict(list)
    for map_file, series, rounds in groups:
        for one in rounds:
            if one.buy == "gun":
                plans[map_file, one.team, one.side, one.plan].append(((dates[series], series), one))
    random = np.random.default_rng(0)
    used, found, by_chance, held, older = [], 0, 0, 0, 0
    for (map_file, _, side, plan), seen in sorted(plans.items()):
        seen.sort(key=lambda s: (s[0], s[1].game, s[1].n))
        rounds = [one for _, one in seen]
        if not _both(rounds):
            continue
        used.append(len(rounds))
        done = np.array([[test(one) for *_, test in things(side, plan, sites[map_file])] for one in rounds], float)
        lost = np.array([not one.won for one in rounds])
        found += int(_findings(done, lost).sum())
        by_chance += sum(int(_findings(done, random.permutation(lost)).sum()) for _ in range(GROUP_SHUFFLES))
        series = sorted({s for s, _ in seen})
        old = np.array([s in series[: (len(series) + 1) // 2] for s, _ in seen])
        if all(_both([one for one, o in zip(rounds, old, strict=True) if o == half]) for half in (True, False)):
            picked = _findings(done[old], lost[old])
            older += int(picked.sum())
            held += int((_more(done[~old], lost[~old]) > 0)[picked].sum())
    return {"groups": len(used), "usual": int(np.median(used)) if used else 0, "findings": found, "byChance": by_chance / GROUP_SHUFFLES, "older": older, "held": held}


def _both(rounds: list[Seen]) -> bool:
    return enough(rounds) and sum(one.won for one in rounds) >= 6


def _more(done: np.ndarray, lost: np.ndarray) -> np.ndarray:
    return done[lost].mean(0) - done[~lost].mean(0)


def _findings(done: np.ndarray, lost: np.ndarray) -> np.ndarray:
    return (done[lost].mean(0) >= OFTEN) & (_more(done, lost) >= MORE)
