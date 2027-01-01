"""More made-up matches that only the win chance learns from. They are played, but never written or listed."""

from __future__ import annotations

from concurrent.futures import Executor
from itertools import combinations

from ..analysis.win_inputs import GameRows, read_match
from ..importer.rounds import SIDES
from .arena import foundry
from .match import PlayedMap, PlayedRound, play_map
from .teams import TEAMS

GAMES = 300
"""With the 8 listed matches and 40 more, one 10-point step was off by 9.7 points. With 300 more, all were within 3."""


def play_extra(pool: Executor) -> list[GameRows]:
    """All extra matches, read like imported ones."""
    return list(pool.map(_play, range(GAMES), chunksize=5))


def _play(number: int) -> GameRows:
    """Runs in another process, so it must stay a top-level function."""
    pairs = list(combinations(TEAMS, 2))
    series = f"extra-{number}"
    return read_match(as_match(play_map(foundry(), pairs[number % len(pairs)], seed=series), series), foundry().name)


def as_match(played: PlayedMap, series: str) -> dict:
    """The parts of an imported match that the win chance reads."""
    return {
        "id": f"{series}-1",
        "seriesId": series,
        "players": [{"id": p.id, "team": team} for team, squad in played.players.items() for p in squad],
        "rounds": [_round(played, rnd) for rnd in played.rounds],
    }


def _round(played: PlayedMap, rnd: PlayedRound) -> dict:
    zero = next(m.t for m in rnd.moments if m.kind == "drop")

    def found(kind: str) -> list[dict]:
        return [m.data | {"t": m.t - zero} for m in rnd.moments if m.kind == kind]

    return {
        "n": rnd.number,
        "decided": found("win")[0]["t"],
        "winner": rnd.winner,
        "teams": {
            team: {"side": SIDES[side], "loadout": sum(rnd.gear[p.id].value for p in played.players[team])} for team, side in rnd.sides.items()
        },
        "positions": dict.fromkeys(rnd.gear, ()),
        "kills": [{"t": k["t"], "killer": k["player"], "victim": k["victim"]} for k in found("kill")],
        "revives": found("revive"),
        "plant": next(iter(found("plant")), None),
        "defuse": next(iter(found("defuse")), None),
    }
