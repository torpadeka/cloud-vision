"""Names like "C Lobby". They come from a public list, which stays in the output folder.

Everything works without the list. Then a place is only described by its site, like "near C".
"""

from __future__ import annotations

import urllib.request
from dataclasses import dataclass

import orjson

from ..store import Store, read_json, write_json
from .areas import Ground

LIST = "https://valorant-api.com/v1/maps"
SHORT = {"Attacker Side": "Attacker", "Defender Side": "Defender"}


@dataclass(frozen=True)
class Place:
    name: str
    pos: tuple[float, float]


def load(store: Store, map_name: str) -> list[Place]:
    """The known places of one map, or none if the list was never downloaded."""
    path = store.place_list
    if not path.is_file():
        return []
    return [Place(p["name"], tuple(p["pos"])) for p in read_json(path).get(map_name, [])]


def download(store: Store, timeout: float = 15) -> bool:
    """Fetch the public list once. Returns False if that didn't work, for example without internet."""
    if store.place_list.is_file():
        return True
    request = urllib.request.Request(LIST, headers={"User-Agent": "Mozilla/5.0"})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as answer:
            maps = orjson.loads(answer.read())["data"]
        write_json(store.place_list, {m["displayName"].lower(): _places(m) for m in maps if m.get("callouts") and m.get("xMultiplier")})
    except (OSError, ValueError, KeyError, TypeError):
        return False
    return True


def _places(row: dict) -> list[dict]:
    return [
        {
            "name": f"{SHORT.get(c['superRegionName'], c['superRegionName'])} {c['regionName']}".strip(),
            "pos": [c["location"]["x"], c["location"]["y"]],
        }
        for c in row["callouts"]
    ]


def by_square(places: list[Place], ground: Ground) -> dict:
    """The name for every square of a map, by walking distance."""
    names = sorted({p.name for p in places})
    if not places:
        return {"names": [], "squares": []}
    closest = ground.closest([p.pos for p in places])
    index = [names.index(p.name) for p in places] + [-1]
    inside = ~ground.shape.guessed.astype(bool) | ground.open
    squares = [index[n] if ok else -1 for n, ok in zip(closest.ravel().tolist(), inside.ravel().tolist(), strict=True)]
    return {"names": names, "squares": squares}
