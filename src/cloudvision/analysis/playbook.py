"""What one team did over several games on one map, for the scouting report: plans, lost rounds, utility and the Operator.

It has counts with the IDs of their rounds, so that every number opens in the replay. Lineups and early signs are in
`lineups` and `signs`, and what is gone or new in `changes`. Nothing here says what a team will do.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from collections.abc import Callable
from statistics import median

import numpy as np
from scipy.cluster.hierarchy import fcluster, linkage

from ..maps.areas import site_of
from ..maps.file import GameMap
from ..maps.positions import EARLY
from ..timeline import where
from . import changes, operator, plans, utility

FORMAT = 2
SAME_SPOT = 400
"""cm. Positions of one player that are all this close to each other share a mark on the map."""
UTILITY = 10
"""Rows of utility for each side. Most utility is used from a place only once or twice."""
FULL_BUY = 20_000
"""Team loadout of a full buy. A gun round starts at 10,000, so it can also be a light buy."""
GROUP_UP = "Group up toward "

Place = Callable[[float, float], str | None]


def of_team(matches: list[dict], team: str, map_file: str, game_map: GameMap | None) -> dict:
    """Everything the report counts itself. The matches must be on the same version of one map, in any order."""
    matches = sorted(matches, key=lambda m: (m["date"], m["id"]))
    place = game_map.place if game_map else None
    why = plans.why_off(matches[0]["map"], game_map)
    return {
        "format": FORMAT, "team": team, "hasPlaces": place is not None,
        "games": [{"id": m["id"], "players": [{k: p[k] for k in ("id", "name", "agent")} for p in m["players"] if p["team"] == team]} for m in matches],
        "sides": {side: _side(matches, team, side, game_map) for side in plans.SIDES},
        "changes": changes.of_team(matches, team, place),
        "plans": {"why": why, "groups": [] if why else _plans(matches, team, map_file, game_map)},
    }


def _side(matches: list[dict], team: str, side: str, game_map: GameMap | None) -> dict:
    place = game_map.place if game_map else None
    rounds = [r for m in matches for r in m["rounds"] if r["teams"][team]["side"] == side]
    buys = {}
    for buy in plans.BUYS:
        some = [r for r in rounds if r["teams"][team]["buy"] == buy]
        buys[buy] = {"rounds": [r["id"] for r in some], "won": [r["id"] for r in some if r["winner"] == team]}
    return {
        "rounds": [r["id"] for r in rounds], "won": [r["id"] for r in rounds if r["winner"] == team], "buys": buys, "lost": _lost(rounds, team, game_map),
        "utility": _utility(matches, team, side, place), "operator": _operator(matches, team, side, place),
    }


def _lost(rounds: list[dict], team: str, game_map: GameMap | None) -> list[dict]:
    """Lost rounds by where the spike was planted, next to all rounds with that plant. Every site has a row, also without a loss."""
    sites = game_map.areas.sites if game_map else []
    rows: dict[str, list[dict]] = {site.name: [] for site in sites} | {"none": [], "unknown": []}
    for rnd in rounds:
        rows[(site_of(sites, _plant(rnd)) or "unknown") if rnd["plant"] else "none"].append(rnd)
    found = []
    for plant, all_ in rows.items():
        lost = [r for r in all_ if r["winner"] != team]
        full = [r["id"] for r in lost if all(t["loadout"] >= FULL_BUY for t in r["teams"].values())]
        if all_ or plant != "unknown":
            found.append({"plant": plant, "rounds": [r["id"] for r in lost], "bothFull": full, "all": [r["id"] for r in all_]})
    return found


def _plans(matches: list[dict], team: str, map_file: str, game_map: GameMap) -> list[dict]:
    """The team's plans in gun rounds, each with the same plan of the teams it faced in the same games."""
    rounds = {r["id"]: r for m in matches for r in m["rounds"]}
    team_of = {(m["id"], p["id"]): p["team"] for m in matches for p in m["players"]}
    game_of = {r["id"]: m["id"] for m in matches for r in m["rounds"]}
    played = [p for m in matches for p in plans.read_match(m, map_file, game_map.areas) if p.buy == "gun"]
    groups = []
    for side in plans.SIDES:
        own = [p for p in played if p.side == side and p.team == team]
        faced = [p for p in played if p.side == side and p.team != team]
        names = Counter(p.plan for p in own)
        found = []
        for name in sorted(names, key=lambda n: (-names[n], n)):
            mine = [p for p in own if p.plan == name]
            reasons: dict[str, list[str]] = defaultdict(list)
            for p in mine:
                if not p.won:
                    reasons[rounds[p.id]["endReason"]].append(p.id)
            spots = []
            for p in mine:
                rnd = rounds[p.id]
                spots += [(player, p.id, where(rnd, player, EARLY).pos) for player in rnd["positions"] if team_of[game_of[p.id], player] == team]
            found.append({
                "name": name, **_counted(name, mine, rounds, game_map),
                "lost": [{"reason": r, "rounds": ids} for r, ids in sorted(reasons.items(), key=lambda x: (-len(x[1]), x[0]))],
                "spots": _spots(spots),
                "faced": _counted(name, [p for p in faced if p.plan == name], rounds, game_map),
            })
        groups.append({"side": side, "rounds": len(own), "facedRounds": len(faced), "plans": found})
    return groups


def _counted(name: str, played: list[plans.Played], rounds: dict[str, dict], game_map: GameMap) -> dict:
    """The rounds of one plan, and what followed: on which site the spike was planted, and when."""
    plants: dict[str, list[str]] = defaultdict(list)
    for p in played:
        if site := site_of(game_map.areas.sites, _plant(rounds[p.id])):
            plants[site].append(p.id)
    toward = name.removeprefix(GROUP_UP) if name.startswith(GROUP_UP) else None
    planted = {i for ids in plants.values() for i in ids}
    return {
        "rounds": [p.id for p in played], "won": [p.id for p in played if p.won],
        "plants": [{"site": site, "rounds": plants[site], "t": round(median(rounds[i]["plant"]["t"] for i in plants[site]), 1)} for site in sorted(plants)],
        "noPlant": [p.id for p in played if not rounds[p.id]["plant"]],
        # About 2% of all plants have no position.
        "siteUnknown": [p.id for p in played if rounds[p.id]["plant"] and p.id not in planted],
        # Only these plans name a site. It can't be called a fake, because the data doesn't say what they wanted.
        "elsewhere": None if toward is None else [p.id for p in played if p.id in planted and p.id not in plants.get(toward, [])],
    }


def _plant(rnd: dict) -> list[float] | None:
    return rnd["plant"]["pos"][:2] if rnd["plant"] and rnd["plant"]["pos"] else None


def _spots(found: list[tuple[str, str, list[float]]]) -> list[dict]:
    """Where each player stood, the spot with the most rounds first. Positions close to each other become one, at their average."""
    by_player: dict[str, list[tuple[str, list[float]]]] = defaultdict(list)
    for player, rnd, pos in found:
        by_player[player].append((rnd, pos))
    spots = []
    for player, some in by_player.items():
        at = np.array([pos for _, pos in some], dtype=float)
        # "complete" keeps every pair in a group within the distance, so a row of positions never becomes one long group.
        groups = fcluster(linkage(at, "complete"), SAME_SPOT, "distance") if len(at) > 1 else np.array([1])
        for group in np.unique(groups):
            inside = np.flatnonzero(groups == group)
            x, y = at[inside].mean(axis=0)
            spots.append({"player": player, "pos": [round(float(x)), round(float(y))], "rounds": [some[i][0] for i in inside]})
    return sorted(spots, key=lambda s: (-len(s["rounds"]), s["player"], s["pos"]))


def _utility(matches: list[dict], team: str, side: str, place: Place | None) -> list[dict]:
    """What they used in the most rounds, by player, ability, place and part of the round."""
    played: Counter = Counter()
    rows: dict[tuple, list[dict]] = defaultdict(list)
    for match in matches:
        mine = {p["id"] for p in match["players"] if p["team"] == team}
        ids = {r["n"]: r["id"] for r in match["rounds"]}
        played.update(p for r in match["rounds"] if r["teams"][team]["side"] == side for p in r["positions"] if p in mine)
        for row in utility.count(match, place)["rows"]:
            if row["team"] == team and row["side"] == side:
                rows[row["player"], row["ability"], row["place"], row["part"]] += [{"round": ids[t["n"]], "t": t["t"]} for t in row["throws"]]
    found = [
        {
            "player": player, "ability": ability, "place": spot, "part": part, "of": played[player],
            "rounds": list(dict.fromkeys(t["round"] for t in throws)), "t": median(t["t"] for t in throws),
        }
        for (player, ability, spot, part), throws in rows.items()
    ]
    return sorted(found, key=lambda r: (-len(r["rounds"]), r["ability"] or "", r["place"] or "", utility.PARTS.index(r["part"]), r["player"]))[:UTILITY]


def _operator(matches: list[dict], team: str, side: str, place: Place | None) -> dict:
    """Who started rounds with an Operator, where they stood at 10 seconds, and their opening duels."""
    holders: dict[str, dict] = {}
    spots: dict[tuple[str, str | None], list[str]] = defaultdict(list)
    won, lost = [], []
    for match in matches:
        ids = {r["n"]: r["id"] for r in match["rounds"]}
        one = next(s for s in operator.profile(match, place)["sides"] if s["team"] == team and s["side"] == side)
        for holder in one["holders"]:
            mine = holders.setdefault(holder["player"], {"player": holder["player"], "rounds": [], "won": []})
            for kind in ("rounds", "won"):
                mine[kind] += [ids[n] for n in holder[kind]]
        for spot in one["early"]:
            spots[spot["player"], spot["place"]] += [ids[t["n"]] for t in spot["times"]]
        won += [{"round": ids[d["n"]], "t": d["t"], "player": d["killer"]} for d in one["won"]]
        lost += [{"round": ids[d["n"]], "t": d["t"], "player": d["victim"]} for d in one["lost"]]
    return {
        "holders": sorted(holders.values(), key=lambda h: (-len(h["rounds"]), h["player"])),
        "spots": [{"player": p, "place": name, "rounds": ids} for (p, name), ids in sorted(spots.items(), key=lambda s: (-len(s[1]), s[0][0], s[0][1] or ""))],
        "won": won, "lost": lost,
    }
