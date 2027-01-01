"""Searches a folder that is about to go online for real teams, players and matches.

`site_files.check` knows which files may be there, but not the names of real teams. Those come from the
public tables of the GRID data repo. They are only read, and nothing of them is written anywhere.
"""

from __future__ import annotations

import csv
import json
import re
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .repo_check import Problem

TABLES = ("games.csv", "teams.csv", "players.csv")
SHORT = 4
"""Letters. Shorter team names also turn up in shortened code by chance, such as T1."""

# A number behind the point of another one is not an ID.
NUMBER = re.compile(r"(?<!\d)(?<!\d\.)\d{7,}(?!\d)")
UUID = re.compile(r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}")


class NoTables(Exception):
    """Why nothing could be searched. The text is shown to the user."""


@dataclass(frozen=True)
class Names:
    teams: frozenset[str]
    players: frozenset[str]
    ids: frozenset[str]
    """Of series and of single maps."""


def read(grid: Path) -> Names:
    """Every real name and ID. An empty table would make every folder look clean, so that is an error."""
    try:
        games, teams, players = (_table(grid / "meta" / name) for name in TABLES)
        found = Names(
            teams=frozenset({*_all_names(teams), *(g[f"team{i}_name"].strip() for g in games for i in (1, 2))} - {""}),
            players=frozenset(_all_names(players)),
            ids=frozenset(g[name] for g in games for name in ("series_id", "game_id")),
        )
    except OSError as error:
        raise NoTables(f"{error.filename} can't be read. The search needs {', '.join(TABLES)} from the GRID data repo.") from error
    except KeyError as error:
        raise NoTables(f"A table in {grid / 'meta'} has no column {error}.") from error
    if not (found.teams and found.players and found.ids):
        raise NoTables(f"The tables in {grid / 'meta'} are empty.")
    return found


def search(folder: Path, names: Names) -> list[Problem]:
    """Files with a real ID or the name of a real team anywhere, or with a real player's name as a value.

    Many players are called like normal words, so their names inside a sentence don't count.
    """
    files = [f for f in sorted(folder.rglob("*")) if f.is_file()]
    if not files:
        return [Problem(str(folder), "there is nothing in it to search")]
    any_team, long_team = _any_of(names.teams), _any_of(t for t in names.teams if len(t) >= SHORT)
    problems = []
    for file in files:
        path = file.relative_to(folder).as_posix()
        text = f"{path}\n{file.read_bytes().decode('utf-8', 'replace')}"
        values = _values(file)
        if found := next((i for pattern in (NUMBER, UUID) for i in pattern.findall(text) if i in names.ids), None):
            problems.append(Problem(path, f"it has the ID of a real match: {found}"))
        elif found := long_team.search(text) if values is None else any_team.search("\n".join(values)):
            problems.append(Problem(path, f"it names a real team: {found[0]}"))
        elif real := sorted(names.players & (values or set())):
            problems.append(Problem(path, f"it names a real player: {real[0]}"))
    return problems


def _table(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def _all_names(rows: Iterable[dict[str, str]]) -> Iterator[str]:
    """Today's name and older ones."""
    for row in rows:
        yield from (name for part in (row["name"], *row["other_names"].split(";")) if (name := part.strip()))


def _any_of(names: Iterable[str]) -> re.Pattern[str]:
    return re.compile(rf"(?<!\w)(?:{'|'.join(map(re.escape, sorted(names, key=len, reverse=True))) or '(?!)'})(?!\w)")


def _values(file: Path) -> set[str] | None:
    """Every text in a JSON file, or None if it is no such file."""
    if file.suffix.lower() != ".json":
        return None
    try:
        todo: list[Any] = [json.loads(file.read_bytes())]
    except ValueError:
        return None
    found = set()
    while todo:
        match todo.pop():
            case dict() as named:
                found.update(named)
                todo += named.values()
            case list() as several:
                todo += several
            case str() as text:
                found.add(text)
    return found
