"""The list of matches: every VALORANT series, and why some maps can't be opened."""

from __future__ import annotations

import csv
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path

from .maps.versions import file_of

NOT_VALID = "GRID marked this match as not valid."
NOT_FINISHED = "This map was never finished."
NO_ABILITIES = "This match has no ability data."


@dataclass(frozen=True)
class Game:
    """One map of a series."""

    id: str
    series: str
    game_id: str
    number: int
    map: str
    date: str
    event: str
    score: tuple[int, int] | None
    team_ids: tuple[str, str]
    made_up: bool = False
    why_not: str | None = None
    """Why this map can't be opened, or None if it can."""

    @property
    def map_file(self) -> str:
        """The map file that shows the version this game was played on."""
        return file_of(self.map, self.date)


@dataclass(frozen=True)
class Series:
    id: str
    date: str
    event: str
    stage: str
    teams: tuple[tuple[str, str], ...]
    """Team IDs with the name used in this match."""
    games: tuple[Game, ...]
    made_up: bool = False


class Catalog:
    """Matches from one or more folders laid out like the GRID data repo."""

    def __init__(self, series: list[Series], team_names: dict[str, dict]):
        self.series = sorted(series, key=lambda s: (s.date, s.id), reverse=True)
        self.team_names = team_names
        self.games = {g.id: g for s in self.series for g in s.games}

    def usable(self, map_name: str | None = None, made_up: bool = False) -> list[Game]:
        return [
            g for g in self.games.values()
            if not g.why_not and g.made_up == made_up and map_name in (None, g.map)
        ]

    def for_page(self, imported: set[str]) -> dict:
        """What the web page needs. `imported` holds the maps that open right away."""
        return {
            "format": 1,
            "teams": self.team_names,
            "series": [
                {
                    "id": s.id,
                    "date": s.date,
                    "event": s.event,
                    "stage": s.stage,
                    "madeUp": s.made_up,
                    "teams": [{"id": i, "name": n} for i, n in s.teams],
                    "games": [
                        {
                            "id": g.id,
                            "n": g.number,
                            "map": g.map,
                            "mapFile": g.map_file,
                            "score": g.score,
                            "ready": g.id in imported,
                            "whyNot": g.why_not,
                        }
                        for g in s.games
                    ],
                }
                for s in self.series
            ],
        }


def read(*folders: tuple[Path, bool]) -> Catalog:
    """Build the list from folders like the GRID data repo. The flag marks made-up matches."""
    series: list[Series] = []
    names: dict[str, dict] = {}
    for folder, made_up in folders:
        if (folder / "meta" / "games.csv").is_file():
            found = _read_folder(folder, made_up)
            series += found
            names |= _team_names(folder, found)
    return Catalog(series, names)


def _read_folder(folder: Path, made_up: bool) -> list[Series]:
    rows = defaultdict(list)
    for row in _table(folder / "meta" / "games.csv"):
        if row["title"] == "val":
            rows[row["series_id"]].append(row)
    abilities = {p.name.split(".")[0] for p in (folder / "val-ability-supplements").glob("*.zst")}
    found = []
    for info in _table(folder / "val" / "series.csv"):
        sid = info["series_id"]
        numbers = Counter(r["game_number"] for r in rows[sid])
        games, teams = [], {}
        for r in sorted(rows[sid], key=lambda r: (r["session"], int(r["game_number"]))):
            why_not = _why_not(r, sid in abilities)
            # Two feeds hold two recordings, so a map number can appear twice. Only one of them is usable.
            twice = numbers[r["game_number"]] > 1 and why_not
            games.append(Game(
                id=f"{sid}-{r['game_number']}" + (f"-s{r['session']}" if twice else ""),
                series=sid,
                game_id=r["game_id"],
                number=int(r["game_number"]),
                map=r["map"],
                date=r["started_at"][:10],
                event=info["event"],
                score=(int(r["team1_score"] or 0), int(r["team2_score"] or 0)),
                team_ids=(r["team1_id"], r["team2_id"]),
                made_up=made_up,
                why_not=why_not,
            ))
            teams |= {r[f"team{i}_id"]: r[f"team{i}_name"].strip() for i in (1, 2)}
        found.append(Series(
            id=sid,
            date=(rows[sid][0]["started_at"] if rows[sid] else info["scheduled_start"])[:10],
            event=info["event"],
            stage=info["stage"],
            teams=tuple(teams.items()) or tuple(("", n.strip()) for n in info["teams"].split(" vs ")),
            games=tuple(games),
            made_up=made_up,
        ))
    return found


def _why_not(row: dict, has_abilities: bool) -> str | None:
    if row["session_valid"].lower() != "true":
        return NOT_VALID
    if row["finished"].lower() != "true":
        return NOT_FINISHED
    return None if has_abilities else NO_ABILITIES


def _team_names(folder: Path, series: list[Series]) -> dict[str, dict]:
    """Newest name per team ID, older names, and a hint when two teams share a name."""
    seen: dict[str, list[tuple[str, str, str]]] = defaultdict(list)
    for s in series:
        for tid, name in s.teams:
            if tid:
                seen[tid].append((s.date, name, s.event))
    newest = {tid: max(uses)[1] for tid, uses in seen.items()}
    shared = Counter(n.lower() for n in newest.values())
    out = {}
    for tid, uses in seen.items():
        name = newest[tid]
        older = sorted({n for _, n, _ in uses} - {name})
        years = sorted({d[:4] for d, _, _ in uses})
        hint = f"{len(uses)} matches, {years[0]}" + (f" to {years[-1]}" if len(years) > 1 else "")
        out[tid] = {"name": name, "older": older, "hint": hint if shared[name.lower()] > 1 else ""}
    return out


def _table(path: Path) -> list[dict]:
    with path.open(encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))
