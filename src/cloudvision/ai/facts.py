"""Facts that code counted, and the text made from them."""

from __future__ import annotations

import hashlib
from collections.abc import Sequence
from dataclasses import dataclass

import orjson


@dataclass(frozen=True)
class Fact:
    id: str
    text: str
    """One finished sentence. It holds the fact's numbers."""
    names: tuple[str, ...]
    """Every team, player, ability and place in the sentence."""
    rounds: tuple[str, ...]
    """Round IDs as "<map id>:<round number>"."""


def for_ai(fact: Fact) -> dict:
    """What the AI gets. Rounds stay here, because round IDs hold GRID IDs."""
    return {"id": fact.id, "text": fact.text, "names": list(fact.names)}


def fingerprint(facts: Sequence[Fact]) -> str:
    return hashlib.sha256(orjson.dumps([[f.id, f.text, f.names, f.rounds] for f in facts])).hexdigest()


@dataclass(frozen=True)
class Line:
    text: str
    facts: tuple[str, ...]
    rounds: tuple[str, ...]
    model: str | None = None
    """The model that wrote the line, or None for a fact's own sentence."""


@dataclass(frozen=True)
class Text:
    lines: tuple[Line, ...]
    problem: str | None = None
    """Why this is not fresh AI text."""


def own_sentences(facts: Sequence[Fact], problem: str | None = None) -> Text:
    """The text without AI."""
    return Text(tuple(Line(f.text, (f.id,), f.rounds) for f in facts), problem)


def _made_up(number: int, text: str, names: tuple[str, ...], *rounds: int) -> Fact:
    return Fact(f"test-{number}", text, names, tuple(f"test-1:{r}" for r in rounds))


MADE_UP = (
    _made_up(1, "Northwind played Lean A on attack in 7 of 12 rounds.", ("Northwind", "Lean A"), 1, 3, 4, 6, 8, 10, 11),
    _made_up(2, "Ember Foxes set up 2-1-2 on defense in 5 of 12 rounds.", ("Ember Foxes",), 2, 4, 5, 9, 12),
    _made_up(3, "kestrel won the opening duel against Brakk in round 3.", ("kestrel", "Brakk"), 3),
    _made_up(4, "Tavi used Sky Smoke in A Main in 4 of 12 rounds.", ("Tavi", "Sky Smoke", "A Main"), 1, 4, 8, 11),
    _made_up(5, "mosswire won a 1v3 clutch for Ember Foxes in round 7.", ("mosswire", "Ember Foxes"), 7),
    _made_up(6, "In round 9, the chance to win for Northwind went from 18% to 71%.", ("Northwind",), 9),
    _made_up(7, "Brakk had an Operator at the start of 3 of 12 rounds.", ("Brakk", "Operator"), 5, 9, 12),
    _made_up(8, "Northwind traded deaths within 5 seconds in 6 of 12 rounds.", ("Northwind",), 1, 3, 4, 8, 10, 11),
)
"""Invented teams and players for the connection test."""
