"""What each player did in one match: round swing, opening duels, trades and clutches.

The numbers stay apart. They are never merged into one rating. Every count lists its rounds.
Only what happened before a round was decided counts.
"""

from __future__ import annotations

from collections.abc import Iterator

FORMAT = 1
TRADE = 5.0
"""Seconds in which a teammate has to kill the killer."""


def count(match: dict, chances: dict | None) -> dict:
    """All players of a match. `chances` is the match's win chance file, if there is one. Without it, or where it is off, no swing."""
    team_of = {p["id"]: p["team"] for p in match["players"]}
    has_swing = bool(chances and chances["on"])
    players = {
        p: {"id": p, "rounds": [], "swing": None, "openingWon": [], "openingLost": [], "trades": [], "clutches": []} for p in team_of
    }
    for rnd in match["rounds"]:
        n = rnd["n"]
        for p in rnd["positions"]:
            players[p]["rounds"].append(n)
        kills = enemy_kills(rnd)
        if kills:
            players[kills[0]["killer"]]["openingWon"].append({"n": n, "t": kills[0]["t"]})
            players[kills[0]["victim"]]["openingLost"].append({"n": n, "t": kills[0]["t"]})
        for kill in trades(kills, team_of):
            players[kill["killer"]]["trades"].append({"n": n, "t": kill["t"]})
        for clutch in clutches(rnd, team_of):
            players[clutch.pop("player")]["clutches"].append({"n": n} | clutch)
    if has_swing:
        for p, points in _swings(match, chances, team_of).items():
            players[p]["swing"] = {"points": round(100 * sum(points) / len(points), 1), "rounds": len(points)}
    return {"format": FORMAT, "id": match["id"], "hasSwing": has_swing, "players": list(players.values())}


def enemy_kills(rnd: dict) -> list[dict]:
    """In order. Kills at the same millisecond keep the order of the recording."""
    return sorted((k for k in rnd["kills"] if k["kind"] == "enemy" and k["t"] <= rnd["decided"]), key=lambda k: k["t"])


def trades(kills: list[dict], team_of: dict[str, str]) -> Iterator[dict]:
    """Kills of an enemy who had just killed a teammate. One kill is one trade, also if it makes up for two teammates.

    A dead player's fire can still kill their own killer. That is no trade, because no teammate did it.
    """
    for kill in kills:
        team = team_of[kill["killer"]]
        if any(
            k["killer"] == kill["victim"] and team_of[k["victim"]] == team and k["victim"] != kill["killer"]
            and 0 <= round(kill["t"] - k["t"], 3) <= TRADE
            for k in kills
        ):
            yield kill


def clutches(rnd: dict, team_of: dict[str, str]) -> list[dict]:
    """Who was the last one alive on their team, against how many, since when, and whether the team won the round.

    The number of enemies is the one at the moment they were alone. After a revive they are not alone anymore.
    """
    alive = {team: {p for p in rnd["positions"] if team_of[p] == team} for team in rnd["teams"]}
    events = [(k["t"], k["victim"], False) for k in rnd["kills"]] + [(r["t"], r["player"], True) for r in rnd["revives"]]
    alone: dict[str, dict] = {}
    for t, player, back in sorted((e for e in events if e[0] <= rnd["decided"]), key=lambda e: e[0]):
        (alive[team_of[player]].add if back else alive[team_of[player]].discard)(player)
        for team, left in alive.items():
            enemies = sum(len(others) for other, others in alive.items() if other != team)
            if len(left) > 1:
                alone.pop(team, None)
            elif len(left) == 1 and enemies and alone.get(team, {}).get("player") not in left:
                alone[team] = {"player": next(iter(left)), "t": t, "against": enemies, "won": rnd["winner"] == team}
    return sorted(alone.values(), key=lambda c: c["t"])


def _swings(match: dict, chances: dict, team_of: dict[str, str]) -> dict[str, list[float]]:
    """For each player, how much they changed their own team's chance in every round they played."""
    found: dict[str, list[float]] = {}
    for rnd in match["rounds"]:
        swing = chances["rounds"].get(str(rnd["n"]))
        if swing is None:
            continue
        points = round_swing(rnd, swing, team_of)
        for p in rnd["positions"]:
            found.setdefault(p, []).append(points.get(p, 0.0))
    return found


def round_swing(rnd: dict, swing: dict, team_of: dict[str, str]) -> dict[str, float]:
    """The player who did it gets the change for their own team, and a player killed by an enemy loses it."""
    points: dict[str, float] = {}

    def give(player: str | None, change: float) -> None:
        if player is not None:
            side = rnd["teams"][team_of[player]]["side"]
            points[player] = points.get(player, 0.0) + (change if side == "attack" else -change)

    for step in swing["steps"]:
        change = step["after"] - step["before"]
        give(step["player"], change)
        if step["victim"] is not None and team_of[step["victim"]] != team_of[step["player"]]:
            give(step["victim"], change)
    return points
