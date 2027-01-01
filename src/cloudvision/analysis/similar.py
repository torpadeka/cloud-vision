"""Rounds in which other teams stood in nearly the same places 10 seconds in, and how those ended.

The rule is in docs/haven-rules.md. One file for each map file holds the setups of its rounds, and the test that says
whether they can be trusted. Nothing here says what a team will do.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Sequence
from concurrent.futures import Executor
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from scipy.optimize import linear_sum_assignment

from ..catalog import Game
from ..importer.build import FORMAT as GAME_FORMAT
from ..maps import file as map_file_of
from ..maps.areas import Site, site_of
from ..maps.check import BETTER, FEWEST_ROUNDS
from ..maps.file import GameMap
from ..maps.positions import EARLY
from ..maps.versions import map_of
from ..store import Store, read_json, write_json
from ..timeline import last_seen
from . import plans

FORMAT = 1
NEARBY = 1500
"""Rounds with the closest team center. Only these are paired player by player, which is the slow part."""
CAP = 40.0
"""Meters. One player who is far off should not decide how alike two setups are."""
TOTALS = 50
LOST, WON = 4, 2
NEAREST = 15
"""Rounds that vote on the plant site in the test."""

Read = tuple[str, dict, list[dict]]
"""The ID of a game, its date and teams, and its setups."""


@dataclass(frozen=True)
class Side:
    """All setups of one side, as arrays, so a search takes a few milliseconds."""

    ids: list[str]
    team: list[str]
    game: np.ndarray
    """Number of the game of each setup."""
    won: np.ndarray
    spots: np.ndarray
    """Meters, five players for each setup."""
    centers: np.ndarray
    played: dict[str, list[int]]
    """The numbers of the games of each team."""

    def without(self, team: str) -> np.ndarray:
        """True for setups of games in which this team did not play. Its opponents in those games go too."""
        return ~np.isin(self.game, self.played.get(team, []))


@dataclass(frozen=True)
class Index:
    games: dict[str, dict]
    test: dict | None
    sides: dict[str, Side]

    @classmethod
    def of(cls, saved: dict) -> Index:
        numbers = {game: n for n, game in enumerate(saved["games"])}
        played: dict[str, list[int]] = {}
        for game, n in numbers.items():
            for team in saved["games"][game]["teams"]:
                played.setdefault(team["id"], []).append(n)
        sides = {}
        for side in plans.SIDES:
            rounds = [r for r in saved["rounds"] if r["side"] == side]
            spots = np.array([r["spots"] for r in rounds], float).reshape(-1, 5, 2) / 100
            sides[side] = Side(
                [r["id"] for r in rounds], [r["team"] for r in rounds], np.array([numbers[_game_of(r["id"])] for r in rounds], int),
                np.array([r["won"] for r in rounds], bool), spots, spots.mean(axis=1), played,
            )
        return cls(saved["games"], saved["test"], sides)


def _game_of(round_id: str) -> str:
    return round_id.rpartition(":")[0]


def read_match(match: dict, sites: Sequence[Site] = ()) -> Read:
    """The setup of each team in each gun round where all five of its players were seen by 10 seconds.

    A player who died before that counts where they died. `site` is where the spike went, for the test only.
    """
    team_of = {p["id"]: p["team"] for p in match["players"]}
    teams = [{"id": t["id"], "name": t["name"], "agents": [p["agent"] for p in match["players"] if p["team"] == t["id"]]} for t in match["teams"]]
    setups = []
    for rnd in match["rounds"]:
        plant = rnd["plant"]["pos"] if rnd["plant"] else None
        site = site_of(sites, plant[:2] if plant else None)
        for team, info in rnd["teams"].items():
            if info["buy"] != "gun":
                continue
            spots = [last_seen(rnd, p, EARLY) for p in rnd["positions"] if team_of[p] == team]
            if len(spots) != 5 or None in spots:
                continue
            setups.append({
                "id": rnd["id"], "team": team, "side": info["side"], "won": rnd["winner"] == team,
                "spots": [[round(x), round(y)] for x, y in spots], "site": site,
            })
    return match["id"], {"date": match["date"], "teams": teams}, setups


def build(name: str, read: Sequence[Read], test: dict | None) -> dict:
    """The file of one map file. The games are in date order, so that ties always fall the same way."""
    read = sorted(read, key=lambda r: (r[1]["date"], r[0]))
    return {
        "format": FORMAT, "map": name, "test": test, "games": {game: info for game, info, _ in read},
        "rounds": [{k: s[k] for k in ("id", "team", "side", "won", "spots")} for _, _, setups in read for s in setups],
    }


def _apart(spots: np.ndarray, others: np.ndarray) -> np.ndarray:
    """Average meters per player between one setup and each other one, with the best pairing and no player above `CAP`."""
    cost = np.minimum(np.linalg.norm(spots[None, :, None, :] - others[:, None, :, :], axis=3), CAP)
    paired = np.array([linear_sum_assignment(one)[1] for one in cost], int).reshape(-1, 5, 1)
    # Rounded, so that the same pairs added up in another order are a tie.
    return (np.take_along_axis(cost, paired, axis=2).sum(axis=(1, 2)) / 5).round(6)


def search(side: Side, spots: np.ndarray, left: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """The setups that `left` allows, closest first, and how far apart each is."""
    some = np.flatnonzero(left)
    far = np.linalg.norm(side.centers[some] - spots.mean(axis=0), axis=1)
    some = some[np.argsort(far, kind="stable")[:NEARBY]]
    apart = _apart(spots, side.spots[some])
    order = np.lexsort((some, apart))
    return some[order], apart[order]


def tested(read: Sequence[Read], pool: Executor, workers: int) -> dict:
    """Whether the closest attack rounds end on the same site. The search is the app's own, but only among rounds with a known plant site."""
    known = [(game, info, [s for s in setups if s["side"] == "attack" and s["site"]]) for game, info, setups in read]
    known.sort(key=lambda r: (r[1]["date"], r[0]))
    side = Index.of(build("", known, None)).sides["attack"]
    planted = [s["site"] for _, _, setups in known for s in setups]
    jobs = [pool.submit(_guess, side, planted, range(n, len(planted), workers)) for n in range(workers)]
    counted = [one for job in jobs for one in job.result()]
    site, base = Counter(sorted(truth for truth, _ in counted)).most_common(1)[0] if counted else (None, 0)
    return {"rounds": len(counted), "agree": sum(truth == said for truth, said in counted), "site": site, "base": base}


def _guess(side: Side, planted: list[str], queries: range) -> list[tuple[str, str]]:
    """The true site and the one most of the closest rounds went to. Runs in another process, so it must stay a top-level function."""
    found = []
    for query in queries:
        left = side.without(side.team[query])
        if left.sum() < NEAREST:
            continue
        order, _ = search(side, side.spots[query], left)
        # On a tie, the site that appears closest first wins.
        found.append((planted[query], Counter(planted[i] for i in order[:NEAREST]).most_common(1)[0][0]))
    return found


def passes(test: dict) -> bool:
    # In whole numbers, so that rounding can't decide at the limit.
    return test["rounds"] >= FEWEST_ROUNDS and (test["agree"] - test["base"]) * 100 >= round(BETTER * 100) * test["rounds"]


def why_off(map_file: str, index: Index | None) -> str | None:
    """Why there are no similar rounds on this map, for the app's pages. None if there are."""
    name = map_of(map_file)
    title = name.capitalize()
    if index is None:
        return f"Similar rounds were not tested on {title} yet. Run: uv run cloudvision similar-rounds {name}"
    test = index.test
    if passes(test):
        return None
    if test["rounds"] < FEWEST_ROUNDS:
        return f"Similar rounds are off on {title}. Too few rounds could test whether they end on the same plant site."
    return (
        f"Similar rounds are off on {title}. The {NEAREST} closest attack rounds agreed on the planted site in {test['agree'] / test['rounds']:.1%} of {test['rounds']} rounds. "
        f"Always guessing {test['site']} would be right in {test['base'] / test['rounds']:.1%}, and similar rounds need to beat that by {BETTER * 100:.0f} points."
    )


def found(index: Index, setup: dict) -> dict:
    """The rounds of other teams that were closest to this setup, and how they went for the team that stood there."""
    side = index.sides[setup["side"]]
    left = side.without(setup["team"])
    order, apart = search(side, np.array(setup["spots"], float) / 100, left)
    closest = order[:TOTALS]

    def near(won: bool, most: int) -> list[dict]:
        rows = []
        for i, far in [(i, far) for i, far in zip(order.tolist(), apart.tolist(), strict=True) if side.won[i] == won][:most]:
            game = index.games[_game_of(side.ids[i])]
            teams = sorted(game["teams"], key=lambda t: t["id"] != side.team[i])
            rows.append({"round": side.ids[i], "apart": round(far, 1), "date": game["date"], "teams": teams})
        return rows

    return {
        "from": setup["id"], "closest": len(closest), "closestLost": int((~side.won[closest]).sum()), "teams": len({side.team[i] for i in closest}),
        "usual": {"rounds": int(left.sum()), "lost": int((~side.won[left]).sum())},
        "lost": near(False, LOST), "won": near(True, WON),
    }


def of_match(match: dict, map_file: str, index: Index | None) -> dict:
    """Everything the page of one match shows about similar rounds."""
    why = why_off(map_file, index)
    setups = [] if why else read_match(match)[2]
    return {
        "format": FORMAT, "id": match["id"], "why": why, "test": index.test if index else None,
        "rounds": [found(index, s) | {"team": s["team"], "side": s["side"]} for s in setups],
    }


def of_plans(matches: list[dict], team: str, map_file: str, game_map: GameMap | None, index: Index | None) -> dict:
    """For the scouting report: similar rounds for each of the team's plans in gun rounds, from its most typical round."""
    matches = sorted(matches, key=lambda m: (m["date"], m["id"]))
    why = plans.why_off(matches[0]["map"], game_map) or why_off(map_file, index)
    return {
        "format": FORMAT, "team": team, "games": [m["id"] for m in matches], "why": why, "test": index.test if index else None,
        "plans": [] if why else _plans(matches, team, map_file, game_map, index),
    }


def _plans(matches: list[dict], team: str, map_file: str, game_map: GameMap, index: Index) -> list[dict]:
    setups = {s["id"]: s for m in matches for s in read_match(m)[2] if s["team"] == team}
    played = [p for m in matches for p in plans.read_match(m, map_file, game_map.areas) if p.buy == "gun" and p.team == team]
    rows = []
    for side in plans.SIDES:
        names = Counter(p.plan for p in played if p.side == side)
        for name in sorted(names, key=lambda n: (-names[n], n)):
            mine = [setups[p.id] for p in played if p.side == side and p.plan == name and p.id in setups]
            if not mine:
                continue
            spots = np.array([s["spots"] for s in mine], float) / 100
            # The first of the smallest is the earliest round.
            typical = mine[int(np.argmin([_apart(one, spots).sum().round(6) for one in spots]))]
            rows.append(found(index, typical) | {"side": side, "plan": name})
    return rows


def run(games: Sequence[Game], store: Store, pool: Executor, workers: int, practice: tuple[Store, Sequence[Game]] | None = None) -> dict:
    """Save the setups of one map file with their test, and return the test.

    Takes all games of the map file, and reads those that are imported. The map must be built. With `practice`, the
    test uses only those games, because the others are too few for it. The saved setups are still those of `games`.
    """
    name = games[0].map_file
    sites = map_file_of.load(store, name).areas.sites
    own = _read_all(store, games, sites, pool)
    test = tested(_read_all(*practice, sites, pool) if practice else own, pool, workers)
    write_json(store.similar_index(name), build(name, own, test))
    return test


def _read_all(store: Store, games: Sequence[Game], sites: list[Site], pool: Executor) -> list[Read]:
    paths = [store.game(g.id) for g in games if store.has_game(g.id, GAME_FORMAT)]
    return list(pool.map(_read, paths, [sites] * len(paths), chunksize=4))


def _read(path: Path, sites: list[Site]) -> Read:
    """Runs in another process, so it must stay a top-level function."""
    return read_match(read_json(path), sites)


def is_done(games: Sequence[Game], store: Store) -> bool:
    return store.has_similar_index(games[0].map_file, FORMAT)
