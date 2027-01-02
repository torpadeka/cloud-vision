"""What a team did 10 seconds into a round, by where its five players stood, and how often.

A plan is always something a team did. Nothing here says what a team will do.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass

from ..maps.areas import BETWEEN, Areas
from ..maps.check import BETTER, FEWEST_ROUNDS
from ..maps.file import GameMap
from ..maps.positions import EARLY
from ..timeline import where

FORMAT = 1
SIDES = ("attack", "defense")
BUYS = ("gun", "low", "pistol")


@dataclass(frozen=True)
class Played:
    """One team in one round."""

    id: str
    map_file: str
    team: str
    side: str
    buy: str
    won: bool
    plan: str
    """In the words the page shows."""


def tested(areas: Areas) -> list[str]:
    """The sites an attacking plan can name. Haven has no plan for B."""
    return ["A", "C"] if areas.map == "haven" else areas.names


def name(side: str, places: list[str], areas: Areas) -> str:
    """The plan of five players, from the area of each. Haven's rules are in docs/haven-rules.md."""
    here = Counter(places)
    if side == "attack":
        for site in tested(areas):
            if here[site] >= 4:
                return f"Group up toward {site}"
            if here[site] == 3:
                return f"Lean {site}"
        return "Spread out"
    if areas.map == "haven":
        a, b, c = here["A"], here["B"], here["C"]
        if (a, c) == (2, 2):
            return "Balanced" if b == 1 else "One floating"
        return {(3, 2): "Heavy A", (2, 3): "Heavy C"}.get((a, c), "Other shapes")
    shape = "-".join(str(here[site]) for site in areas.names)
    return f"{shape}, {here[BETWEEN]} between" if here[BETWEEN] else shape


def read_match(match: dict, map_file: str, areas: Areas) -> list[Played]:
    """The plan of both teams in every round. Left out if one of the five players has no known place."""
    team_of = {p["id"]: p["team"] for p in match["players"]}
    found = []
    for rnd in match["rounds"]:
        for team, info in rnd["teams"].items():
            # For a dead player, this is where they died.
            spots = [where(rnd, p, EARLY).pos for p in rnd["positions"] if team_of[p] == team]
            if len(spots) != 5 or None in spots:
                continue
            plan = name(info["side"], [areas.of(info["side"], *spot) for spot in spots], areas)
            found.append(Played(rnd["id"], map_file, team, info["side"], info["buy"], rnd["winner"] == team, plan))
    return found


def count(played: Iterable[Played]) -> list[dict]:
    """How often each team used each plan, and the rounds. Sides, round types and versions of a map are never mixed."""
    groups: dict[tuple, list[Played]] = {}
    for one in played:
        groups.setdefault((one.map_file, one.team, one.side, one.buy), []).append(one)
    found = []
    for map_file, team, side, buy in sorted(groups, key=lambda g: (g[0], g[1], SIDES.index(g[2]), BUYS.index(g[3]))):
        rounds = groups[map_file, team, side, buy]
        plans: dict[str, list[Played]] = {}
        for one in rounds:
            plans.setdefault(one.plan, []).append(one)
        found.append({
            "mapFile": map_file, "team": team, "side": side, "buy": buy, "rounds": len(rounds),
            "plans": [
                {"name": plan, "rounds": [one.id for one in used], "won": [one.id for one in used if one.won]}
                for plan, used in sorted(plans.items(), key=lambda p: (-len(p[1]), p[0]))
            ],
        })
    return found


def why_off(name: str, game_map: GameMap | None) -> str | None:
    """Why there are no plans on this map, for the app's pages. None if there are."""
    title = name.capitalize()
    if game_map is None:
        return f"Plans need the map of {title}, and it is not built yet."
    check = game_map.check
    if check["usePlans"]:
        return None
    if check["areaRounds"] < FEWEST_ROUNDS:
        return f"Plans are off on {title}. Too few rounds could test which site each part of the map belongs to."
    return (
        f"Plans are off on {title}. Where attackers stood early matched the planted site in {check['areaHit']:.1%} of {check['areaRounds']} rounds. "
        f"Always naming the same site would be right in {check['areaBase']:.1%}, and plans need to beat that by {BETTER * 100:.0f} points."
    )


def of_match(match: dict, map_file: str, game_map: GameMap | None) -> dict:
    """Everything the page of one match shows about plans."""
    why = why_off(match["map"], game_map)
    return {
        "format": FORMAT,
        "id": match["id"],
        "why": why,
        "sites": [] if why else game_map.areas.names,
        "groups": [] if why else count(read_match(match, map_file, game_map.areas)),
    }
