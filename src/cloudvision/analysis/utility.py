"""Which utility each player used, from where and when, and how much damage it did.

A place is always where the player stood. No file records where an ability landed, or who was flashed.
"""

from __future__ import annotations

from collections.abc import Callable

from ..abilities import ABILITIES

FORMAT = 1
EARLY = 20.0
"""Seconds after the barriers drop."""
PARTS = ("before", "early", "later", "planted")
"""Before the barriers drop, the first 20 seconds, up to the plant, and after the plant."""

Place = Callable[[float, float], str | None]
"""The name of a place on the map, or None if it has none."""


def count(match: dict, place: Place | None) -> dict:
    """Everything the page of one match shows about utility. Without `place`, the map is not built and no place has a name."""
    return {"format": FORMAT, "id": match["id"], "hasPlaces": place is not None, "rows": _rows(match, place), "damage": _damage(match)}


def part_of(rnd: dict, t: float) -> str:
    plant = rnd["plant"]
    if t < 0:
        return "before"
    if plant and t >= plant["t"]:
        return "planted"
    return "early" if t < EARLY else "later"


def _rows(match: dict, place: Place | None) -> list[dict]:
    """One row for each team, side, player, ability, place and part of the round. The one used in the most rounds comes first."""
    team_of = {p["id"]: p["team"] for p in match["players"]}
    played: dict[tuple[str, str], int] = {}
    throws: dict[tuple, list[dict]] = {}
    for rnd in match["rounds"]:
        side_of = {player: rnd["teams"][team_of[player]]["side"] for player in rnd["positions"]}
        for player, side in side_of.items():
            played[player, side] = played.get((player, side), 0) + 1
        for cast in rnd["casts"]:
            player = cast["player"]
            if cast["t"] > rnd["decided"] or player not in side_of:
                continue
            spot = place(*cast["pos"][:2]) if place and cast["pos"] else None
            key = (player, side_of[player], cast["ability"], spot, part_of(rnd, cast["t"]))
            throws.setdefault(key, []).append({"n": rnd["n"], "t": cast["t"]})
    rows = [
        {
            "team": team_of[player], "side": side, "player": player, "ability": ability, "place": spot, "part": part,
            "rounds": len({throw["n"] for throw in found}), "of": played[player, side], "throws": found,
        }
        for (player, side, ability, spot, part), found in throws.items()
    ]
    return sorted(rows, key=lambda r: (-r["rounds"], -len(r["throws"]), r["ability"] or "", r["place"] or "", PARTS.index(r["part"]), r["player"]))


def _damage(match: dict) -> list[dict]:
    """Damage to enemies by abilities, never by weapons. Hits of one ability in one round are one entry, at the first hit."""
    team_of = {p["id"]: p["team"] for p in match["players"]}
    found: dict[str, dict[tuple, dict]] = {player: {} for player in team_of}
    for rnd in match["rounds"]:
        for hit in sorted(rnd["damage"], key=lambda d: d["t"]):
            one, other, ability = hit["from"], hit["to"], hit["with"]
            if ability not in ABILITIES or hit["t"] > rnd["decided"] or team_of.get(one) in (None, team_of.get(other)):
                continue
            entry = found[one].setdefault((rnd["n"], ability), {"n": rnd["n"], "t": hit["t"], "ability": ability, "amount": 0})
            entry["amount"] += hit["amount"]
    totals = [{"player": p, "amount": sum(h["amount"] for h in hits.values()), "hits": list(hits.values())} for p, hits in found.items()]
    return sorted(totals, key=lambda d: -d["amount"])
