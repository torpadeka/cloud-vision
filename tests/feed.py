"""Writes tiny made-up matches in GRID's file format, one event at a time."""

from __future__ import annotations

import csv
from datetime import UTC, datetime, timedelta
from pathlib import Path

import orjson
import zstandard

from cloudvision.catalog import Game

START = datetime(2026, 1, 2, 12, 0, 0, tzinfo=UTC)
RED, BLUE = "m1", "m2"
TEAMS = {RED: [f"a{i}" for i in range(1, 6)], BLUE: [f"b{i}" for i in range(1, 6)]}


class Feed:
    """Builds the event lines and ability lines of one map."""

    def __init__(self, game_id: str = "game-1", series: str = "t1", map_name: str = "foundry"):
        self.game_id, self.series, self.map = game_id, series, map_name
        self.lines: list[bytes] = []
        self.casts: list[bytes] = []
        self.pos = {p: (100.0 * i, 0.0) for i, p in enumerate(TEAMS[RED] + TEAMS[BLUE])}
        self.sides = {RED: "attacker", BLUE: "defender"}
        self.loadout = {RED: 20_000, BLUE: 20_000}
        self.extra: list[dict] = []
        self.abilities = ["recon-bolt"]
        self.count = 0

    @staticmethod
    def when(t: float) -> str:
        return (START + timedelta(seconds=t)).isoformat(timespec="milliseconds").replace("+00:00", "Z")

    def event(self, t: float, kind: str, actor: dict, target: dict, full: bool = False, **more) -> str:
        self.count += 1
        event = {
            "id": f"{self.game_id}-e{self.count}", "type": kind, "actor": actor, "target": target,
            "includesFullState": full, "seriesState": {"id": self.series, "games": [self.state(full)]}, **more,
        }
        self.lines.append(orjson.dumps({
            "id": f"l{self.count}", "correlationId": "c", "occurredAt": self.when(t), "seriesId": self.series,
            "sequenceNumber": self.count, "events": [event],
        }))
        return event["id"]

    def state(self, full: bool) -> dict:
        def player(pid: str) -> dict:
            x, y = self.pos[pid]
            row = {"id": pid, "name": pid.upper(), "money": 100, "loadoutValue": 4000, "position": {"x": x, "y": y}}
            if full:
                row |= {
                    "participationStatus": "active", "character": {"id": "sova", "name": "sova"}, "alive": True,
                    "inventory": {"items": [{"id": "melee"}, {"id": "vandal"}, {"id": "heavyshield"}]},
                    "abilities": [{"id": a, "charges": 1, "ready": True} for a in self.abilities],
                }
            return row

        teams = [
            {"id": t, "name": f"Team {t} ", "side": self.sides[t], "money": 500, "loadoutValue": self.loadout[t],
             "players": [player(p) for p in who] + (self.extra if full and t == RED else [])}
            for t, who in TEAMS.items()
        ]
        bounds = {"min": {"x": -1000.0, "y": -1000.0}, "max": {"x": 5000.0, "y": 5000.0}}
        return {"id": self.game_id, "sequenceNumber": 1, "teams": teams, "map": {"name": self.map, "bounds": bounds}}

    def player(self, pid: str, change: dict | None = None) -> dict:
        x, y = self.pos[pid]
        return {"type": "player", "id": pid, "stateDelta": {"id": pid, "round": change or {}},
                "state": {"id": pid, "game": {"position": {"x": x, "y": y}}}}

    # Whole steps of a round

    def start(self, t: float, number: int) -> str:
        return self.event(t, "game-started-round", {"type": "game", "id": self.game_id},
                          {"type": "round", "id": f"round-{number}", "state": {"sequenceNumber": number}}, full=True)

    def drop(self, t: float) -> str:
        return self.event(t, "round-ended-freezetime", {"type": "round", "id": "round"}, {"type": "freezetime", "id": "f"}, full=True)

    def move(self, t: float, **spots: tuple[float, float]) -> None:
        self.pos |= spots
        self.event(t, "game-set-gameClock", {"type": "game", "id": self.game_id}, {"type": "gameClock", "id": "clock"})

    def hurt(self, t: float, who: str, victim: str, source: str, amount: int = 50) -> str:
        return self.event(t, "player-damaged-player",
                          self.player(who, {"damageDealtSources": [{"source": {"name": source}, "damageAmount": amount}]}), self.player(victim))

    def kill(self, t: float, who: str, victim: str, weapon: str | None = "vandal", assists: tuple[str, ...] = ()) -> str:
        change = {"weaponKills": {weapon: 1} if weapon else {}, "killAssistsReceivedFromPlayer": [{"playerId": a} for a in assists]}
        kind = "player-selfkilled-player" if who == victim else "player-killed-player"
        return self.event(t, kind, self.player(who, change), self.player(victim))

    def revive(self, t: float, who: str, victim: str) -> str:
        return self.event(t, "player-revived-player", self.player(who), self.player(victim))

    def plant(self, t: float, who: str | None) -> str:
        actor = self.player(who) if who else {"type": "team", "id": RED}
        kind = "player-completed-plantBomb" if who else "team-completed-plantBomb"
        return self.event(t, kind, actor, {"type": "plantBomb", "id": "plantBomb"})

    def win(self, t: float, team: str = RED, how: str = "opponentEliminated") -> str:
        return self.event(t, "team-won-round", {"type": "team", "id": team, "stateDelta": {"round": {"winType": how}}}, {"type": "round", "id": "r"})

    def end(self, t: float) -> str:
        return self.event(t, "game-ended-round", {"type": "game", "id": self.game_id}, {"type": "round", "id": "r"}, full=True)

    def undo(self, t: float, kind: str, event_id: str) -> None:
        a, action, b = kind.split("-")
        self.event(t, f"{a}-!{action}-{b}", {"type": a, "id": self.game_id}, {"type": b, "id": "x"}, revertedEventId=event_id)

    def round(self, t: float, number: int, winner: str = RED) -> None:
        """A complete, quiet round that takes 60 seconds."""
        self.start(t, number)
        self.drop(t + 20)
        self.move(t + 30)
        self.win(t + 50, winner)
        self.end(t + 57)

    def finish(self, t: float) -> None:
        self.event(t, "series-ended-game", {"type": "series", "id": self.series}, {"type": "game", "id": self.game_id}, full=True)

    def cast(self, t: float, who: str, ability: str = "recon-bolt", quality: str = "ok", before: int = -100, after: int = 100,
             in_grid: bool = True, between: bool = True) -> str | None:
        """Use an ability. The frames before and after stand 1 m to either side of the exact spot."""
        x, y = self.pos[who]
        event_id = self.event(t, "player-used-ability", self.player(who), {"type": "ability", "id": ability}) if in_grid else None

        def frame(dx: float, ms: int) -> dict:
            return {"offset_ms": ms, "position": {"x": x + dx, "y": y, "z": 200.0}, "view": {"x": 1.0, "y": 0.0, "z": 0.0}, "velocity": {"x": 0.0, "y": 0.0, "z": 0.0}}

        exact = {k: v for k, v in frame(0, 0).items() if k != "offset_ms"} | {"weight": 0.5}
        self.casts.append(orjson.dumps({
            "series_id": self.series, "game_id": self.game_id, "grid_event_id": event_id, "in_grid": in_grid,
            "occurred_at": self.when(t), "player_id": who, "ability": ability, "slot": "ABILITY_1", "charges_consumed": 1,
            "frame_before": frame(-100, before), "frame_after": frame(100, after), "interpolated": exact if between else None, "quality": quality,
        }))
        return event_id


def save(folder: Path, *feeds: Feed, score: tuple[int, int] | None = None) -> list[Game]:
    """Write one series with one or more maps, laid out like the GRID data repo."""
    series = feeds[0].series
    for name, parts in (("val/events_{}_grid.jsonl.zst", "lines"), ("val-ability-supplements/{}.jsonl.zst", "casts")):
        path = folder / name.format(series)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(zstandard.compress(b"".join(line + b"\n" for f in feeds for line in getattr(f, parts))))
    return [Game(f"{series}-{n}", series, f.game_id, n, f.map, "2026-01-02", "Test", score, (RED, BLUE)) for n, f in enumerate(feeds, 1)]


def table(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as file:
        out = csv.DictWriter(file, list(rows[0]))
        out.writeheader()
        out.writerows(rows)
