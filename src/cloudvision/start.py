"""What the first screen of the public demo leads to: a round, a throw in 3D, a match summary and a tip.

Picked by rule each time the demo is made, so that no link breaks when the made-up matches change.
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

from .abilities import ABILITIES
from .catalog import Game
from .store import read_json

FORMAT = 1
LINKS = {
    "round": {"match", "n", "t", "text", "learned"},
    "throw": {"match", "n", "cast", "t", "player", "ability", "amount", "hurt"},
    "summary": {"match"},
    "tip": {"team", "name", "map", "side", "plan", "beaten", "worked"},
}
"""The four links and what each holds. `check-site` lets nothing else through."""
SOON = 10.0
"""Seconds. Damage this long after a throw is taken to be from it, if the player used that ability only once in the round."""
MIXED = ("Spread out", "Other shapes")
"""Plans that are a mix of different setups, which is a poor first example."""


def pick(data: Path, games: list[Game]) -> dict:
    """The links, from the files in the demo's data folder. A link is None if no match has anything for it."""
    newest = sorted(games, key=lambda g: (g.date, g.id), reverse=True)
    shown = _round(data, newest)
    # The summary is of the match that the round is from, so the two belong together.
    summary = shown["match"] if shown else newest[0].id if newest else None
    return {"format": FORMAT, "round": shown, "throw": _throw(data, newest), "summary": summary and {"match": summary}, "tip": _tip(data, newest)}


def missing(start: dict) -> list[str]:
    return [name for name in LINKS if not start[name]]


def _round(data: Path, games: list[Game]) -> dict | None:
    """The biggest swing of all matches, at its moment."""
    found = []
    for game in games:
        chances = _read(data / "win-chances" / f"{game.id}.json")
        if chances.get("on"):
            found += [(key["swing"], game.id, key, chances["learned"]) for key in chances["keyRounds"]]
    if not found:
        return None
    _, match, key, learned = max(found, key=lambda f: f[0])
    return {"match": match, "n": key["n"], "t": key["t"], "text": key["text"], "learned": learned}


def _throw(data: Path, games: list[Game]) -> dict | None:
    """The throw that did the most damage, of those that 3D can show."""
    maps = {name: _read(data / "maps" / f"{name}.json").get("check", {}).get("use3d") for name in {g.map_file for g in games}}
    found = [throw for game in games if maps[game.map_file] for throw in _throws(_read(data / "games" / f"{game.id}.json"))]
    return max(found, key=lambda t: t["amount"], default=None)


def _throws(match: dict) -> Iterator[dict]:
    players = {p["id"]: p for p in match["players"]}
    for rnd in match["rounds"]:
        for cast in rnd["casts"]:
            player, ability = cast["player"], cast["ability"]
            # With two of them, nobody can tell which one it was.
            alone = sum((c["player"], c["ability"]) == (player, ability) for c in rnd["casts"]) == 1
            if not alone or player not in players or ability not in ABILITIES or ABILITIES[ability].get("landing") == "not_possible":
                continue
            if cast["precision"] != "good" or not cast["pos"] or not any(cast["view"] or ()):
                continue
            hurt = [
                d for d in rnd["damage"]
                if (d["from"], d["with"]) == (player, ability) and 0 <= d["t"] - cast["t"] <= SOON and d["t"] <= rnd["decided"]
                and players[d["to"]]["team"] != players[player]["team"]
            ]
            if hurt:
                yield {
                    "match": match["id"], "n": rnd["n"], "cast": cast["id"], "t": cast["t"], "player": players[player]["name"],
                    "ability": ABILITIES[ability]["name"], "amount": sum(d["amount"] for d in hurt), "hurt": len({d["to"] for d in hurt}),
                }


def _tip(data: Path, games: list[Game]) -> dict | None:
    """The plan with the most beaten rounds of one team, from that team's latest match, which is where its report opens tips.

    Attack comes first: "Lean B" explains itself, and a defense called "2-3" doesn't.
    """
    found, seen = [], set()
    for game in games:
        beaten = None
        for team in game.team_ids:
            if (team, game.map_file) in seen:
                continue
            seen.add((team, game.map_file))
            beaten = beaten or _read(data / "beaten" / f"{game.id}.json")
            found += [((tip["side"] == "attack", tip["beaten"]), tip, game) for tip in beaten.get("tips", []) if tip["team"] == team and _is_clear(tip)]
    if not found:
        return None
    _, tip, game = max(found, key=lambda f: f[0])
    names = {t["id"]: t["name"] for t in _read(data / "games" / f"{game.id}.json")["teams"]}
    return {"team": tip["team"], "name": names[tip["team"]], "map": game.map_file, "side": tip["side"], "plan": tip["plan"], "beaten": tip["beaten"], "worked": tip["worked"]}


def _is_clear(tip: dict) -> bool:
    """The team's own rounds are enough, the plan has one meaning, and no idea was more common when the plan worked."""
    if tip["source"] != "team" or tip["buy"] != "gun" or tip["plan"] in MIXED or not tip.get("brief"):
        return False
    tried = {tuple(line["rounds"]) for line in tip["brief"]["lines"] if line["facts"][0].startswith("practice-")}
    copied = [fact for fact in tip["did"] if tuple(fact["examples"][:2]) in tried]
    return bool(copied) and all(fact["beaten"] * tip["worked"] >= fact["worked"] * tip["beaten"] for fact in copied)


def _read(path: Path) -> dict:
    return read_json(path) if path.is_file() else {}
