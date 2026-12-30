"""Read GRID's compressed JSON Lines files as a stream.

The files are 50 to 150 times larger once unpacked, so they are never loaded whole.
"""

from __future__ import annotations

import io
from collections.abc import Callable, Iterator
from datetime import datetime
from pathlib import Path

import zstandard

Progress = Callable[[float], None]
"""Gets a number from 0 to 1."""


def lines(path: Path, containing: bytes, progress: Progress | None = None) -> Iterator[bytes]:
    """Yield the lines that mention this text, such as one game's ID.

    Checking the raw bytes first skips most of the slow JSON parsing.
    """
    size = path.stat().st_size or 1
    with path.open("rb") as file:
        stream = zstandard.ZstdDecompressor().stream_reader(file, read_size=1 << 18)
        done = 0
        for line in io.BufferedReader(stream, 1 << 22):
            if progress and file.tell() != done:
                done = file.tell()
                progress(done / size)
            if containing in line:
                yield line


def milliseconds(text: str) -> int:
    """Turn GRID's UTC time into whole milliseconds, so times stay exact."""
    return round(datetime.fromisoformat(text).timestamp() * 1000)
