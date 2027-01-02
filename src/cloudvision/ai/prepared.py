"""AI text for the public demo, written ahead and read by a person. Showing it needs no key and sends nothing.

`prepared.json` pairs each counted sentence with the AI's words for it. A sentence with other numbers finds no pair, so old text never shows.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from pathlib import Path

from ..store import read_json
from .facts import Fact, Line, Text
from .service import Off

FILE = Path(__file__).with_name("prepared.json")


class Prepared:
    """Stands in for the `Writer` where nothing can be written. Who shows the lines still checks them."""

    service = Off()

    def __init__(self, file: Path = FILE):
        found = read_json(file)
        self.model: str = found["model"]
        self.lines: dict[str, str] = {line["counted"]: line["ai"] for line in found["lines"]}
        self.shown: set[str] = set()
        """The prepared lines that got onto a page so far."""

    def read(self, name: str, facts: Sequence[Fact]) -> Text:
        """The prepared lines for these facts. Facts without one are left out."""
        return Text(tuple(Line(self.lines[f.text], (f.id,), f.rounds, self.model) for f in facts if f.text in self.lines))

    def note(self, lines: Iterable[dict]) -> None:
        """Remember which lines of a finished page are the AI's. A line that fits can still be removed by the checks."""
        self.shown.update(line["text"] for line in lines if line["model"])

    def missing(self) -> list[str]:
        return [line for line in self.lines.values() if line not in self.shown]
