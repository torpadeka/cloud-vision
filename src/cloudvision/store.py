"""All files the app writes go through here, so storage can change in one place."""

from __future__ import annotations

import os
import re
import shutil
import threading
import time
from pathlib import Path
from typing import Any

import orjson

SAFE_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9-]{0,80}")


class Store:
    """JSON files in the output folder."""

    MINIMAPS = "minimaps"
    ABILITY_ICONS = "ability-icons"

    def __init__(self, root: Path):
        self.root = root

    def game(self, map_id: str) -> Path:
        return self._path("games", map_id)

    def report(self, map_id: str) -> Path:
        return self._path("reports", map_id)

    def text(self, name: str) -> Path:
        """A saved AI text."""
        return self._path("ai-texts", name)

    def accepted_plan(self, name: str) -> Path:
        """Which AI draft of a player plan the coach accepted."""
        return self._path("accepted-plans", name)

    def our_plan(self, team: str, map_file: str, side: str) -> Path:
        """The coach's own text for one side against one team on one map. No AI ever reads it."""
        if not all(SAFE_ID.fullmatch(part) for part in (team, map_file, side)):
            raise ValueError(f"not a valid ID: {team!r}, {map_file!r}, {side!r}")
        # "_" is in no ID, so two of these never share a file.
        return self.root / "our-plans" / f"{team}_{map_file}_{side}.json"

    @property
    def confirmed_landings(self) -> Path:
        """Where players saw utility land, marked by hand. A folder of its own, so `remove_halves` finds what a killed run left."""
        return self.root / "confirmed-landings" / "confirmed-landings.json"

    def map(self, name: str) -> Path:
        """The finished shape of a map. It holds no match content."""
        return self._path("maps", name)

    def drawing(self, name: str) -> Path:
        """Our own flat drawing of a map, for the replay."""
        return self._path("drawings", name)

    def site_chances(self, map_id: str) -> Path:
        """The site meter's values for each round of one game."""
        return self._path("site-chances", map_id)

    def site_test(self, name: str) -> Path:
        """How well the site meter did on one map file."""
        return self._path("site-tests", name)

    def similar_index(self, name: str) -> Path:
        """Where teams stood in the gun rounds on one map file, and the test of similar rounds. It holds match content, so it is never published."""
        return self._path("similar-index", name)

    def win_chances(self, map_id: str) -> Path:
        """Round swings and key rounds of one game."""
        return self._path("win-chances", map_id)

    def win_test(self, name: str) -> Path:
        """How well the win chance did, for real or for made-up matches."""
        return self._path("win-tests", name)

    def rule_test(self, name: str) -> Path:
        """Which general rules held up, over all real matches. Only counts, nothing of a single match."""
        return self._path("rule-tests", name)

    @property
    def map_pictures(self) -> Path:
        """One page with a picture of every map, for a player to look over."""
        return self.root / "map-pictures" / "index.html"

    def places(self, name: str) -> Path:
        """Place names for every square of a map."""
        return self._path("places", name)

    @property
    def ai_settings(self) -> Path:
        """The AI service chosen in the app. It can hold a key, so nothing may copy or publish it."""
        return self.root / "settings" / "ai.json"

    def minimap(self, name: str) -> Path:
        """Riot's minimap image. It stays on this computer."""
        return self._path(self.MINIMAPS, name).with_suffix(".png")

    def ability_icon(self, ability: str) -> Path:
        """Riot's icon of an ability. It stays on this computer. Some IDs have an apostrophe, which the file name leaves out."""
        return self._path(self.ABILITY_ICONS, ability.replace("'", "")).with_suffix(".png")

    @property
    def minimap_list(self) -> Path:
        """Where each minimap image lies on the map."""
        return self.root / "cache" / "minimaps.json"

    @property
    def place_list(self) -> Path:
        """The downloaded public list of place names."""
        return self.root / "cache" / "place-names.json"

    def _path(self, folder: str, name: str) -> Path:
        if not SAFE_ID.fullmatch(name):
            raise ValueError(f"not a valid ID: {name!r}")
        return self.root / folder / f"{name}.json"

    def has_game(self, map_id: str, file_format: int) -> bool:
        """True if this map is imported in the current file format."""
        return _starts_with_format(self.game(map_id), file_format)

    def has_map(self, name: str, file_format: int) -> bool:
        """True if the shape of this map is built in the current file format."""
        return _starts_with_format(self.map(name), file_format)

    def has_drawing(self, name: str, file_format: int) -> bool:
        """True if the flat drawing of this map is made in the current file format."""
        return _starts_with_format(self.drawing(name), file_format)

    def has_site_chances(self, map_id: str, file_format: int) -> bool:
        """True if this game has site meter values in the current file format."""
        return _starts_with_format(self.site_chances(map_id), file_format)

    def has_site_test(self, name: str, file_format: int) -> bool:
        """True if the site meter was tested on this map file in the current file format."""
        return _starts_with_format(self.site_test(name), file_format)

    def has_similar_index(self, name: str, file_format: int) -> bool:
        """True if this map file has its setups for similar rounds in the current file format."""
        return _starts_with_format(self.similar_index(name), file_format)

    def has_win_chances(self, map_id: str, file_format: int) -> bool:
        """True if this game has round swings in the current file format, or a note that they are off."""
        return _starts_with_format(self.win_chances(map_id), file_format)

    def has_rule_test(self, name: str, file_format: int) -> bool:
        """True if the general rules were tested in the current file format."""
        return _starts_with_format(self.rule_test(name), file_format)

    def games(self, file_format: int) -> set[str]:
        """IDs of all maps that can be opened right away."""
        folder = self.root / "games"
        names = [p.stem for p in folder.glob("*.json")] if folder.is_dir() else []
        return {name for name in names if self.has_game(name, file_format)}


def _starts_with_format(path: Path, file_format: int) -> bool:
    if not path.is_file():
        return False
    with path.open("rb") as file:
        return file.read(40).startswith(b'{"format":%d,' % file_format)


def read_json(path: Path) -> Any:
    return orjson.loads(path.read_bytes())


def write_json(path: Path, value: Any, private: bool = False) -> None:
    """Write the whole file or nothing, so a stopped run never leaves half a file. Only this user can read a private file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    half = path.with_name(f"{path.name}.{os.getpid()}.{threading.get_ident()}.half")
    try:
        half.touch(0o600 if private else 0o666)
        half.write_bytes(orjson.dumps(value))
        for wait in (0.05, 0.2, 0.5, None):
            try:
                os.replace(half, path)
                break
            except PermissionError:  # Windows: someone is reading the old file
                if wait is None:
                    raise
                time.sleep(wait)
    finally:
        half.unlink(missing_ok=True)


def replace_folder(new: Path, folder: Path) -> None:
    """Swap a finished folder in, so a stopped run never leaves half of it. On Windows, this fails while another program has it open."""
    old = folder.with_name(f"{folder.name}-old")
    shutil.rmtree(old, ignore_errors=True)
    if folder.exists():
        folder.rename(old)
    new.rename(folder)
    shutil.rmtree(old, ignore_errors=True)


def remove_halves(root: Path) -> None:
    """Clean up after a run that was killed."""
    for half in root.glob("*/*.half"):
        half.unlink(missing_ok=True)
