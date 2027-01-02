"""The files that go on the public site: collects the real maps, and checks a folder before it is published.

Only maps leave the PC. A file made from one real match, such as its win chances, holds match content.
The real maps stay in a folder of their own, so they can be taken off the site by leaving that folder out.
"""

from __future__ import annotations

import gzip
import json
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .maps.content import ENOUGH_GAMES, drawing_problem, map_problem
from .maps.file import FORMAT as MAP_FORMAT
from .maps.flat import FORMAT as DRAWING_FORMAT
from .maps.versions import map_of
from .repo_check import Problem, check_file, never, picture_hashes
from .sample.arena import ARENAS
from .start import LINKS
from .store import Store, read_json, replace_folder, write_json

NOTICE_FILE = "data/real-maps.txt"
NOTICE = """The maps in this folder, except the made-up one, are shapes that CloudVision built from match data by GRID.
Each one combines many matches. They hold no players, teams, matches or times.

They are NOT under the MIT license of CloudVision's code. Commercial use is not allowed.
The names of the maps belong to Riot Games, which does not endorse this project.
"""
PER_MATCH = {"games", "reports", "site-chances", "win-chances", "players", "plans", "utility", "landings", "operator", "beaten", "similar"}
PER_CHOICE = {"lineups", "playbooks", "similar-plans", "player-plans"}
"""One team over several matches."""
MADE_UP = "demo-"
"""The IDs of all made-up series and matches start with this."""


class NotCollected(Exception):
    """Why there are no files. The text is shown to the user."""


@dataclass(frozen=True)
class Size:
    files: int
    plain: int
    packed: int
    """Bytes after compression, which is about what a browser downloads."""


@dataclass(frozen=True)
class Collected:
    folder: Path
    maps: dict[str, Size]
    left_out: dict[str, str]
    """Real maps that stay on the PC, and why."""

    @property
    def total(self) -> Size:
        every = self.maps.values()
        return Size(sum(s.files for s in every), sum(s.plain for s in every), sum(s.packed for s in every))


def folder_of(store: Store) -> Path:
    return store.root / "site-maps"


def collect(store: Store) -> Collected:
    """Gather the real maps in a folder laid out like the site. What was there before is replaced."""
    folder = folder_of(store)
    if folder.exists() and not (folder / NOTICE_FILE).is_file():
        raise NotCollected(f"{folder} holds something else, so nothing was written there.")
    new = folder.with_name(f"{folder.name}-new")
    shutil.rmtree(new, ignore_errors=True)
    maps, left_out = {}, {}
    for path in sorted((store.root / "maps").glob("*.json")):
        name = path.stem
        if not store.has_map(name, MAP_FORMAT):
            left_out[name] = f"it was built by another version. Run: uv run cloudvision build-map {map_of(name)}"
            continue
        shape = read_json(path)
        if shape["madeUp"]:
            continue
        if shape["games"] < ENOUGH_GAMES:
            left_out[name] = f"it comes from only {shape['games']} matches, and {ENOUGH_GAMES} are needed"
        elif not store.has_drawing(name, DRAWING_FORMAT):
            left_out[name] = f"it has no flat drawing yet. Run: uv run cloudvision build-map {map_of(name)}"
        else:
            # The names come from a public list of Riot's, which never leaves this computer.
            files = {f"data/maps/{name}.json": shape, f"data/drawings/{name}.json": read_json(store.drawing(name)) | {"names": []}}
            for file, value in files.items():
                write_json(new / file, value)
            maps[name] = _size([new / file for file in files])
    if not maps:
        raise NotCollected("\n".join(["No real map is ready for the site.", *(f"  {n}: {why}" for n, why in left_out.items())]))
    (new / NOTICE_FILE).write_text(NOTICE, encoding="utf-8", newline="\n")
    if problems := check(new):
        raise NotCollected("\n".join(["The maps did not pass the check.", *(f"  {p.path}: {p.reason}" for p in problems)]))
    try:
        replace_folder(new, folder)
    except OSError as error:
        raise NotCollected(f"{folder} could not be replaced ({error.strerror}). Close the program that uses it, then try again.") from error
    return Collected(folder, maps, left_out)


def _size(files: list[Path]) -> Size:
    contents = [f.read_bytes() for f in files]
    return Size(len(files), sum(map(len, contents)), sum(len(gzip.compress(c)) for c in contents))


def check(folder: Path, *pictures: Path) -> list[Problem]:
    """Find everything in this folder that must not be published. `pictures` are the folders with Riot's images.

    It needs no match data, so it also runs where the site is built. It can't know the names of real teams.
    """
    files = {f.relative_to(folder).as_posix(): f for f in sorted(folder.rglob("*")) if not f.is_dir()}
    if not files:
        return [Problem(str(folder), "there is nothing in it to check")]
    known, problems = picture_hashes(*pictures), []
    for path, file in files.items():
        content = file.read_bytes()
        in_data = path.startswith("data/")
        reason = never(path, content, known) or (_data_problem(path, content, files) if in_data else check_file(path, content, known) or _misplaced(path, content))
        if reason:
            problems.append(Problem(path, reason))
    return problems


def _misplaced(path: str, content: bytes) -> str | None:
    """Our own files all name their format. Outside `data`, none of the rules for them would apply."""
    found = _json(content) if path.endswith(".json") else None
    return "it is a data file outside the data folder" if isinstance(found, dict) and "format" in found else None


def _data_problem(path: str, content: bytes, files: dict[str, Path]) -> str | None:
    if path == NOTICE_FILE:
        return None
    if path == "data/catalog.json":
        return _catalog_problem(_json(content))
    if path == "data/start.json":
        return _start_problem(_json(content), files)
    _, kind, *rest = path.split("/")
    if len(rest) != 1 or not rest[0].endswith(".json"):
        return "the site has no use for this file"
    name = rest[0].removesuffix(".json")
    if kind in ("landings", "lineups") and _holds_confirmed(_json(content)):
        return "it holds a landing that someone confirmed by hand, with a personal note"
    if kind in PER_CHOICE:
        return _choice_problem(name, _json(content), files)
    if kind in PER_MATCH:
        return _match_problem(name, _json(content), _other(files, f"data/games/{name}.json"))
    if kind not in ("maps", "drawings", "places"):
        return "the site has no use for this file"
    shape = _other(files, f"data/maps/{name}.json")
    made_up = shape.get("madeUp") is True and name in ARENAS
    if kind == "places":
        return None if made_up else "only the made-up map may have place names, the others come from a public list of Riot's names"
    if found := (map_problem if kind == "maps" else drawing_problem)(content):
        return f"a map file must hold only the shape, but this one has {found}"
    mine = _json(content)
    if mine["map"] != name or shape.get("map") != name or mine["madeUp"] is not made_up:
        return "it doesn't belong to a map file of the same name"
    if not made_up and NOTICE_FILE not in files:
        return f"{NOTICE_FILE} is missing, which says that real maps are not under the MIT license"
    return None


def _holds_confirmed(value: Any) -> bool:
    if isinstance(value, dict):
        return value.get("label") == "confirmed" or any(map(_holds_confirmed, value.values()))
    return isinstance(value, list) and any(map(_holds_confirmed, value))


def _catalog_problem(catalog: Any) -> str | None:
    series = catalog.get("series") if isinstance(catalog, dict) else None
    if not isinstance(series, list) or not all(isinstance(s, dict) for s in series):
        return "it is not a list of matches"
    real = [s.get("id") for s in series if s.get("madeUp") is not True or not str(s.get("id")).startswith(MADE_UP)]
    return f"it lists {len(real)} real matches" if real else None


def _start_problem(content: Any, files: dict[str, Path]) -> str | None:
    """The first screen names matches and a team, and all of them must be made up."""
    if not isinstance(content, dict) or set(content) != {"format", *LINKS} or not all(content[k] is None or isinstance(content[k], dict) and set(content[k]) == fields for k, fields in LINKS.items()):
        return "it is not the list of links of the first screen"
    links = [content[k] for k in LINKS if content[k]]
    matches = [str(link["match"]) for link in links if "match" in link]
    if any(_match_problem(m, {}, _other(files, f"data/games/{m}.json")) for m in matches) or not all(str(k["team"]).startswith(MADE_UP) for k in links if "team" in k):
        return "it leads to a match or team that is not marked as made up"
    return None


def _match_problem(name: str, content: Any, match: dict) -> str | None:
    """Every file about one match needs the match next to it, and that one must be made up."""
    if not isinstance(content, dict):
        return "it can't be read"
    made_up = name.startswith(MADE_UP) and match.get("madeUp") is True and match.get("id") == name
    return None if made_up and content.get("id", name) == name else "it is made from a single match that is not marked as made up"


def _choice_problem(name: str, content: Any, files: dict[str, Path]) -> str | None:
    """One team over several matches, which are all in the name. Each of them must be there and made up."""
    team, *games = name.split("_")
    if not isinstance(content, dict) or content.get("team") != team or _game_ids(content) != games or not games:
        return "it doesn't say which matches it comes from"
    if not team.startswith(MADE_UP) or any(_match_problem(g, {}, _other(files, f"data/games/{g}.json")) for g in games):
        return "it is made from matches that are not all marked as made up"
    return None


def _game_ids(content: dict) -> list[str]:
    """The report has the players of each match next to its ID."""
    return sorted(str(g.get("id") if isinstance(g, dict) else g) for g in content.get("games") or [])


def _other(files: dict[str, Path], path: str) -> dict:
    found = _json(files[path].read_bytes()) if path in files else None
    return found if isinstance(found, dict) else {}


def _json(content: bytes) -> Any:
    try:
        return json.loads(content)
    except ValueError:
        return None
