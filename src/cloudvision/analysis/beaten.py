"""How a plan was beaten: the rounds to watch, and what the other team did in them.

Every fact has two counts: how often it happened when the plan was beaten, and when it worked. They never say why a
round was won. The tests behind that are in the design of `add-counter-tips`.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from math import ceil
from statistics import median

from ..abilities import ABILITIES
from ..maps.areas import Areas
from ..maps.file import GameMap
from ..maps.positions import EARLY
from ..timeline import death, where
from . import plans
from .operator import OPERATOR
from .players import enemy_kills
from .utility import EARLY as FIRST_SECONDS

FORMAT = 2
ROUNDS, GAMES = 6, 2
"""Facts need this many beaten rounds, from this many games."""
WATCH = 4
SHOWN = 6
"""Facts about what they did. The list is sorted, so the rest happened less often."""
LINKED = 30
"""Rounds. A fact with more has no list of them, because nobody opens so many together."""
TYPES = {"smoke": "Smoke", "flash": "Flash", "stun": "Stun", "recon": "Recon", "damage": "Damage utility", "trap": "Trap", "wall": "Wall"}
"""Utility that the other team has to deal with. Moves, heals and ultimates say little about a place."""
REASONS = {
    "opponentEliminated": "Everyone on one team was eliminated", "bombDefused": "The spike was defused",
    "bombExploded": "The spike exploded", "timeExpired": "The time ran out",
}
NUMBER = {2: "Two", 3: "Three"}
OTHER = {"attack": "defense", "defense": "attack"}


@dataclass(frozen=True, slots=True)
class Seen:
    """One team's plan in one round, and what the other team did."""

    id: str
    game: str
    date: str
    n: int
    team: str
    side: str
    buy: str
    plan: str
    won: bool
    sides: tuple[dict, dict]
    """Name and agents of this team, then of the other one."""
    near: dict[str, int]
    """How many of the other team were alive near each site at 10 seconds."""
    did: frozenset[tuple[str, str]]
    """What they used near a site early, as (type, site). "setup" is before the barriers dropped."""
    operator: bool
    first_kill: float | None
    """When the other team got the first kill of the round, or None if it didn't."""
    planted: bool
    reason: str
    enemy_buy: str
    richer: int
    """How much more the other team's loadout was worth."""
    even: bool
    """All ten players were alive at 20 seconds."""


def read_match(match: dict, map_file: str, areas: Areas) -> list[Seen]:
    """Every round in which a team's plan is known."""
    team_of = {p["id"]: p["team"] for p in match["players"]}
    ids = [t["id"] for t in match["teams"]]
    shown = {t["id"]: {"id": t["id"], "name": t["name"], "agents": [p["agent"] for p in match["players"] if p["team"] == t["id"]]} for t in match["teams"]}
    rounds = {r["id"]: r for r in match["rounds"]}
    found = []
    for played in plans.read_match(match, map_file, areas):
        rnd = rounds[played.id]
        other = next(t for t in ids if t != played.team)
        enemies = [p for p in rnd["positions"] if team_of[p] == other]
        kills = enemy_kills(rnd)
        found.append(Seen(
            id=played.id, game=match["id"], date=match["date"], n=rnd["n"], team=played.team, side=played.side, buy=played.buy, plan=played.plan, won=played.won,
            sides=(shown[played.team], shown[other]),
            near=_near(rnd, enemies, OTHER[played.side], areas), did=_used(rnd, set(enemies), OTHER[played.side], areas),
            operator=any(OPERATOR in rnd["gear"].get(p, {"items": ()})["items"] for p in enemies),
            first_kill=kills[0]["t"] if kills and team_of[kills[0]["killer"]] == other else None,
            planted=bool(rnd["plant"]), reason=rnd["endReason"],
            enemy_buy=rnd["teams"][other]["buy"], richer=rnd["teams"][other]["loadout"] - rnd["teams"][played.team]["loadout"],
            even=len(rnd["positions"]) == 10 and all(death(rnd, p, FIRST_SECONDS) is None for p in rnd["positions"]),
        ))
    return found


def _near(rnd: dict, players: list[str], side: str, areas: Areas) -> dict[str, int]:
    near = dict.fromkeys(areas.names, 0)
    for player in players:
        at = where(rnd, player, EARLY)
        # A dead player counts for a plan, because it is where they went. Here they can't defend anything.
        if at.pos and at.kind != "dead" and (site := areas.of(side, *at.pos)) in near:
            near[site] += 1
    return near


def _used(rnd: dict, players: set[str], side: str, areas: Areas) -> frozenset[tuple[str, str]]:
    found = set()
    for cast in rnd["casts"]:
        kind = ABILITIES[cast["ability"]]["type"] if cast["ability"] in ABILITIES else None
        if cast["player"] not in players or kind not in TYPES or not cast["pos"] or cast["t"] >= FIRST_SECONDS or cast["t"] > rnd["decided"]:
            continue
        if (site := areas.of(side, *cast["pos"][:2])) in areas.names:
            found.add(("setup" if cast["t"] < 0 else kind, site))
    return frozenset(found)


def of_match(match: dict, map_file: str, game_map: GameMap | None, own: dict[str, list[Seen]], missing: dict[str, int], everyone: Callable[[], Iterable[Seen]]) -> dict:
    """A tip for every plan that the two teams used in their game sets.

    `own` has the rounds of each team's game set, and `missing` how many of its games are not imported. `everyone` reads
    all games on this version of the map. That takes long, so it is only called if a team's own rounds are too few.
    """
    why = plans.why_off(match["map"], game_map)
    if why:
        return {"format": FORMAT, "id": match["id"], "why": why, "tips": []}
    groups: dict[tuple, list[Seen]] = defaultdict(list)
    for team, rounds in own.items():
        for one in rounds:
            groups[team, one.side, one.buy, one.plan].append(one)
    alike: dict[tuple, list[Seen]] | None = None
    tips = []
    for (team, side, buy, plan), rounds in sorted(groups.items(), key=lambda g: (g[0][0], plans.SIDES.index(g[0][1]), plans.BUYS.index(g[0][2]), g[0][3])):
        others = []
        if not enough(rounds):
            if alike is None:
                alike = defaultdict(list)
                for one in everyone():
                    alike[one.side, one.buy, one.plan].append(one)
            others = [one for one in alike[side, buy, plan] if one.team != team]
        tips.append({"team": team, "side": side, "buy": buy, "plan": plan, "missing": missing.get(team, 0)} | tip(match["id"], rounds, others, game_map.areas.names))
    return {"format": FORMAT, "id": match["id"], "why": None, "tips": tips}


def enough(rounds: Iterable[Seen]) -> bool:
    beaten = [one for one in rounds if not one.won]
    return len(beaten) >= ROUNDS and len({one.game for one in beaten}) >= GAMES


def tip(match_id: str, own: list[Seen], others: list[Seen], sites: list[str]) -> dict:
    """One plan of one team. All rounds have the same side, kind of buy and plan."""
    mine = _newest([one for one in own if not one.won])
    source, pool = ("team", own) if enough(own) else ("others", others) if enough(others) else (None, [*own, *others])
    beaten, worked = _newest([one for one in pool if not one.won]), [one for one in pool if one.won]
    return {
        "here": sorted((one.id for one in mine if one.game == match_id), key=lambda i: int(i.rpartition(":")[2])),
        "elsewhere": [one.id for one in mine if one.game != match_id],
        "source": source, "beaten": len(beaten), "games": len({one.game for one in beaten}), "worked": len(worked),
        "did": _did(beaten, worked, sites) if source else [],
        "ended": _ended(beaten, worked) if source else [],
        "watch": [{"round": one.id, "date": one.date, "teams": list(one.sides)} for one in (_pick(beaten) if source else beaten)],
    }


def _newest(rounds: list[Seen]) -> list[Seen]:
    return sorted(rounds, key=lambda one: (one.date, one.game, one.n), reverse=True)


def _pick(newest: list[Seen]) -> list[Seen]:
    """The newest round of each game, then second ones only if there are too few games."""
    turn: dict[str, int] = defaultdict(int)
    order = []
    for place, one in enumerate(newest):
        order.append((turn[one.game], place))
        turn[one.game] += 1
    return _newest([newest[place] for _, place in sorted(order)[:WATCH]])


def site_of_plan(plan: str, sites: list[str]) -> str | None:
    """The one site that attackers go for. Every other plan leaves it open."""
    return next((s for s in sites if plan in (f"Group up toward {s}", f"Lean {s}")), None)


def _did(beaten: list[Seen], worked: list[Seen], sites: list[str]) -> list[dict]:
    """What the other team did, the most frequent first. Not the largest difference: that mostly picks chance."""
    return _facts(things(beaten[0].side, beaten[0].plan, sites), beaten, worked)[:SHOWN]


def things(side: str, plan: str, sites: list[str]) -> list[tuple[str, str, Callable[[Seen], bool]]]:
    """Everything that is counted about the other team, as ID, sentence and test."""
    they = "defenders" if side == "attack" else "attackers"
    site = site_of_plan(plan, sites)
    asked = []
    for s in [site] if site else sites:
        for least in (2, 3) if site else (3,):
            asked.append((f"near-{s}-{least}", f"{NUMBER[least]} or more {they} near {s} at 10 seconds", lambda one, s=s, least=least: one.near[s] >= least))
        asked += [(f"{kind}-{s}", f"{name} used near {s} in the first 20 seconds", lambda one, key=(kind, s): key in one.did) for kind, name in TYPES.items()]
        asked.append((f"setup-{s}", f"Utility used near {s} before the barriers dropped", lambda one, key=("setup", s): key in one.did))
    asked.append(("operator", "One of them started with an Operator", lambda one: one.operator))
    return asked


def _ended(beaten: list[Seen], worked: list[Seen]) -> list[dict]:
    """Part of winning a round, so none of this is something to try."""
    they = "defenders" if beaten[0].side == "attack" else "attackers"
    times = [one.first_kill for one in beaten if one.first_kill is not None]
    asked = [("planted", "The spike was planted", lambda one: one.planted)]
    if times:
        asked.insert(0, ("first-kill", f"The {they} got the first kill (when beaten, half of them {_when(median(times))})", lambda one: one.first_kill is not None))
    asked += [(reason, text, lambda one, reason=reason: one.reason == reason) for reason, text in REASONS.items()]
    return _facts(asked, beaten, worked)


def _when(t: float) -> str:
    """A median, so it says "half" and not "usually": the times can be far apart."""
    return "before the barriers dropped" if t < 0 else f"within {ceil(t)} s"


def _facts(asked: list[tuple[str, str, Callable[[Seen], bool]]], beaten: list[Seen], worked: list[Seen]) -> list[dict]:
    found = []
    for name, text, test in asked:
        rounds = [one.id for one in beaten if test(one)]
        if not rounds:
            continue
        good = sum(test(one) for one in worked)
        found.append({
            "id": name, "text": text, "beaten": len(rounds), "worked": good,
            "same": bool(worked) and just_as_common(len(rounds), len(beaten), good, len(worked)),
            "rounds": rounds if len(rounds) <= LINKED else [],
            # A drill still needs two replay examples when the full list is too long to link.
            "examples": rounds[:2],
        })
    return sorted(found, key=lambda f: -f["beaten"])


def just_as_common(beaten: int, of_beaten: int, worked: int, of_worked: int) -> bool:
    """Less apart than a single beaten round would change, or than 5 points."""
    # In whole numbers, so that rounding can't decide at the limit.
    apart, all_of = abs(beaten * of_worked - worked * of_beaten), of_beaten * of_worked
    return apart < of_worked or apart * 20 < all_of
