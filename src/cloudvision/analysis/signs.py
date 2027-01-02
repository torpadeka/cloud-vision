"""Early signs: lineups that were often followed by the same plan, over several games of one team.

The rule is in docs/haven-rules.md. A sign says what happened in the games that were counted, not what will happen.
"""

from __future__ import annotations

from ..abilities import ABILITIES
from ..maps.file import GameMap
from ..maps.positions import EARLY
from . import plans

LATEST = 8.0
"""A sign's usual time, in seconds after the barriers drop."""
TIMES, SHARE, MOST = 4, 0.6, 3


def of_team(lineups: dict, matches: list[dict], map_file: str, game_map: GameMap | None) -> dict:
    """The team's plans in gun rounds of these matches, each with its signs. `lineups` is what the same matches gave."""
    why = plans.why_off(matches[0]["map"], game_map)
    if why:
        return {"why": why, "sites": [], "groups": []}
    in_order = sorted(matches, key=lambda m: (m["date"], m["id"]))
    played = [p for m in in_order for p in plans.read_match(m, map_file, game_map.areas) if p.team == lineups["team"] and p.buy == "gun"]
    groups = plans.count(played)
    plan_of = {p.id: p.plan for p in played}
    for group in groups:
        for plan in group["plans"]:
            plan["signs"] = find(lineups, group["side"], plan["name"], plan_of)
    return {"why": None, "sites": game_map.areas.names, "groups": groups}


def find(lineups: dict, side: str, plan: str, plan_of: dict[str, str], *, for_tip: bool = False) -> list[dict]:
    """The signs of one plan, the one it followed most often first. `plan_of` has the gun rounds whose plan is known."""
    found = []
    for ability in lineups["abilities"]:
        if ability["side"] != side:
            continue
        for number, spot in enumerate(ability["spots"], 1):
            first: dict[str, float] = {}
            for throw in spot["throws"]:
                if throw["round"] in plan_of:
                    first[throw["round"]] = min(throw["t"], first.get(throw["round"], throw["t"]))
            followed = [r for r in first if plan_of[r] == plan]
            if spot["t"] > LATEST or len(followed) < TIMES or len(followed) < SHARE * len(first):
                continue
            sign = {
                "player": ability["player"], "agent": ability["agent"], "ability": ability["ability"],
                "spot": number,
                "rounds": list(first),
                "followed": followed,
                # The rule looks at the usual time only. In these rounds it came after the moment that decides the plan.
                "late": [r for r, t in first.items() if t > EARLY],
            }
            if for_tip:
                # A cue needs a location and must precede the plan. Link the actual
                # first cast in each example, not the typical time for the spot.
                if sign["late"] or not spot["place"] or ability["ability"] not in ABILITIES or not ability["agent"]:
                    continue
                sign["place"] = spot["place"]
                sign["times"] = {r: first[r] for r in followed[:2]}
            found.append(sign)
    return sorted(found, key=lambda s: (-len(s["followed"]), len(s["rounds"])))[:MOST]
