"""Turn one map's GRID events into rounds.

Two things need care:
- Matches are sometimes rolled back after a technical problem. GRID then sends an event
  with a "!" for everything that no longer counts. `RoundReader` undoes exactly those.
- Most events carry only part of the state. A missing field means "not mentioned", never
  "removed", so only the full state at the barrier drop is used for sides and gear.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from .feed import milliseconds

SIDES = {"attacker": "attack", "defender": "defense"}
END_REASONS = {"opponentEliminated", "bombDefused", "bombExploded", "timeExpired"}

KILLING_BLOW = 1000
"""GRID names no weapon when an ability kills. The damage right before, in ms, does."""


@dataclass
class Round:
    """One round while it is being read. Times are milliseconds since 1970."""

    number: int
    start: int
    barriers: int | None = None
    decided: int | None = None
    end: int | None = None
    winner: str | None = None
    reason: str | None = None
    teams: list[dict] = field(default_factory=list)
    samples: dict[str, list[tuple[int, float, float]]] = field(default_factory=dict)
    kills: list[dict] = field(default_factory=list)
    damage: list[dict] = field(default_factory=list)
    revives: list[dict] = field(default_factory=list)
    plant: dict | None = None
    defuse: dict | None = None
    down: set[str] = field(default_factory=set)

    def problem(self) -> str | None:
        """Say why this round can't be used, or None."""
        if self.barriers is None or not self.teams:
            return "the barriers never dropped"
        if self.winner is None or self.decided is None:
            return "it has no winner"
        if self.reason not in END_REASONS:
            return "how it ended is not recorded"
        if self.end is None:
            return "it never ended"
        return None


class RoundReader:
    """Feed it every event line of one map, in order. The rounds are in `rounds`."""

    def __init__(self, game_id: str):
        self.game_id = game_id
        self.rounds: dict[int, Round] = {}
        self.map_state: dict[str, Any] = {}
        self.finished = False
        self.rolled_back: list[int] = []
        self.undone_casts: set[str] = set()
        self.grid_casts: set[str] = set()
        self._round: Round | None = None
        self._undo: dict[str, Callable[[], None]] = {}
        self._handlers = {
            "game-started-round": self._round_started,
            "round-ended-freezetime": self._barriers_dropped,
            "player-used-ability": self._cast,
            "player-damaged-player": self._damage,
            "player-killed-player": self._kill,
            "player-selfkilled-player": self._kill,
            "player-teamkilled-player": self._kill,
            "player-revived-player": self._revive,
            "player-selfrevived-player": self._revive,
            "player-completed-plantBomb": self._plant,
            "team-completed-plantBomb": self._plant,
            "player-completed-defuseBomb": self._defuse,
            "team-completed-defuseBomb": self._defuse,
            "team-won-round": self._won,
            "game-ended-round": self._round_ended,
            "series-ended-game": self._map_ended,
        }

    def read(self, envelope: dict) -> None:
        now = milliseconds(envelope["occurredAt"])
        for event in envelope["events"]:
            if "!" in event["type"]:
                if undo := self._undo.pop(event.get("revertedEventId", ""), None):
                    undo()
                continue
            state = self._map_in(event)
            if event["type"] == "game-started-round":
                self._round = None
            if (handler := self._handlers.get(event["type"])) and (undo := handler(now, event, state)):
                self._undo[event["id"]] = undo
            if state and self._round:
                self._note_positions(now, state)

    def _map_in(self, event: dict) -> dict | None:
        """This map's part of the state, if the event carries one."""
        games = (event.get("seriesState") or {}).get("games") or ()
        return next((g for g in games if g.get("id") == self.game_id), None)

    # Each handler returns how to undo what it did.

    def _round_started(self, now: int, event: dict, state: dict | None):
        if event["actor"]["id"] != self.game_id:
            return None
        if state:
            self.map_state = state.get("map") or self.map_state
        number = event["target"]["state"]["sequenceNumber"]
        self._round = self.rounds[number] = started = Round(number, now)

        def undo():
            if self.rounds.get(number) is started:
                del self.rounds[number]
                self.rolled_back.append(number)
            if self._round is started:
                self._round = None

        return undo

    def _barriers_dropped(self, now: int, event: dict, state: dict | None):
        rnd = self._round
        if rnd is None or state is None or not event.get("includesFullState"):
            return None
        rnd.barriers, rnd.teams = now, state["teams"]

        def undo():
            rnd.barriers, rnd.teams = None, []

        return undo

    def _cast(self, now: int, event: dict, state: dict | None):
        # Position and aim come from the ability file. Here we only note what counts.
        if state is None:
            return None
        self.grid_casts.add(event["id"])

        def undo():
            self.grid_casts.discard(event["id"])
            self.undone_casts.add(event["id"])

        return undo

    def _damage(self, now: int, event: dict, state: dict | None):
        actor, target = event["actor"], event["target"]
        return self._add("damage", {
            "t": now,
            "from": actor["id"],
            "to": target["id"],
            "sources": [
                ((s.get("source") or {}).get("name"), s.get("damageAmount", 0))
                for s in _change(actor).get("damageDealtSources", ())
            ],
            "pos": _position(target),
        })

    def _kill(self, now: int, event: dict, state: dict | None):
        actor, target = event["actor"], event["target"]
        kind = {"player-killed-player": "enemy", "player-teamkilled-player": "team"}.get(event["type"], "self")
        change = _change(actor)
        return self._add("kills", {
            "t": now,
            "kind": kind,
            "killer": actor["id"],
            "victim": target["id"],
            "with": next(iter(change.get("weaponKills") or change.get("weaponTeamkills") or ()), None)
            or self._killing_blow(now, actor["id"], target["id"]),
            "assists": [a["playerId"] for a in change.get("killAssistsReceivedFromPlayer") or () if a.get("playerId")],
            "pos": _position(target),
            "killerPos": None if kind == "self" else _position(actor),
        }, down=target["id"])

    def _killing_blow(self, now: int, killer: str, victim: str) -> str | None:
        """What the killer hurt the victim with right before the kill."""
        for hit in reversed(self._round.damage if self._round else ()):
            if now - hit["t"] > KILLING_BLOW:
                break
            if (hit["from"], hit["to"]) == (killer, victim) and hit["sources"]:
                return hit["sources"][-1][0]
        return None

    def _revive(self, now: int, event: dict, state: dict | None):
        actor, target = event["actor"], event["target"]
        return self._add("revives", {"t": now, "player": target["id"], "by": actor["id"]}, up=target["id"])

    def _add(self, name: str, item: dict, down: str | None = None, up: str | None = None):
        rnd = self._round
        if rnd is None:
            return None
        found = getattr(rnd, name)
        found.append(item)
        was_down = set(rnd.down)
        if down:
            # The place of death is the last thing we know about this player for now.
            if item["pos"]:
                _note(rnd, item["t"], down, *item["pos"])
            rnd.down.add(down)
        if up:
            rnd.down.discard(up)

        def undo():
            found[:] = [x for x in found if x is not item]
            if down or up:
                rnd.down = was_down

        return undo

    def _plant(self, now: int, event: dict, state: dict | None):
        return self._spike("plant", now, event)

    def _defuse(self, now: int, event: dict, state: dict | None):
        return self._spike("defuse", now, event)

    def _spike(self, name: str, now: int, event: dict):
        rnd, actor = self._round, event["actor"]
        if rnd is None:
            return None
        by_player = actor["type"] == "player"
        before = getattr(rnd, name)
        if before and (before["player"] or not by_player):
            return None
        setattr(rnd, name, {
            "t": now,
            "player": actor["id"] if by_player else None,
            "pos": _position(actor) if by_player else None,
        })
        return lambda: setattr(rnd, name, before)

    def _won(self, now: int, event: dict, state: dict | None):
        rnd = self._round
        if rnd is None:
            return None
        rnd.winner, rnd.decided = event["actor"]["id"], now
        rnd.reason = _change(event["actor"]).get("winType")

        def undo():
            rnd.winner = rnd.decided = rnd.reason = None

        return undo

    def _round_ended(self, now: int, event: dict, state: dict | None):
        rnd = self._round
        if rnd is None or event["actor"]["id"] != self.game_id:
            return None
        rnd.end, self._round = now, None

        def undo():
            rnd.end, self._round = None, rnd

        return undo

    def _map_ended(self, now: int, event: dict, state: dict | None):
        if event["target"]["id"] != self.game_id:
            return None
        self.finished = True

        def undo():
            self.finished = False

        return undo

    def _note_positions(self, now: int, state: dict) -> None:
        rnd = self._round
        for team in state.get("teams") or ():
            for player in team.get("players") or ():
                pos = player.get("position")
                if pos and player.get("alive") is not False and player["id"] not in rnd.down:
                    _note(rnd, now, player["id"], pos["x"], pos["y"])


def _note(rnd: Round, now: int, player: str, x: float, y: float) -> None:
    """Keep a position only when it changed, because GRID repeats the last one it knows."""
    samples = rnd.samples.setdefault(player, [])
    if not samples or samples[-1][1:] != (x, y):
        samples.append((now, x, y))


def _change(actor: dict) -> dict:
    """What this event changed for the round."""
    return (actor.get("stateDelta") or {}).get("round") or {}


def _position(who: dict) -> tuple[float, float] | None:
    pos = ((who.get("state") or {}).get("game") or {}).get("position")
    return (pos["x"], pos["y"]) if pos else None
