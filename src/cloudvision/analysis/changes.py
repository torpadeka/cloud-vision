"""Habits game by game, for the scouting report: which ones are gone or new in the latest of the chosen games.

A habit is a repeated lineup, or a player who starts with the Operator. One game can't show whether a change is a new
plan or a one-off, so a mark only says what was there and what wasn't.
"""

from __future__ import annotations

from . import lineups, operator
from .lineups import Place, Throw

GAMES = 3
"""With fewer games, "in every earlier game" would mean a single one."""
ROUNDS = 3
"""Something new was done in at least this many rounds of the latest game."""


def of_team(matches: list[dict], team: str, place: Place | None) -> dict[str, list[dict]] | None:
    """The habits on each side, the marked ones first. None with fewer than three games."""
    if len(matches) < GAMES:
        return None
    matches = sorted(matches, key=lambda m: (m["date"], m["id"]))
    found = _lineups(matches, team, place) + _operators(matches, team, place)
    for habit in found:
        habit["games"] = _by_game(habit["games"], len(matches))
    marks = ("gone", "new", "close", None)
    found.sort(key=lambda h: (marks.index(h["mark"]), -sum(map(len, h["games"])), h["ability"] or "", h["player"], h["spot"] or 0))
    return {side: [{k: v for k, v in h.items() if k != "side"} for h in found if h["side"] == side] for side in lineups.SIDES}


def _lineups(matches: list[dict], team: str, place: Place | None) -> list[dict]:
    last = len(matches) - 1
    throws = lineups.throws_of(matches, team)
    agents = [{p["id"]: p["agent"] for p in m["players"] if p["team"] == team} for m in matches]
    everyone: dict[tuple[str, str], list[Throw]] = {}
    for (side, _, _, ability), some in throws.items():
        everyone.setdefault((side, ability), []).extend(some)

    habits = []
    for (side, player, agent, ability), own in throws.items():
        limits = lineups.limits_of(ability)
        # Somebody else on the team can take over a lineup. Then the team still has it.
        before = [t for t in everyone[side, ability] if t.game < last]
        latest = [t for t in everyone[side, ability] if t.game == last]
        who = {"side": side, "player": player, "agent": agent, "ability": ability, "played": [a.get(player) == agent for a in agents]}

        repeated = [group for _, group in lineups.group(own, limits)]
        for number, group in enumerate(repeated, 1):
            mark, close = None, []
            if {t.game for t in group} == set(range(last)):
                close = _rounds(_like(latest, group, limits))
                mark = "close" if close else "gone"
            habits.append(who | _habit(group, number, mark, close, place))

        # A lineup needs two games, so what is new in the latest one can't be a lineup yet.
        taken = {id(t) for group in repeated for t in group}
        left = [t for t in own if t.game == last and id(t) not in taken]
        for _, group in lineups.group(left, limits, ROUNDS, 1):
            if not _like(before, group, limits):
                habits.append(who | _habit(group, None, "new", [], place))
    return habits


def _habit(group: list[Throw], spot: int | None, mark: str | None, close: list[str], place: Place | None) -> dict:
    one = lineups.describe(group, place)
    return {"spot": spot, "place": one["place"], "t": one["t"], "games": [(t.game, t.round) for t in group], "mark": mark, "close": close}


def _like(throws: list[Throw], group: list[Throw], limits: tuple[float, float]) -> list[Throw]:
    """The throws that are as close to any throw of the group as the throws of one lineup are to each other."""
    if not throws:
        return []
    near = lineups.together(group + throws, limits)[:len(group), len(group):].any(axis=0)
    return [t for t, yes in zip(throws, near, strict=True) if yes]


def _rounds(throws: list[Throw]) -> list[str]:
    return list(dict.fromkeys(t.round for t in throws))


def _operators(matches: list[dict], team: str, place: Place | None) -> list[dict]:
    last = len(matches) - 1
    rounds: dict[tuple[str, str], list[tuple[int, str]]] = {}
    for number, match in enumerate(matches):
        ids = {r["n"]: r["id"] for r in match["rounds"]}
        for one in operator.profile(match, place)["sides"]:
            if one["team"] == team:
                for holder in one["holders"]:
                    rounds.setdefault((one["side"], holder["player"]), []).extend((number, ids[n]) for n in holder["rounds"])
    there = [{p["id"] for p in m["players"] if p["team"] == team} for m in matches]
    habits = []
    for (side, player), held in rounds.items():
        seen = {game for game, _ in held}
        mark = "gone" if seen == set(range(last)) else "new" if seen == {last} and len(held) >= ROUNDS else None
        # Once or twice in a single game is no habit.
        if mark or (len(seen) >= lineups.GAMES and len(held) >= lineups.ROUNDS):
            habits.append({
                "side": side, "player": player, "agent": None, "ability": None, "spot": None, "place": None, "t": 0.0,
                "games": held, "played": [player in here for here in there], "mark": mark, "close": [],
            })
    return habits


def _by_game(rounds: list[tuple[int, str]], games: int) -> list[list[str]]:
    found: list[dict[str, None]] = [{} for _ in range(games)]
    for game, rnd in rounds:
        found[game][rnd] = None
    return [list(some) for some in found]
