"""Where was a player at time T? One fixed rule, used by every feature.

The web app has the same rule in `web/src/replay/where.ts`. Change both together.
"""

from __future__ import annotations

from bisect import bisect_right
from dataclasses import dataclass
from typing import Literal

LONGEST_LINE = 6.0
"""Seconds. Samples further apart than this are not joined, because the way between is unknown."""

FAR_AWAY = 30_000
"""Centimeters from zero. No map reaches this far. Iso's ultimate takes two players to an arena at about -50,000."""


@dataclass(frozen=True)
class Where:
    kind: Literal["moving", "last", "dead", "none"]
    pos: tuple[float, float] | None = None
    age: float = 0.0
    """Seconds since the player was last recorded."""


def death(rnd: dict, player: str, t: float) -> float | None:
    """When this player died, if they are dead at time T. Revived players are alive again."""
    died = max((k["t"] for k in rnd["kills"] if k["victim"] == player and k["t"] <= t), default=None)
    if died is None or any(r["player"] == player and died <= r["t"] <= t for r in rnd["revives"]):
        return None
    return died


def on_map(x: float, y: float) -> bool:
    return abs(x) < FAR_AWAY and abs(y) < FAR_AWAY


def last_seen(rnd: dict, player: str, t: float) -> tuple[float, float] | None:
    """The last position on the map recorded at or before time T, or before death. Never a line toward a later sample.

    A few recordings are not in time order, so this looks at all of them. A search by halves could
    end somewhere else because of a later sample.
    """
    died = death(rnd, player, t)
    now = t if died is None else died
    known = [s for s in rnd["positions"].get(player) or () if s[0] <= now and on_map(*s[1:])]
    if not known:
        return None
    _, x, y = max(reversed(known), key=lambda s: s[0])
    return x, y


def where(rnd: dict, player: str, t: float) -> Where:
    """A straight line between two samples up to 6 seconds apart, otherwise the last known position on the map."""
    samples = rnd["positions"].get(player) or []
    died = death(rnd, player, t)
    now = t if died is None else died
    i = bisect_right(samples, now, key=lambda s: s[0])
    known = next((n for n in range(i - 1, -1, -1) if on_map(*samples[n][1:])), None)
    if known is None:
        return Where("none")
    t0, x0, y0 = samples[known]
    if died is not None:
        return Where("dead", (x0, y0), t - died)
    if known == i - 1 and i < len(samples):
        t1, x1, y1 = samples[i]
        if t1 - t0 <= LONGEST_LINE and on_map(x1, y1) and not _died_between(rnd, player, t0, t1):
            part = (now - t0) / (t1 - t0)
            return Where("moving", (x0 + (x1 - x0) * part, y0 + (y1 - y0) * part), min(now - t0, t1 - now))
    return Where("last", (x0, y0), now - t0)


def _died_between(rnd: dict, player: str, start: float, end: float) -> bool:
    return any(k["victim"] == player and start <= k["t"] < end for k in rnd["kills"])
