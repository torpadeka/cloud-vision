"""Utility that a player repeats from the same spot with the same aim, over several games of one team on one map.

The rules are in docs/haven-rules.md. A spot is always where the player stood, never where anything landed.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Protocol

import numpy as np

from ..confirmed import Saved

FORMAT = 2
SIDES = ("attack", "defense")

CLOSE = (100.0, 4.0)
"""Centimeters between two throws in 3D, and degrees between their aims."""
WIDER = (150.0, 8.0)
WIDER_FOR = {"high-gear", "fast-lane", "relay-bolt", "paranoia", "shrouded-step"}
ROUNDS, GAMES = 3, 2
"""A lineup was used in at least this many rounds and games."""

ENOUGH = 15
"""An ability used in fewer rounds than this gets no label."""
FIXED, COMMON, FEW_SPOTS = 0.65, 0.35, 4

Place = Callable[[float, float], str | None]


@dataclass(frozen=True)
class Throw:
    game: int
    """Position of the match in the list."""
    round: str
    t: float
    pos: tuple[float, float, float]
    view: tuple[float, float, float]
    precision: str
    cast: str
    """Its ID in the round, so a link can open exactly this one."""


class Stance(Protocol):
    """Where someone stood and aimed. A throw without a record of it has None."""

    @property
    def pos(self) -> Sequence[float] | None: ...
    @property
    def view(self) -> Sequence[float] | None: ...


def find(matches: list[dict], team: str, place: Place | None, confirmed: Sequence[Saved] = ()) -> dict:
    """Everything the page shows about one team's lineups. The matches must be on the same version of one map.

    The same matches give the same answer in any order. `place` is missing while the map is not built.
    `confirmed` are the landings marked by hand on this version of the map.
    """
    matches = sorted(matches, key=lambda m: (m["date"], m["id"]))
    rounds: dict[str, list[str]] = {side: [] for side in SIDES}
    names = {}
    for match in matches:
        names |= {p["id"]: p["name"] for p in match["players"] if p["team"] == team}
        for rnd in match["rounds"]:
            rounds[rnd["teams"][team]["side"]].append(rnd["id"])
    return {
        "format": FORMAT,
        "team": team,
        "games": [m["id"] for m in matches],
        "hasPlaces": place is not None,
        "players": names,
        "rounds": rounds,
        "abilities": sorted((_ability(key, found, place, confirmed) for key, found in throws_of(matches, team).items()), key=_order),
    }


def throws_of(matches: list[dict], team: str) -> dict[tuple[str, str, str, str], list[Throw]]:
    """Everything the team used, by side, player, agent and ability. The matches are in order, and no ultimates are in it."""
    throws: dict[tuple[str, str, str, str], list[Throw]] = {}
    for number, match in enumerate(matches):
        agents = {p["id"]: p["agent"] for p in match["players"] if p["team"] == team}
        for rnd in match["rounds"]:
            side = rnd["teams"][team]["side"]
            for cast in rnd["casts"]:
                # What happens after a round is decided is no habit worth preparing for.
                if cast["player"] not in agents or not cast["ability"] or cast["slot"] == "ULTIMATE" or cast["t"] > rnd["decided"]:
                    continue
                key = (side, cast["player"], agents[cast["player"]], cast["ability"])
                throws.setdefault(key, []).append(Throw(number, rnd["id"], cast["t"], cast["pos"], cast["view"], cast["precision"], cast["id"]))
    return throws


def limits_of(ability: str) -> tuple[float, float]:
    return WIDER if ability in WIDER_FOR else CLOSE


def _ability(key: tuple[str, str, str, str], throws: list[Throw], place: Place | None, confirmed: Sequence[Saved]) -> dict:
    """One ability of one player on one side: its repeated spots, and how much of its use they explain."""
    side, player, agent, ability = key
    groups = group(throws, limits_of(ability))
    known = [c for c in confirmed if c.ability == ability]
    used = list(dict.fromkeys(t.round for t in throws))
    repeated = {t.round for _, found in groups for t in found}
    return {
        "side": side, "player": player, "agent": agent, "ability": ability,
        "used": used,
        "repeated": [r for r in used if r in repeated],
        "label": label(len(repeated), len(used), len(groups)),
        "spots": [describe(found, place) | _confirmed(seed, found, known, limits_of(ability)) for seed, found in groups],
    }


def _confirmed(seed: Throw, throws: list[Throw], entries: Sequence[Saved], limits: tuple[float, float]) -> dict:
    """A landing is saved for the seed's stance, because the stance that is shown may not be close to every throw of the lineup.

    An entry saved for a lineup nearby, or for other games, can cover only some of the throws, so those are counted.
    """
    [entry] = nearest([seed], entries, limits)
    return {"stance": _stance(seed), "confirmed": entry and entry.shown() | {
        "stance": _stance(entry), "covers": sum(one is not None for one in nearest(throws, [entry], limits)),
    }}


def _stance(one: Stance) -> dict:
    return {"pos": list(one.pos), "view": list(one.view)}


def _order(ability: dict) -> tuple:
    """What a coach can prepare for best comes first."""
    labels = ("prepare", "know", "mixed", None)
    share = len(ability["repeated"]) / len(ability["used"])
    return SIDES.index(ability["side"]), labels.index(ability["label"]), -share, -len(ability["used"]), ability["ability"], ability["player"], ability["agent"]


def label(repeated: int, used: int, spots: int) -> str | None:
    """Whether the other team can prepare for it. Both numbers count rounds."""
    if used < ENOUGH:
        return None
    if repeated >= FIXED * used and spots <= FEW_SPOTS:
        return "prepare"
    return "know" if repeated >= COMMON * used else "mixed"


def group(throws: list[Throw], limits: tuple[float, float], rounds: int = ROUNDS, games: int = GAMES) -> list[tuple[Throw, list[Throw]]]:
    """Take the throw whose matches cover the most rounds, put its group aside, and repeat. In a tie, the earlier throw wins.

    Each group comes with that throw, its seed. Every throw of the group is within the limits of it.
    """
    throws = [t for t in throws if t.pos and t.view]
    if not throws:
        return []
    near = together(throws, limits)
    _, round_of = np.unique([t.round for t in throws], return_inverse=True)
    left = np.ones(len(throws), bool)
    found = []
    while True:
        best, most, seed = None, rounds - 1, 0
        for i in np.flatnonzero(left):
            close = np.flatnonzero(near[i] & left)
            if len(close) <= most:
                continue
            covered = len(np.unique(round_of[close]))
            if covered > most and len({throws[j].game for j in close}) >= games:
                best, most, seed = close, covered, i
        if best is None:
            return found
        found.append((throws[seed], [throws[j] for j in best]))
        left[best] = False


def together(throws: list[Throw], limits: tuple[float, float]) -> np.ndarray:
    """Which throws belong together, as a table of every throw with every other."""
    distance, angle = limits
    return (_apart(throws) <= distance) & (_turned(throws) <= angle)


def nearest[Entry: Stance](throws: Sequence[Stance], entries: Sequence[Entry], limits: tuple[float, float]) -> list[Entry | None]:
    """For each throw the closest entry within the same limits that put throws together, or None."""
    found: list[Entry | None] = [None] * len(throws)
    known = [i for i, t in enumerate(throws) if t.pos and t.view]
    if not known or not entries:
        return found
    distance, angle = limits
    every = [*(throws[i] for i in known), *entries]
    apart, turned = _apart(every)[:len(known), len(known):], _turned(every)[:len(known), len(known):]
    away = np.where((apart <= distance) & (turned <= angle), apart / distance + turned / angle, np.inf)
    for i, row in zip(known, away, strict=True):
        if np.isfinite(row.min()):
            found[i] = entries[int(row.argmin())]
    return found


def _apart(throws: Sequence[Stance]) -> np.ndarray:
    at = np.array([t.pos for t in throws])
    return np.linalg.norm(at[:, None] - at[None], axis=2)


def _turned(throws: Sequence[Stance]) -> np.ndarray:
    """Degrees between every two aims."""
    aim = np.array([t.view for t in throws], float)
    aim /= np.maximum(np.linalg.norm(aim, axis=1, keepdims=True), 1e-9)
    return np.degrees(np.arccos(np.clip(aim @ aim.T, -1, 1)))


def describe(throws: list[Throw], place: Place | None) -> dict:
    """One lineup for the page."""
    # A throw that really happened, closest to all others. An average could lie inside a wall.
    middle = throws[int(_apart(throws).sum(axis=1).argmin())]
    return {
        "pos": middle.pos, "view": middle.view,
        "place": place(*middle.pos[:2]) if place else None,
        "t": round(float(np.median([t.t for t in throws])), 3),
        "rounds": len({t.round for t in throws}),
        "games": len({t.game for t in throws}),
        "rough": all(t.precision == "rough" for t in throws),
        "throws": [{"round": t.round, "t": t.t, "cast": t.cast} for t in throws],
    }
