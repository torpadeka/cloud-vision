"""The app as plain files with the made-up matches, for a web server without Python.

Only made-up matches may go in here. Real ones, Riot's pictures and the AI settings never do.
"""

from __future__ import annotations

import shutil
from collections.abc import Iterator
from dataclasses import replace
from itertools import combinations
from pathlib import Path

from . import start
from .ai.prepared import Prepared
from .ai.tips import brief
from .catalog import Game
from .library import Library
from .settings import Settings
from .site_files import NOTICE, NOTICE_FILE
from .store import read_json, replace_folder, write_json

COUNTED = ("players", "plans", "utility", "landings", "operator", "beaten", "similar")
"""What the server counts when the page asks. Each is a method of the library and a folder of files."""


def choice_name(team: str, games: tuple[str, ...]) -> str:
    """The files with one team's lineups and report over these matches. The page builds the same name, see `loadLineups`."""
    return "_".join((team, *sorted(games)))


def choices(games: list[Game]) -> Iterator[tuple[str, tuple[str, ...]]]:
    """Every choice of matches that a coach can make for lineups and the report: each team, with two or more of its matches on one map."""
    sets: dict[tuple[str, str], list[str]] = {}
    for game in games:
        for team in game.team_ids:
            sets.setdefault((team, game.map_file), []).append(game.id)
    for (team, _), ids in sets.items():
        for number in range(2, len(ids) + 1):
            yield from ((team, some) for some in combinations(ids, number))


class NotSaved(Exception):
    """Why there are no files. The text is shown to the user."""


def folder_of(settings: Settings) -> Path:
    return settings.data / "demo"


def on_map(settings: Settings, name: str) -> Settings:
    """Settings for made-up matches on a real map. They get a folder of their own, so they never mix with real matches on that map."""
    return replace(settings, data=settings.data / f"demo-on-{name}")


def save(settings: Settings, folder: Path | None = None, prepared: Prepared | None = None) -> list[str]:
    """Write everything the page reads, and return the IDs of the matches in it. What was there before is replaced."""
    prepared = prepared or Prepared()
    if not (settings.web / "index.html").is_file():
        raise NotSaved("The web app is not built yet.")
    folder = folder or folder_of(settings)
    # Without the GRID folder, no real match can be in the list.
    library = Library(replace(settings, grid=folder / "no-grid-data"), with_confirmed=False)
    games = library.usable_samples()
    if not games or not all(library.is_ready(g.id) for g in games):
        raise NotSaved("The made-up matches are not there yet.")
    if folder.exists() and not (folder / "data" / "catalog.json").is_file():
        raise NotSaved(f"{folder} holds something else, so nothing was written there.")
    # Made next to the old one and swapped at the end, so a stopped run never leaves half a demo.
    new = folder.with_name("demo-new")
    shutil.rmtree(new, ignore_errors=True)
    shutil.copytree(settings.web, new)

    store, data = library.store, new / "data"
    for game in games:
        for kind in COUNTED:
            data_file = getattr(library, kind)(game.id)
            if kind == "beaten":
                for tip in data_file["tips"]:
                    tip["brief"] = brief(tip, prepared)
                    prepared.note(tip["brief"]["lines"] if tip["brief"] else ())
            write_json(data / kind / f"{game.id}.json", data_file)
    for team, some in choices(games):
        plan = library.planned(team, some)
        plan = plan and plan.for_page(prepared)
        prepared.note(line for side in (plan["sides"].values() if plan else ()) for line in side)
        write_json(data / "lineups" / f"{choice_name(team, some)}.json", library.lineups(team, some))
        write_json(data / "playbooks" / f"{choice_name(team, some)}.json", library.playbook(team, some))
        write_json(data / "player-plans" / f"{choice_name(team, some)}.json", plan)
        write_json(data / "similar-plans" / f"{choice_name(team, some)}.json", library.similar_plans(team, some))
    files = [path(g.id) for g in games for path in (store.game, store.report, store.site_chances, store.win_chances)]
    files += [path(name) for name in {g.map_file for g in games} for path in (store.map, store.places, store.drawing)]
    for file in files:
        # Some are missing on purpose, such as the site meter of a map that did not pass its test. The page says so.
        if file.is_file():
            (data / file.parent.name).mkdir(exist_ok=True)
            shutil.copyfile(file, data / file.parent.name / file.name)
    if any(not read_json(file)["madeUp"] for file in (data / "maps").glob("*.json")):
        (new / NOTICE_FILE).write_text(NOTICE, encoding="utf-8", newline="\n")
    write_json(data / "catalog.json", library.for_page())
    write_json(data / "start.json", start.pick(data, games))
    try:
        replace_folder(new, folder)
    except OSError as error:
        raise NotSaved(f"{folder} could not be replaced ({error.strerror}). Close the program that uses it, then try again.") from error
    return [g.id for g in games]
