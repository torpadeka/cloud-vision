"""Riot's minimaps, as the background of flat maps. Heights and 3D never come from them.

The images belong to Riot Games. They are downloaded on the user's own computer, stay in the
output folder, and are never part of the repo. Without one, our own drawing takes its place.
"""

from __future__ import annotations

import urllib.request
from dataclasses import dataclass

import orjson

from ..store import Store, read_json, write_json
from .places import LIST

HOST = "https://media.valorant-api.com/"
"""Images are only loaded from here."""
PNG = b"\x89PNG\r\n\x1a\n"
LARGEST = 5_000_000
"""Bytes. A minimap has about 40,000."""


@dataclass(frozen=True)
class Minimap:
    image: bytes
    """PNG with a clear background."""
    left: float
    top: float
    """GRID's y at the left edge, and x at the top edge."""
    width: float
    height: float
    """cm."""


def load(store: Store, map_name: str) -> Minimap | None:
    """The minimap of one map, or None if it was never downloaded."""
    image, places = store.minimap(map_name), store.minimap_list
    if not image.is_file() or not places.is_file():
        return None
    where = read_json(places).get(map_name)
    return Minimap(image.read_bytes(), **where) if where else None


def download(store: Store, names: list[str], timeout: float = 15) -> list[str]:
    """Fetch the images that are missing. Returns the maps that still have none, for example without internet."""
    missing = [n for n in names if load(store, n) is None]
    if not missing:
        return []
    try:
        rows = {m["displayName"].lower(): m for m in orjson.loads(_get(LIST, timeout))["data"]}
    except (OSError, ValueError, KeyError, TypeError):
        return missing
    known = read_json(store.minimap_list) if store.minimap_list.is_file() else {}
    for name in missing:
        try:
            row = rows[name]
            image = _get(row["displayIcon"], timeout) if str(row["displayIcon"]).startswith(HOST) else b""
            if image.startswith(PNG):
                known[name] = _where(row)
                store.minimap(name).parent.mkdir(parents=True, exist_ok=True)
                store.minimap(name).write_bytes(image)
        except (OSError, ValueError, KeyError, TypeError, ZeroDivisionError):
            continue
    write_json(store.minimap_list, known)
    return [n for n in missing if load(store, n) is None]


def _where(row: dict) -> dict:
    """The list says how a position becomes a share of the image. This is the way back."""
    across, down = row["xMultiplier"], row["yMultiplier"]
    return {"left": -row["xScalarToAdd"] / across, "top": -row["yScalarToAdd"] / down, "width": 1 / across, "height": -1 / down}


def _get(address: str, timeout: float) -> bytes:
    request = urllib.request.Request(address, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(request, timeout=timeout) as answer:
        content = answer.read(LARGEST + 1)
    if len(content) > LARGEST:
        raise ValueError("too large")
    return content
