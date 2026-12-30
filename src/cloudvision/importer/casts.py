"""Read where players stood and aimed when they used an ability.

This is never where the ability landed. No file records that.
"""

from __future__ import annotations

from pathlib import Path

import orjson

from .feed import lines, milliseconds

NORMAL_GAP = 600
"""Movement is normally recorded every 200 ms. Some 2025 events only have one sample per second."""


def read_casts(path: Path, game_id: str) -> list[dict]:
    """All casts of one map in time order."""
    casts = [_cast(orjson.loads(line)) for line in lines(path, game_id.encode())]
    return sorted((c for c in casts if c["game"] == game_id), key=lambda c: c["t"])


def _cast(row: dict) -> dict:
    moment, precision = _moment(row)
    return {
        "game": row["game_id"],
        "event": row["grid_event_id"],
        "t": milliseconds(row["occurred_at"]),
        "player": row["player_id"],
        "ability": row["ability"],
        "slot": row["slot"],
        "pos": _xyz(moment, "position", 2),
        "view": _xyz(moment, "view", 5),
        "velocity": _xyz(moment, "velocity", 1),
        "precision": precision,
    }


def _moment(row: dict) -> tuple[dict | None, str]:
    """The caster's state at the moment of the cast, and how far to trust it."""
    before, after, between = row["frame_before"], row["frame_after"], row["interpolated"]
    if row["quality"] == "gap_exceeded":
        # The next sample is often from the next round, so take only the closer one.
        return min((before, after), key=lambda f: abs(f["offset_ms"])), "rough"
    if between is None:
        return None, "none"
    if row["quality"] == "ok" and after["offset_ms"] - before["offset_ms"] <= NORMAL_GAP:
        return between, "good"
    return between, "rough"


def _xyz(moment: dict | None, name: str, digits: int) -> list[float] | None:
    return [round(moment[name][axis], digits) for axis in "xyz"] if moment else None
