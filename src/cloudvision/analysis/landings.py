"""What is known about where each throw of a match landed.

No file records a landing. A throw shows the first of these that is known: a landing that someone confirmed by hand, an estimated
area around the people it hurt, or the label of its ability. Estimates from similar throws are not in here yet.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from statistics import median
from typing import NamedTuple

from ..abilities import ABILITIES
from ..confirmed import Saved
from ..timeline import on_map
from .lineups import limits_of, nearest

FORMAT = 1
RADIUS = 500
"""Of the area around the victims, in centimeters."""
FIRST_HITS = 0.8
"""Only victims this soon after the first hit count for the area. Later ones may have run on."""
SAME_BURN = 1.0
"""Hits with shorter breaks than this come from one throw. Without this, somebody who runs through one molly would seem to be hurt by two."""
APART = 2 * RADIUS
"""Hits further from each other than this don't fit into one area, so they are never put into one."""

LIMITS = {
    "aftershock": 12, "armageddon": 12, "frag-ment": 12, "guided-salvo": 12, "hot-hands": 12, "incendiary": 12, "mosh-pit": 12, "nanoswarm": 90,
    "orbital-strike": 12, "paint-shells": 12, "razorvine": 180, "shock-bolt": 8, "snake-bite": 12,
}
"""The abilities whose damage shows where they were, and how many seconds after the throw it can start. Checked on real throws, see the design of `add-utility-3d`."""
WAITING = {"nanoswarm", "razorvine"}
"""They lie there until the player sets them off, so the latest throw says nothing. The one aimed closest to the victim is taken."""


FLIGHT = {"guided-salvo": 1.7, "nanoswarm": 1.4, "paint-shells": 1.8, "razorvine": 1.5, "shock-bolt": 0.7}
"""Seconds before the first real one hurt anybody, for those a player can have out several times. A later throw was still in the air."""


def find(match: dict, confirmed: Sequence[Saved] = ()) -> dict:
    """One label for every throw, by round and by the throw's ID. `confirmed` are the landings marked by hand on this version of the map."""
    return {"format": FORMAT, "id": match["id"], "rounds": {str(rnd["n"]): of_round(rnd, confirmed) for rnd in match["rounds"]}}


def of_round(rnd: dict, confirmed: Sequence[Saved] = ()) -> dict[str, dict]:
    areas, hurt, unexplained = _hurt(rnd)
    entries = _confirmed(rnd["casts"], confirmed)
    return {
        cast["id"]: _label(cast, entries.get(cast["id"]), hurt.get(cast["id"], []), areas.get(cast["id"]), (cast["player"], cast["ability"]) in unexplained)
        for cast in rnd["casts"]
    }


def _label(cast: dict, entry: Saved | None, hits: list[dict], area: list[int] | None, maybe_hurt: bool) -> dict:
    """The first of these that is known about the throw."""
    if entry:
        return entry.shown() | {"hurt": _victims(hits)}
    if area:
        return {"label": "estimated_area", "at": area, "radius": RADIUS}
    # An estimate from similar throws (#24) belongs here.
    # An ability that is newer than the list has no label of its own.
    label = ABILITIES[cast["ability"]]["landing"] if cast["ability"] in ABILITIES else "unknown"
    return {"label": label, "hurtNobody": True} if label == "unknown" and cast["ability"] in LIMITS and not maybe_hurt else {"label": label}


class _Stance(NamedTuple):
    pos: list[float] | None
    view: list[float] | None


def _confirmed(casts: list[dict], confirmed: Sequence[Saved]) -> dict[str, Saved]:
    """The landing marked by hand for each throw that has one."""
    found = {}
    for ability in {one.ability for one in confirmed}:
        own = [c for c in casts if c["ability"] == ability]
        entries = nearest([_Stance(c["pos"], c["view"]) for c in own], [one for one in confirmed if one.ability == ability], limits_of(ability))
        found |= {c["id"]: entry for c, entry in zip(own, entries, strict=True) if entry}
    return found


def _victims(hits: list[dict]) -> list[dict]:
    """Who was hurt, in the order they were first hit, each with all their damage from the throw."""
    total: dict[str, float] = {}
    for hit in sorted(hits, key=lambda h: h["t"]):
        total[hit["to"]] = total.get(hit["to"], 0) + hit["amount"]
    return [{"player": player, "amount": round(amount, 1)} for player, amount in total.items()]


def _hurt(rnd: dict) -> tuple[dict[str, list[int]], dict[str, list[dict]], set[tuple]]:
    """The middle of the first victims of each throw that hurt someone, and all its hits. Then whose abilities did damage that fits no throw."""
    damage = [hit for hit in rnd["damage"] if hit["with"] in LIMITS]
    areas: dict[str, list[int]] = {}
    hurt: dict[str, list[dict]] = {}
    unexplained = {_source(hit) for hit in damage if not _has_place(hit)}
    for hits in _burns([hit for hit in damage if _has_place(hit)]):
        own = [c for c in rnd["casts"] if (c["player"], c["ability"]) == _source(hits[0])]
        again = [c for c in own if c["id"] in areas and hits[0]["t"] - c["t"] <= LIMITS[c["ability"]] and math.dist(areas[c["id"]], hits[0]["pos"]) <= APART]
        if again:  # somebody came back into the same one
            hurt[min(again, key=lambda c: (math.dist(areas[c["id"]], hits[0]["pos"]), -c["t"]))["id"]] += hits
        elif cast := _thrown([c for c in own if c["id"] not in areas], hits[0]):
            first = [hit["pos"] for hit in hits if hit["t"] - hits[0]["t"] <= FIRST_HITS]
            areas[cast["id"]] = [round(median(axis)) for axis in zip(*first, strict=True)]
            hurt[cast["id"]] = list(hits)
        else:
            unexplained.add(_source(hits[0]))
    return areas, hurt, unexplained


def _source(hit: dict) -> tuple:
    return hit["from"], hit["with"]


def _has_place(hit: dict) -> bool:
    """Not in Iso's arena, which is far away from every map."""
    return bool(hit["pos"]) and on_map(*hit["pos"])


def _burns(damage: list[dict]) -> list[list[dict]]:
    """Hits by one player's ability without a break and close to each other, in time order."""
    burns: list[list[dict]] = []
    for hit in sorted(damage, key=lambda d: d["t"]):
        going_on = [b for b in burns if _source(b[0]) == _source(hit) and hit["t"] - b[-1]["t"] < SAME_BURN and math.dist(b[-1]["pos"], hit["pos"]) <= APART]
        if going_on:
            min(going_on, key=lambda b: math.dist(b[-1]["pos"], hit["pos"])).append(hit)
        else:
            burns.append([hit])
    return burns


def _thrown(casts: list[dict], hit: dict) -> dict | None:
    """Which of these throws caused this hit, or None if none fits."""
    fit = [c for c in casts if 0 <= hit["t"] - c["t"] <= LIMITS[hit["with"]]]
    fit = [c for c in fit if hit["t"] - c["t"] >= FLIGHT.get(hit["with"], 0)] or fit
    if hit["with"] in WAITING:
        return min(fit, key=lambda c: (_off_aim(c, hit["pos"]), -c["t"]), default=None)
    return max(fit, key=lambda c: c["t"], default=None)


def _off_aim(cast: dict, pos: list[float]) -> float:
    """How far this spot is from the aim, in degrees to either side. A throw without a recorded aim comes last."""
    if not cast["pos"] or not cast["view"]:
        return math.inf
    spot = math.atan2(pos[1] - cast["pos"][1], pos[0] - cast["pos"][0])
    return abs(math.degrees(math.remainder(spot - math.atan2(cast["view"][1], cast["view"][0]), math.tau)))
