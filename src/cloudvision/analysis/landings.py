"""What is known about where each throw of a match landed.

No file records a landing. Every throw has the label of its ability, and one that hurt someone has an estimated area around the victims instead.
`confirmed` and estimates from similar throws are not in here yet.
"""

from __future__ import annotations

import math
from statistics import median

from ..abilities import ABILITIES

FORMAT = 1
RADIUS = 500
"""Of the area around the victims, in centimeters."""
FIRST_HITS = 0.8
"""Only victims this soon after the first hit count for the area. Later ones may have run on."""
SAME_BURN = 1.0
"""Hits with shorter breaks than this come from one throw. Without this, somebody who runs through one molly would seem to be hurt by two."""

LIMITS = {
    "aftershock": 12, "armageddon": 12, "frag-ment": 12, "guided-salvo": 12, "hot-hands": 12, "incendiary": 12, "mosh-pit": 12, "nanoswarm": 90,
    "orbital-strike": 12, "paint-shells": 12, "razorvine": 180, "shock-bolt": 8, "snake-bite": 12,
}
"""The abilities whose damage shows where they were, and how many seconds after the throw it can start. Checked on real throws, see the design of `add-utility-3d`."""
WAITING = {"nanoswarm", "razorvine"}
"""They lie there until the player sets them off, so the latest throw says nothing. The one aimed closest to the victim is taken."""


def find(match: dict) -> dict:
    """One label for every throw, by round and by the throw's ID."""
    return {"format": FORMAT, "id": match["id"], "rounds": {str(rnd["n"]): of_round(rnd) for rnd in match["rounds"]}}


def of_round(rnd: dict) -> dict[str, dict]:
    hurt = _hurt(rnd)
    return {cast["id"]: _label(cast, hurt.get(cast["id"])) for cast in rnd["casts"]}


def _label(cast: dict, area: list[int] | None) -> dict:
    if area:
        return {"label": "estimated_area", "at": area, "radius": RADIUS}
    # An ability that is newer than the list has no label of its own.
    label = ABILITIES[cast["ability"]]["landing"] if cast["ability"] in ABILITIES else "unknown"
    return {"label": label, "hurtNobody": True} if label == "unknown" and cast["ability"] in LIMITS else {"label": label}


def _hurt(rnd: dict) -> dict[str, list[int]]:
    """The middle of the first victims of each throw that hurt someone."""
    found: dict[str, list[int]] = {}
    for hits in _burns(rnd["damage"]):
        cast = _thrown(rnd["casts"], hits[0])
        if cast and cast["id"] not in found:
            first = [hit["pos"] for hit in hits if hit["t"] - hits[0]["t"] <= FIRST_HITS]
            found[cast["id"]] = [round(median(axis)) for axis in zip(*first, strict=True)]
    return found


def _burns(damage: list[dict]) -> list[list[dict]]:
    """Hits by one player's ability without a break, in time order."""
    burns: list[list[dict]] = []
    last: dict[tuple, list[dict]] = {}
    for hit in sorted((d for d in damage if d["with"] in LIMITS and d["pos"]), key=lambda d: d["t"]):
        key = hit["from"], hit["with"]
        if key in last and hit["t"] - last[key][-1]["t"] < SAME_BURN:
            last[key].append(hit)
        else:
            last[key] = [hit]
            burns.append(last[key])
    return burns


def _thrown(casts: list[dict], hit: dict) -> dict | None:
    """The throw that caused this hit, or None if no throw fits."""
    fit = [c for c in casts if (c["player"], c["ability"]) == (hit["from"], hit["with"]) and 0 <= hit["t"] - c["t"] <= LIMITS[hit["with"]]]
    if hit["with"] in WAITING:
        return min(fit, key=lambda c: (_off_aim(c, hit["pos"]), -c["t"]), default=None)
    return max(fit, key=lambda c: c["t"], default=None)


def _off_aim(cast: dict, pos: list[float]) -> float:
    """How far this spot is from the aim, in degrees to either side. A throw without a recorded aim comes last."""
    if not cast["pos"] or not cast["view"]:
        return math.inf
    spot = math.atan2(pos[1] - cast["pos"][1], pos[0] - cast["pos"][0])
    return abs(math.degrees(math.remainder(spot - math.atan2(cast["view"][1], cast["view"][0]), math.tau)))
