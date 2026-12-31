"""Riot's ability icons, so players recognize an ability at a glance.

Like the minimaps, they belong to Riot Games, are downloaded on the user's own computer and are
never part of the repo. Where one is missing, the page shows our own sign for the ability's type.
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor

import orjson

from .abilities import ABILITIES
from .maps import minimaps
from .store import Store

LIST = "https://valorant-api.com/v1/agents?isPlayableCharacter=true"
OTHER_NAMES = {"nebula-dissipate": "Nebula", "stars": "Astral Form"}
"""What Riot's list calls them."""
OLD = {"cascade": "https://static.wikia.nocookie.net/valorant/images/f/f8/Cascade.png/revision/latest/scale-to-width-down/128?format=original"}
"""Taken out of the game, so Riot's list no longer has it. This is the icon from the VALORANT wiki."""


def names(store: Store) -> list[str]:
    """IDs of the abilities whose icon is on this computer."""
    return [ability for ability in ABILITIES if store.ability_icon(ability).is_file()]


def download(store: Store, timeout: float = 15) -> list[str]:
    """Fetch the icons that are missing. Returns the abilities that still have none, for example without internet."""
    missing = [a for a in ABILITIES if not store.ability_icon(a).is_file()]
    if not missing:
        return []
    try:
        icons = {
            (agent["displayName"].lower(), ability["displayName"].lower()): str(ability["displayIcon"])
            for agent in orjson.loads(minimaps.get(LIST, timeout))["data"] for ability in agent["abilities"]
        }
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return missing

    def fetch(ability: str) -> None:
        about = ABILITIES[ability]
        listed = icons.get((about["agent"], OTHER_NAMES.get(ability, about["name"]).lower()), "")
        address = listed if listed.startswith(minimaps.HOST) else OLD.get(ability)
        try:
            image = minimaps.get(address, timeout) if address else b""
            if image.startswith(minimaps.PNG):
                path = store.ability_icon(ability)
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(image)
        except (OSError, ValueError):
            pass

    with ThreadPoolExecutor(4) as pool:
        list(pool.map(fetch, missing))
    return [a for a in missing if not store.ability_icon(a).is_file()]
