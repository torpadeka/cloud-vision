"""Import one map: read both files, write the rounds and a report of everything missing."""

from __future__ import annotations

import time
from collections import Counter
from pathlib import Path

import orjson
import zstandard

from ..abilities import ABILITIES
from ..catalog import Game
from ..store import Store, write_json
from .casts import read_casts
from .feed import Progress, lines
from .rounds import SIDES, Round, RoundReader

FORMAT = 1
"""Raise this when the file layout changes. Older files are then imported again."""

FULL_LOADOUT = 10_000
"""From this team loadout on, a round counts as a gun round. Includes light buys."""


class ImportFailed(Exception):
    """The text is shown to the user."""


def import_map(game: Game, source: Path, store: Store, progress: Progress | None = None) -> dict:
    """Import one map from a folder laid out like the GRID data repo. Returns the report."""
    began = time.perf_counter()
    feed = source / "val" / f"events_{game.series}_grid.jsonl.zst"
    abilities = source / "val-ability-supplements" / f"{game.series}.jsonl.zst"
    for file in (feed, abilities):
        if not file.is_file():
            raise ImportFailed(f"The match file {file.name} is missing. Download the match data again.")
    try:
        reader = RoundReader(game.game_id)
        for line in lines(feed, game.game_id.encode(), progress):
            reader.read(orjson.loads(line))
            if reader.finished:
                break
        casts = read_casts(abilities, game.game_id)
    except (OSError, ValueError, KeyError, TypeError, zstandard.ZstdError) as error:
        raise ImportFailed(f"The match files can't be read ({type(error).__name__}). Download the match data again.") from error

    match, report = _put_together(game, reader, casts)
    if not match["rounds"]:
        raise ImportFailed("GRID has no complete round for this map.")
    report["seconds"] = round(time.perf_counter() - began, 1)
    write_json(store.game(game.id), match)
    write_json(store.report(game.id), report)
    if progress:
        progress(1.0)
    return report


def _put_together(game: Game, reader: RoundReader, casts: list[dict]) -> tuple[dict, dict]:
    gaps: list[dict] = []

    def gap(what: str, text: str, rounds: list[int] | None = None) -> None:
        gaps.append({"what": what, "text": text, "rounds": rounds or []})

    kept = []
    for rnd in sorted(reader.rounds.values(), key=lambda r: r.number):
        if problem := rnd.problem():
            gap("round-left-out", f"GRID's round {rnd.number} was left out: {problem}.")
        else:
            kept.append(rnd)
    if not game.score or sum(game.score) == len(kept):
        # A cancelled round keeps its number in GRID's events, but nobody counts it. Without this,
        # the second pistol round would be round 14 in some matches.
        for number, rnd in enumerate(kept, 1):
            rnd.number = number

    casts = [c for c in casts if c["event"] not in reader.undone_casts]
    rounds = [_round(game, rnd, casts) for rnd in kept]
    players, teams = _players(kept), _teams(kept)
    _find_gaps(gap, game, reader, kept, rounds, casts, teams)

    bounds = reader.map_state.get("bounds")
    match = {
        "format": FORMAT,
        "id": game.id,
        "seriesId": game.series,
        "gameId": game.game_id,
        "number": game.number,
        "map": game.map,
        "date": game.date,
        "event": game.event,
        "madeUp": game.made_up,
        "bounds": [bounds["min"]["x"], bounds["min"]["y"], bounds["max"]["x"], bounds["max"]["y"]] if bounds else None,
        "teams": teams,
        "players": players,
        "rounds": rounds,
    }
    everything = Counter()
    for r in rounds:
        everything.update(
            positions=sum(map(len, r["positions"].values())), casts=len(r["casts"]), kills=len(r["kills"]),
            damage=len(r["damage"]), plants=bool(r["plant"]), defuses=bool(r["defuse"]),
            roughCasts=sum(c["precision"] == "rough" for c in r["casts"]),
        )
    report = {
        "format": FORMAT,
        "id": game.id,
        "counts": {"rounds": len(rounds), **everything},
        "playedAgain": sorted(set(reader.rolled_back)),
        "gaps": gaps,
    }
    return match, report


def _round(game: Game, rnd: Round, casts: list[dict]) -> dict:
    zero = rnd.barriers

    def at(ms: int) -> float:
        return (ms - zero) / 1000

    def spot(pos) -> list[float] | None:
        return [round(pos[0], 2), round(pos[1], 2)] if pos else None

    active = {p["id"]: p for team in rnd.teams for p in _active(team)}
    first = next((k for k in rnd.kills if k["kind"] == "enemy"), None)
    mine = [c for c in casts if rnd.start <= c["t"] <= rnd.end and c["player"] in active]
    return {
        "id": f"{game.id}:{rnd.number}",
        "n": rnd.number,
        "start": at(rnd.start),
        "decided": at(rnd.decided),
        "end": at(rnd.end),
        "winner": rnd.winner,
        "endReason": rnd.reason,
        "teams": {
            team["id"]: {
                "side": SIDES[team["side"]],
                "buy": buy(rnd.number, team.get("loadoutValue") or 0),
                "loadout": team.get("loadoutValue") or 0,
                "money": team.get("money") or 0,
            }
            for team in rnd.teams
        },
        "gear": {
            pid: {
                "items": [i["id"] for i in (p.get("inventory") or {}).get("items") or () if i["id"] != "melee"],
                "abilities": {a["id"]: a.get("charges") or 0 for a in p.get("abilities") or ()},
                "loadout": p.get("loadoutValue") or 0,
                "money": p.get("money") or 0,
            }
            for pid, p in active.items()
        },
        "positions": {
            pid: [[at(t), round(x, 2), round(y, 2)] for t, x, y in rnd.samples.get(pid, ())] for pid in active
        },
        "casts": [
            {"id": f"c{i}", "t": at(c["t"]), **{k: c[k] for k in ("player", "ability", "slot", "pos", "view", "velocity", "precision")}}
            for i, c in enumerate(mine, 1)
        ],
        "kills": [
            {
                "t": at(k["t"]), "kind": k["kind"], "killer": k["killer"], "victim": k["victim"], "with": k["with"],
                "assists": k["assists"], "first": k is first, "pos": spot(k["pos"]), "killerPos": spot(k["killerPos"]),
            }
            for k in rnd.kills
        ],
        "revives": [{"t": at(r["t"]), "player": r["player"], "by": r["by"]} for r in rnd.revives],
        "damage": [
            {"t": at(d["t"]), "from": d["from"], "to": d["to"], "with": source, "amount": amount, "pos": spot(d["pos"])}
            for d in rnd.damage
            for source, amount in d["sources"]
        ],
        "plant": _spike(rnd.plant, at, spot),
        "defuse": _spike(rnd.defuse, at, spot),
    }


def _spike(what: dict | None, at, spot) -> dict | None:
    return {"t": at(what["t"]), "player": what["player"], "pos": spot(what["pos"])} if what else None


def buy(number: int, loadout: int) -> str:
    """Round type of one team, checked in this order."""
    if number in (1, 13):
        return "pistol"
    return "gun" if loadout >= FULL_LOADOUT else "low"


def _active(team: dict) -> list[dict]:
    """Team lists sometimes hold substitutes who don't play."""
    return [p for p in team.get("players") or () if p.get("participationStatus") == "active" and p.get("character")]


def _players(rounds: list[Round]) -> list[dict]:
    found = {}
    for rnd in rounds:
        for team in rnd.teams:
            for p in _active(team):
                found[p["id"]] = {"id": p["id"], "name": p["name"].strip(), "team": team["id"], "agent": p["character"]["id"]}
    return sorted(found.values(), key=lambda p: (p["team"], p["name"].lower()))


def _teams(rounds: list[Round]) -> list[dict]:
    if not rounds:
        return []
    won = Counter(r.winner for r in rounds)
    return [{"id": t["id"], "name": t["name"].strip(), "score": won[t["id"]]} for t in rounds[0].teams]


def _find_gaps(gap, game: Game, reader: RoundReader, kept: list[Round], rounds: list[dict], casts: list[dict], teams: list[dict]) -> None:
    for rnd in kept:
        for team in rnd.teams:
            if (count := len(_active(team))) != 5:
                gap("players", f"Round {rnd.number}: {team['name'].strip()} had {count} active players.", [rnd.number])
    for r in rounds:
        if unseen := [p for p, samples in r["positions"].items() if not samples]:
            gap("no-positions", f"Round {r['n']}: no position for {len(unseen)} players.", [r["n"]])

    def count(what: str, text: str, wrong) -> None:
        if hits := [(r["n"], n) for r in rounds if (n := wrong(r))]:
            gap(what, text.format(n=sum(n for _, n in hits)), [n for n, _ in hits])

    count("kill-weapon", "{n} kills have no weapon recorded.", lambda r: sum(k["with"] is None and k["kind"] == "enemy" for k in r["kills"]))
    count("kill-position", "{n} kills have no position.", lambda r: sum(k["pos"] is None for k in r["kills"]))
    count("plant-player", "{n} plants have no player or position.", lambda r: bool(r["plant"] and not r["plant"]["pos"]))
    count("cast-position", "{n} ability uses have no position.", lambda r: sum(c["pos"] is None for c in r["casts"]))
    count("cast-name", "{n} ability uses have no name.", lambda r: sum(c["ability"] is None for c in r["casts"]))
    unknown = [(r["n"], _abilities_seen(r) - ABILITIES.keys()) for r in rounds]
    for new in sorted(set().union(*(ids for _, ids in unknown))):
        gap("ability-unknown", f'"{new}" is not in the app\'s ability list. It is shown with the type "other".', [n for n, ids in unknown if new in ids])
    if missing := len(reader.grid_casts - {c["event"] for c in casts}):
        gap("cast-missing", f"{missing} ability uses are in GRID's events but not in the ability file.")
    if game.score and sorted(t["score"] for t in teams) != sorted(game.score):
        gap("score", f"GRID's index says {_score(game.score)}, but the complete rounds give {_score([t['score'] for t in teams])}.")


def _abilities_seen(r: dict) -> set[str]:
    """Abilities that were used or hurt someone. GRID names weapons in the same field, but only abilities are in a player's ability list."""
    held = {ability for p in r["gear"].values() for ability in p["abilities"]}
    hurt = {hit["with"] for hit in r["kills"] + r["damage"]}
    return {c["ability"] for c in r["casts"] if c["ability"]} | hurt & held


def _score(score) -> str:
    return ":".join(str(n) for n in sorted(score, reverse=True))
