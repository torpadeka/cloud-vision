"""The app as plain files with the made-up matches, for a web server without Python.

Only made-up matches may go in here. Real ones, Riot's pictures and the AI settings never do.
"""

from __future__ import annotations

import shutil
from dataclasses import replace
from pathlib import Path

from .library import Library
from .settings import Settings
from .store import write_json

COUNTED = ("players", "plans", "utility", "operator")
"""What the server counts when the page asks. Each is a method of the library and a folder of files."""


class NotSaved(Exception):
    """Why there are no files. The text is shown to the user."""


def folder_of(settings: Settings) -> Path:
    return settings.data / "demo"


def save(settings: Settings) -> list[str]:
    """Write everything the page reads, and return the IDs of the matches in it. What was there before is replaced."""
    if not (settings.web / "index.html").is_file():
        raise NotSaved("The web app is not built yet.")
    folder = folder_of(settings)
    # Without the GRID folder, no real match can be in the list.
    library = Library(replace(settings, grid=folder / "no-grid-data"))
    games = library.usable_samples()
    if not games or not all(library.is_ready(g.id) for g in games):
        raise NotSaved("The made-up matches are not there yet.")
    if folder.exists() and not (folder / "data" / "catalog.json").is_file():
        raise NotSaved(f"{folder} holds something else, so nothing was written there.")
    # Made next to the old one and swapped at the end, so a stopped run never leaves half a demo.
    new, old = folder.with_name("demo-new"), folder.with_name("demo-old")
    for left_over in (new, old):
        shutil.rmtree(left_over, ignore_errors=True)
    shutil.copytree(settings.web, new)

    store, data = library.store, new / "data"
    for game in games:
        for kind in COUNTED:
            write_json(data / kind / f"{game.id}.json", getattr(library, kind)(game.id))
    files = [path(g.id) for g in games for path in (store.game, store.report, store.site_chances, store.win_chances)]
    files += [path(name) for name in {g.map_file for g in games} for path in (store.map, store.places, store.drawing)]
    for file in files:
        # Some are missing on purpose, such as the site meter of a map that did not pass its test. The page says so.
        if file.is_file():
            (data / file.parent.name).mkdir(exist_ok=True)
            shutil.copyfile(file, data / file.parent.name / file.name)
    write_json(data / "catalog.json", library.for_page())
    try:
        if folder.exists():
            folder.rename(old)
        new.rename(folder)
    except OSError as error:  # Windows keeps a folder that another program has open
        raise NotSaved(f"{folder} could not be replaced ({error.strerror}). Close the program that uses it, then try again.") from error
    shutil.rmtree(old, ignore_errors=True)
    return [g.id for g in games]
