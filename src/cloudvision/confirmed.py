"""Landings that someone marked by hand after copying a lineup in a custom game.

This is the only owner of the saved file. It can't be made again, so a file that can't be read is never written over.
Which throws an entry applies to is worked out in `analysis.lineups.nearest`.
"""

from __future__ import annotations

import datetime
import hashlib
import threading
from typing import Literal

import orjson
from pydantic import BaseModel, ConfigDict, Field, FiniteFloat, field_validator

from .store import SAFE_ID, Store, read_json, write_json
from .timeline import on_map

Point = tuple[FiniteFloat, FiniteFloat, FiniteFloat]


class Landing(BaseModel):
    """What the page sends. `pos` and `view` are the stance it is saved for, `at` is where it lands."""

    model_config = ConfigDict(frozen=True)

    map: str = Field(pattern=f"^{SAFE_ID.pattern}$")
    """The name of the map file."""
    ability: str = Field(min_length=1, max_length=80)
    pos: Point
    view: Point
    at: tuple[FiniteFloat, FiniteFloat]
    note: str = Field(max_length=200)
    date: datetime.date

    @field_validator("view")
    @classmethod
    def _aims_somewhere(cls, view: Point) -> Point:
        if not any(view):
            raise ValueError("the aim has no direction")
        return view

    @field_validator("pos", "at")
    @classmethod
    def _is_on_the_map(cls, spot: tuple[float, ...]) -> tuple[float, ...]:
        if not on_map(*spot[:2]):
            raise ValueError("this is not on the map")
        return spot


class Saved(Landing):
    id: str

    def shown(self) -> dict:
        """What a throw or a spot that it applies to shows."""
        return {"label": "confirmed", "id": self.id, "at": list(self.at), "note": self.note, "date": self.date.isoformat()}


class _File(BaseModel):
    format: Literal[1]
    landings: list[Saved]


class Unreadable(Exception):
    """The saved file is there but can't be used. The text is shown to the user."""


class Confirmed:
    def __init__(self, store: Store):
        self.path = store.confirmed_landings
        self._lock = threading.Lock()

    def entries(self, map_file: str) -> list[Saved]:
        """Those of one map file. Empty if the file can't be read, so the app still opens."""
        try:
            return [one for one in self._read() if one.map == map_file]
        except Unreadable:
            return []

    def problem(self) -> str | None:
        """Why no entry shows, if the file is there but can't be read. In a sentence for the page."""
        try:
            self._read()
        except Unreadable as error:
            return str(error)
        return None

    def save(self, landing: Landing) -> str:
        """Replaces the entry for the same map, ability and stance, so saving twice changes nothing."""
        key = hashlib.sha256(orjson.dumps([landing.map, landing.ability, landing.pos, landing.view])).hexdigest()[:16]
        new = Saved(id=key, **landing.model_dump())
        with self._lock:
            old = self._read()
            kept = [new if one.id == key else one for one in old]
            self._write(kept if new in kept else [*kept, new])
        return key

    def remove(self, key: str) -> None:
        with self._lock:
            old = self._read()
            if (kept := [one for one in old if one.id != key]) != old:
                self._write(kept)

    def _read(self) -> list[Saved]:
        try:
            return _File.model_validate(read_json(self.path)).landings
        except FileNotFoundError:
            return []
        except (OSError, ValueError) as error:
            raise Unreadable(f"Your confirmed landings could not be read. Nothing in the file was changed. It is {self.path}.") from error

    def _write(self, landings: list[Saved]) -> None:
        write_json(self.path, {"format": 1, "landings": [one.model_dump(mode="json") for one in landings]})
