"""Writes made-up matches in GRID's own file format, so they pass through the same import as real ones."""

from __future__ import annotations

import csv
from datetime import datetime, timedelta
from pathlib import Path
from random import Random

import orjson
import zstandard

from .arena import CORNER, Arena
from .match import AFTER, Gear, PlayedMap, PlayedRound
from .simulate import Moment, Player, Vec

FULL_LOOK = 1.2
"""GRID doesn't repeat all positions with every event. Seconds between two times it does."""
FIDGET = 4.0
"""Centimeters. Real players never stand perfectly still, and the importer takes an unchanged position for an old one."""
FIDGETS = 0.25
"""How often a player does that between two looks. Like in real matches, some positions are more than 5 seconds old."""


def grid_xyz(at: Vec, corner: tuple[float, float] = CORNER) -> dict[str, float]:
    """Meters on the drawing to GRID's centimeters: x goes up on the drawing, y goes to the right. Zero is somewhere on the map."""
    right, up, z = at
    return {"x": round(up * 100 + corner[0], 3), "y": round(right * 100 + corner[1], 3), "z": round(z * 100, 3)}


def _flat(at: Vec, shift: tuple[float, float], corner: tuple[float, float]) -> dict[str, float]:
    """Event files hold no heights."""
    place = grid_xyz(at, corner)
    return {"x": round(place["x"] + shift[0], 3), "y": round(place["y"] + shift[1], 3)}


def _turned(v: Vec, scale: float = 1.0) -> dict[str, float]:
    return {"x": round(v[1] * scale, 6), "y": round(v[0] * scale, 6), "z": round(v[2] * scale, 6)}


class GridFile:
    """The event file and the ability file of one series."""

    def __init__(self, series_id: str, arena: Arena, starts: datetime):
        self.series, self.arena, self.now = series_id, arena, starts
        self.events: list[bytes] = []
        self.casts: list[bytes] = []
        left, low, right, high = arena.bounds
        corner, other = grid_xyz((left, low, 0), arena.corner), grid_xyz((right, high, 0), arena.corner)
        self._map = {
            "name": arena.name,
            "bounds": {"min": {k: corner[k] for k in "xy"}, "max": {k: other[k] for k in "xy"}},
        }

    def add_map(self, number: int, played: PlayedMap) -> str:
        """Write all rounds of one map and return its game ID."""
        self.game = f"{self.series}-game-{number}"
        self.played, self.number = played, number
        self.rng = Random(self.game)
        # Its own dice, so the rest of the match stays the same.
        self.nerves = Random(f"{self.game} fidgets")
        self.shift: dict[str, tuple[float, float]] = {}
        self.squad = {p.id: p for squad in played.players.values() for p in squad}
        self.score = {t.id: 0 for t in played.teams}
        game = {"type": "game", "id": self.game}
        self._event(self.now, "series-started-game", {"type": "series", "id": self.series}, game, {})
        for rnd in played.rounds:
            self._round(rnd)
        self._event(self.now, "series-ended-game", {"type": "series", "id": self.series}, game, {})
        self.now += timedelta(minutes=8)
        return self.game

    def _round(self, rnd: PlayedRound) -> None:
        zero = self.now + timedelta(seconds=rnd.buy_time)
        game, this = {"type": "game", "id": self.game}, {"type": "round", "id": f"round-{rnd.number}"}
        last_full, charges = -999.0, None
        for m in rnd.moments:
            when = zero + timedelta(seconds=m.t)
            if m.kind in ("start", "drop"):
                charges = m.data.get("charges")
                self._fidget(m.places, 1)
                state = self._full(rnd, m.places, charges)
                if m.kind == "start":
                    self._event(when, "game-started-round", game, this | {"state": {"sequenceNumber": rnd.number}}, state, full=True)
                else:
                    self._event(when, "round-ended-freezetime", this, {"type": "freezetime", "id": "freezetime"}, state, full=True)
                last_full = m.t
                continue
            who = {m.data[k] for k in ("player", "victim") if k in m.data}
            if m.kind == "look" or m.t - last_full >= FULL_LOOK:
                who, last_full = set(m.places), m.t
                self._fidget(m.places, FIDGETS)
            self._moment(when, m, rnd, self._part(m.places, who))
        self.now = zero + timedelta(seconds=rnd.moments[-1].t + AFTER)
        self.score[rnd.winner] += 1
        self._event(self.now, "game-ended-round", game, this, self._full(rnd, rnd.moments[-1].places, charges), full=True)

    def _fidget(self, places: dict[str, Vec], chance: float) -> None:
        for player in places:
            if self.nerves.random() < chance:
                self.shift[player] = (self.nerves.uniform(-FIDGET, FIDGET), self.nerves.uniform(-FIDGET, FIDGET))

    def _moment(self, when: datetime, m: Moment, rnd: PlayedRound, state: dict) -> None:
        def player(pid: str, change: dict | None = None) -> dict:
            # A dead player's fire can still hurt someone, but then nobody stands there.
            here = {"position": _flat(m.places[pid], self.shift[pid], self.arena.corner)} if pid in m.places else {}
            return {"type": "player", "id": pid, "state": {"id": pid, "game": here}, "stateDelta": {"id": pid, "round": change or {}}}

        d = m.data
        match m.kind:
            case "look":
                self._event(when, "game-set-gameClock", {"type": "game", "id": self.game}, {"type": "gameClock", "id": "gameClock"}, state)
            case "cast":
                event = self._event(when, "player-used-ability", player(d["player"]), {"type": "ability", "id": d["ability"]}, state)
                self._cast(when, m, event)
            case "damage":
                change = {"damageDealtSources": [{"source": {"name": d["source"]}, "damageAmount": d["amount"]}]}
                self._event(when, "player-damaged-player", player(d["player"], change), player(d["victim"]), state)
            case "kill":
                change = {
                    "weaponKills": {d["weapon"]: 1} if d["weapon"] else {},
                    "killAssistsReceivedFromPlayer": [{"playerId": a, "killAssistsReceived": 1} for a in d["assists"]],
                }
                self._event(when, "player-killed-player", player(d["player"], change), player(d["victim"]), state)
            case "revive":
                self._event(when, "player-revived-player", player(d["by"]), player(d["player"]), state)
            case "plant" | "defuse":
                what = f"{m.kind}Bomb"
                self._event(when, f"player-completed-{what}", player(d["player"]), {"type": what, "id": what}, state)
            case "win":
                team = {"type": "team", "id": rnd.winner, "stateDelta": {"id": rnd.winner, "round": {"won": True, "winType": rnd.reason}}}
                self._event(when, "team-won-round", team, {"type": "round", "id": f"round-{rnd.number}"}, state)

    def _event(self, when: datetime, kind: str, actor: dict, target: dict, state: dict, full: bool = False) -> str:
        number = len(self.events) + 1
        event = f"{self.series}-e{number}"
        games = [{"id": self.game, "sequenceNumber": self.number, **state}]
        self.events.append(orjson.dumps({
            "id": f"{self.series}-l{number}", "correlationId": f"{self.series}-c{number}", "occurredAt": _utc(when),
            "seriesId": self.series, "sequenceNumber": number,
            "events": [{
                "id": event, "type": kind, "actor": actor, "target": target, "includesFullState": full,
                "seriesState": {"id": self.series, "games": games},
            }],
        }))
        return event

    def _full(self, rnd: PlayedRound, places: dict[str, Vec], charges: dict[str, dict[str, int]] | None) -> dict:
        teams = []
        for team in self.played.teams:
            squad = self.played.players[team.id]
            teams.append({
                "id": team.id, "name": team.name, "side": rnd.sides[team.id], "score": self.score[team.id],
                "money": sum(rnd.gear[p.id].money for p in squad), "loadoutValue": sum(rnd.gear[p.id].value for p in squad),
                "players": [self._player(p, rnd.gear[p.id], places.get(p.id), (charges or {}).get(p.id, {})) for p in squad],
            })
        return {"map": self._map, "teams": teams}

    def _player(self, p: Player, gear: Gear, at: Vec | None, charges: dict[str, int]) -> dict:
        items = [{"id": i, "equipped": True, "quantity": 1} for i in ("melee", gear.weapon, gear.armor) if i]
        row = {
            "id": p.id, "name": p.name, "participationStatus": "active", "character": {"id": p.agent, "name": p.agent}, "alive": at is not None,
            "money": gear.money, "loadoutValue": gear.value, "inventory": {"items": items},
            "abilities": [{"id": a, "charges": n, "ready": n > 0} for a, n in charges.items()],
        }
        return row | ({"position": _flat(at, self.shift[p.id], self.arena.corner)} if at else {})

    def _part(self, places: dict[str, Vec], who: set[str]) -> dict:
        """Only what GRID mentions with a normal event: some players and where they are."""
        teams = []
        for team in self.played.teams:
            players = [
                {"id": p.id, "position": _flat(places[p.id], self.shift[p.id], self.arena.corner)}
                for p in self.played.players[team.id] if p.id in who and p.id in places
            ]
            teams.append({"id": team.id, "players": players})
        return {"teams": teams}

    def _cast(self, when: datetime, m: Moment, event: str) -> None:
        """One line of the ability file: the moments just before and after, and the exact one between them."""
        d, at = m.data, m.places[m.data["player"]]
        before = self.rng.randint(1, 199)

        def frame(ms: int) -> dict:
            place = tuple(a + v * ms / 1000 for a, v in zip(at, d["speed"], strict=True))
            return {"position": grid_xyz(place, self.arena.corner), "view": _turned(d["view"]), "velocity": _turned(d["speed"], 100)}

        self.casts.append(orjson.dumps({
            "series_id": self.series, "game_id": self.game, "grid_event_id": event, "in_grid": True, "occurred_at": _utc(when),
            "player_id": d["player"], "ability": d["ability"], "slot": d["slot"], "charges_consumed": 1,
            "frame_before": {"offset_ms": -before, **frame(-before)}, "frame_after": {"offset_ms": 200 - before, **frame(200 - before)},
            "interpolated": {"weight": round(before / 200, 3), **frame(0)}, "quality": "ok",
        }))

    def save(self, folder: Path) -> None:
        for name, rows in ((f"val/events_{self.series}_grid.jsonl.zst", self.events), (f"val-ability-supplements/{self.series}.jsonl.zst", self.casts)):
            path = folder / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(zstandard.compress(b"".join(row + b"\n" for row in rows)))


def _utc(when: datetime) -> str:
    return when.isoformat(timespec="milliseconds").replace("+00:00", "Z")


def write_table(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as file:
        out = csv.DictWriter(file, list(rows[0]), lineterminator="\n")
        out.writeheader()
        out.writerows(rows)
