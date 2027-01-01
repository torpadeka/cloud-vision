"""Makes sure that a map file holds only a map: no player, team, match or time, and nothing it doesn't know.

Only the standard library, because this also runs before every commit.
"""

from __future__ import annotations

import json
import math
import re
from collections.abc import Callable
from typing import Any

ENOUGH_GAMES = 10
"""A real map built from fewer games stays on the PC. It would say too much about each of them."""

Check = Callable[[Any], None]

NAME = re.compile(r"[a-z]{2,20}(-old)?")
AREA = re.compile(r"[A-C]|Mid|between|other")
WHY_2D = re.compile(r"Only \d+ match(es)? on this map\. That is too few for 3D\.|The heights don't fit newer matches well enough for 3D\.")


class _Wrong(Exception):
    pass


def map_problem(content: bytes) -> str | None:
    """Say what a map file holds that it must not, or None if it is fine."""
    return _problem(content, _map)


def drawing_problem(content: bytes) -> str | None:
    """The same for our flat drawing. Place names on real maps come from a public list that we never publish."""
    return _problem(content, _drawing)


def _problem(content: bytes, check: Check) -> str | None:
    try:
        check(json.loads(content, object_pairs_hook=_once))
    except _Wrong as wrong:
        return str(wrong)
    except (ValueError, RecursionError):
        return "text that isn't valid JSON"
    return None


def _once(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    """A name that comes twice would hide its first value from every check."""
    found = dict(pairs)
    if len(found) < len(pairs):
        raise _Wrong("the same name twice")
    return found


def _map(data: Any) -> None:
    _fields(
        format=_whole, map=_text(NAME), madeUp=_yes_no, games=_whole, cell=_whole, origin=_numbers(2), size=_numbers(2),
        floor=_any, guessed=_any, upper=_list(_numbers(3)), boxes=_list(_fields(corners=_line, top=_whole, base=_whole)),
        outline=_list(_line), ledges=_list(_numbers(6)), sites=_sites, areaNames=_list(_text(AREA)), areas=_any, walk=_any,
        check=_fields(
            **dict.fromkeys((
                "heldBack", "onFloor", "onOwnSquare", "within30cm", "guessedFloor", "guessedSeen", "changedArea", "movedArea",
                "areaRounds", "areaHit", "areaBase", "areaLearned",
            ), _number),
            use3d=_yes_no, usePlans=_yes_no, why2d=_or_none(_text(WHY_2D)),
        ),
    )(data)
    squares = data["size"][0] * data["size"][1]
    for values in (data["floor"], data["areas"]):
        _numbers(squares, _or_none(_whole))(values)
    _numbers(squares)(data["guessed"])
    _list(_numbers(squares, _or_none(_whole)))(data["walk"])
    if len(data["walk"]) != len(data["sites"]):
        raise _Wrong("walking distances that belong to no site")
    if not data["madeUp"] and data["games"] < ENOUGH_GAMES:
        raise _Wrong(f"only {data['games']} real matches in it, and it needs {ENOUGH_GAMES}")


def _drawing(data: Any) -> None:
    _fields(
        format=_whole, map=_text(NAME), madeUp=_yes_no, outline=_list(_line), surfaces=_list(_surface), ledges=_list(_line), sites=_sites,
        names=_list(_fields(name=_text(re.compile(r"[\w' -]{1,40}")), pos=_numbers(2))),
    )(data)
    if data["names"] and not data["madeUp"]:
        raise _Wrong("place names from the public list")


def _surface(value: Any) -> None:
    kind = value.get("kind") if isinstance(value, dict) else None
    more: dict[str, Check] = {"floor": {"height": _number}, "ramp": {"low": _number, "high": _number, "foot": _numbers(2), "top": _numbers(2)}}.get(str(kind), {})
    _fields(kind=_text(re.compile("floor|ramp|block|below")), rings=_list(_line), **more)(value)


def _any(value: Any) -> None:
    """Checked later, when the size of the map is known."""


def _whole(value: Any) -> None:
    if type(value) is not int:
        raise _Wrong(f"{_short(value)} where a whole number belongs")


def _number(value: Any) -> None:
    if type(value) not in (int, float) or not math.isfinite(value):
        raise _Wrong(f"{_short(value)} where a number belongs")


def _yes_no(value: Any) -> None:
    if type(value) is not bool:
        raise _Wrong(f"{_short(value)} where yes or no belongs")


def _text(allowed: re.Pattern[str]) -> Check:
    def check(value: Any) -> None:
        if not isinstance(value, str) or not allowed.fullmatch(value):
            raise _Wrong(f"{_short(value)}, which no map needs")

    return check


def _or_none(check: Check) -> Check:
    return lambda value: None if value is None else check(value)


def _list(check: Check) -> Check:
    def each(value: Any) -> None:
        if not isinstance(value, list):
            raise _Wrong(f"{_short(value)} where a list belongs")
        for item in value:
            check(item)

    return each


def _numbers(count: int, check: Check = _whole) -> Check:
    def exactly(value: Any) -> None:
        _list(check)(value)
        if len(value) != count:
            raise _Wrong(f"a list of {len(value)} where {count} belong")

    return exactly


def _fields(**known: Check) -> Check:
    def check(value: Any) -> None:
        if not isinstance(value, dict):
            raise _Wrong(f"{_short(value)} where named values belong")
        if strange := sorted(value.keys() - known.keys()):
            raise _Wrong(_short(strange[0]))
        if missing := sorted(known.keys() - value.keys()):
            raise _Wrong(f'no "{missing[0]}"')
        for name, one in known.items():
            one(value[name])

    return check


def _short(value: Any) -> str:
    text = json.dumps(value, ensure_ascii=False)
    return text if len(text) <= 40 else f"{text[:40]}…"


_line = _list(_numbers(2))
_sites = _list(_fields(name=_text(re.compile("[A-C]")), pos=_numbers(2)))
