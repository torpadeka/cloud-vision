"""Maps that were rebuilt between two patches. Each version gets its own file, chosen by the date of the match."""

from __future__ import annotations

OLDER: dict[str, tuple[tuple[str, str], ...]] = {
    # Our games jump from patch 11.07 (2 November 2025) to 11.09 (20 November 2025).
    "abyss": (("abyss-old", "2025-11-11"),),
}
"""Older versions of a map, oldest first: the name of the file, and the first day it no longer fits."""


def file_of(map_name: str, date: str) -> str:
    """The name of the map file that fits a match on this day, such as 2025-10-17."""
    return next((name for name, until in OLDER.get(map_name, ()) if date < until), map_name)


def map_of(file: str) -> str:
    """The map a file belongs to."""
    return next((name for name, older in OLDER.items() if any(file == old for old, _ in older)), file)
