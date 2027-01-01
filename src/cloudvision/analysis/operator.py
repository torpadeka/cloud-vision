"""Who started a round with an Operator, where they stood with it, and how their opening duels went.

What the other four players held is in the match itself, so the page reads it there.
"""

from __future__ import annotations

from collections.abc import Callable
from statistics import median

from ..maps.positions import EARLY
from ..timeline import where
from .players import enemy_kills

FORMAT = 1
OPERATOR = "operator"
SIDES = ("attack", "defense")
NEAR = 500
"""cm. Without a place name, spots in one square of this size count as one."""

Place = Callable[[float, float], str | None]


def profile(match: dict, place: Place | None) -> dict:
    """Both teams on both sides, also where nobody had one. Without `place`, the map is not built and no place has a name."""
    sides = [_side(match, team["id"], side, place) for team in match["teams"] for side in SIDES]
    return {"format": FORMAT, "id": match["id"], "hasPlaces": place is not None, "sides": sides}


def _side(match: dict, team: str, side: str, place: Place | None) -> dict:
    mine = {p["id"] for p in match["players"] if p["team"] == team}
    rounds = [r for r in match["rounds"] if r["teams"][team]["side"] == side]
    holders: dict[str, dict] = {}
    early, kills, won, lost = [], [], [], []
    for rnd in rounds:
        n = rnd["n"]
        # The gear is what each player had when the barriers dropped.
        held = [p for p in rnd["positions"] if p in mine and OPERATOR in rnd["gear"].get(p, {"items": ()})["items"]]
        for player in held:
            holder = holders.setdefault(player, {"player": player, "rounds": [], "won": []})
            holder["rounds"].append(n)
            if rnd["winner"] == team:
                holder["won"].append(n)
            if spot := where(rnd, player, EARLY).pos:
                early.append((player, n, EARLY, spot))
        fights = enemy_kills(rnd)
        # An Operator picked up during the round counts here too.
        kills += [(k["killer"], n, k["t"], k["killerPos"]) for k in fights if k["with"] == OPERATOR and k["killer"] in mine and k["killerPos"]]
        if fights:
            first = fights[0]
            duel = {"n": n, "t": first["t"], "killer": first["killer"], "victim": first["victim"], "with": first["with"], "place": _name(place, first["killerPos"])}
            if first["killer"] in held:
                won.append(duel)
            elif first["victim"] in held:
                lost.append(duel)
    return {
        "team": team, "side": side, "rounds": len(rounds), "holders": sorted(holders.values(), key=lambda h: -len(h["rounds"])),
        "early": _spots(early, place), "kills": _spots(kills, place), "won": won, "lost": lost,
    }


def _name(place: Place | None, spot: list[float] | None) -> str | None:
    return place(*spot) if place and spot else None


def _spots(found: list[tuple], place: Place | None) -> list[dict]:
    """One spot for each player and place, the one with the most rounds first. It lies where the player really stood once."""
    groups: dict[tuple, list[tuple]] = {}
    for player, n, t, (x, y) in found:
        name = _name(place, [x, y])
        groups.setdefault((player, name or (x // NEAR, y // NEAR)), []).append((n, t, x, y))
    spots = []
    for (player, name), times in groups.items():
        mid = median(x for *_, x, _ in times), median(y for *_, y in times)
        *_, x, y = min(times, key=lambda s: (s[2] - mid[0]) ** 2 + (s[3] - mid[1]) ** 2)
        spots.append({
            "player": player, "place": name if isinstance(name, str) else None, "pos": [round(x), round(y)],
            "rounds": len({n for n, *_ in times}), "times": [{"n": n, "t": t} for n, t, *_ in times],
        })
    return sorted(spots, key=lambda s: -s["rounds"])
