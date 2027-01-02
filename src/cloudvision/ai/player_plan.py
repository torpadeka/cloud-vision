"""The one page for the players: lines that code writes about one opponent, and the AI draft of each side.

A side is always the opponent's. Every sentence says what they did, never what they will do.
"""

from __future__ import annotations

import hashlib
from collections.abc import Sequence
from dataclasses import dataclass

import orjson

from ..abilities import ABILITIES
from ..analysis import lineups, playbook, plans, signs
from ..maps.file import GameMap
from ..maps.positions import EARLY
from ..store import Store, read_json, write_json
from .ask import INSTRUCTIONS as ANY_TEXT
from .check import check
from .facts import Fact, Line, fingerprint
from .prepared import Prepared
from .writer import Writer

FORMAT = 1
MOST, PLANS, SIGNS, SPOTS = 6, 2, 2, 3
ROUNDS = 3
"""A plan or an Operator is on the page if it was in at least this many rounds."""
LONGEST = 220
INSTRUCTIONS = ANY_TEXT + """
- Players read this page. Write one line for each fact, and cite only that one fact in it.
- Keep the whole count of the fact, such as "10 of 57 gun rounds". Be short and plain."""

HAVEN_DEFENSE = {
    "Balanced": "2 players near A, 1 near B and 2 near C",
    "One floating": "2 players near A, 2 near C and 1 elsewhere",
    "Heavy A": "3 players near A and 2 near C",
    "Heavy C": "2 players near A and 3 near C",
}


@dataclass(frozen=True)
class Planned(Fact):
    """A fact that is a line of the page."""

    label: str
    t: float
    """Where its rounds open, in seconds."""
    count: str
    """The phrase with the number of rounds, which an AI line has to keep."""
    caveat: str = ""
    """A sentence an AI line has to keep too, so that a sign which can come too late never reads as a safe one."""


@dataclass(frozen=True)
class Plan:
    """The lines of one team over several matches."""

    team: str
    name: str
    games: list[str]
    sides: dict[str, list[Planned]]

    def for_page(self, prepared: Prepared | None = None) -> dict:
        """The lines by code, or the AI's where one is prepared. Those were read by a person before, like an accepted draft."""
        ai = {side: _by_ai(prepared, facts) if prepared else {} for side, facts in self.sides.items()}
        return {
            "format": FORMAT, "team": self.team, "name": self.name, "games": [{"id": i} for i in self.games],
            "sides": {side: [_line(f, ai[side].get(f.id)) for f in facts] for side, facts in self.sides.items()},
        }


def of_team(matches: list[dict], team: str, name: str, map_file: str, game_map: GameMap | None) -> Plan:
    """The matches must be on the same version of one map, in any order. `name` is what the team is called now."""
    report = playbook.of_team(matches, team, map_file, game_map)
    repeated = lineups.find(matches, team, game_map.place if game_map else None)
    repeated["plans"] = signs.of_team(repeated, matches, map_file, game_map)
    sites = plans.tested(game_map.areas) if game_map else []
    return Plan(team, name, [g["id"] for g in report["games"]], {side: facts_for(report, repeated, name, sites, side) for side in plans.SIDES})


def facts_for(report: dict, repeated: dict, name: str, sites: list[str], side: str) -> list[Planned]:
    """The lines of one side, at most MOST. `report` is the playbook, `repeated` the lineups with their signs, `sites` those a plan can name.

    The names of each fact hold every phrase with a number or a site in it. `check` cuts cited names out whole, so the AI can
    only repeat such a phrase word for word, and can't swap two real numbers or sites within a sentence.
    """
    found: list[Planned] = []

    def add(label: str, text: str, names: Sequence[str], count: str, ids: Sequence[str], t: float, caveat: str = "") -> None:
        found.append(Planned(f"{side}-{len(found) + 1}", text, tuple(names), tuple(ids), label=label, t=t, count=count, caveat=caveat))

    players = repeated["players"]
    rounds = len(report["sides"][side]["rounds"])
    group = next((g for g in report["plans"]["groups"] if g["side"] == side), None)
    if group:
        gun = group["rounds"]
        shown = [(p, what) for p in group["plans"] if len(p["rounds"]) >= ROUNDS and (what := _positions(side, p["name"], sites))]
        for i, (plan, what) in enumerate(shown[:PLANS]):
            # Haven's "Other shapes" has no single description but still counts in the ranking.
            label = "Also used" if i else "Plan used"
            if i == 0 and len(plan["rounds"]) == len(group["plans"][0]["rounds"]):
                label = "Most used plan"
            count = _of(len(plan["rounds"]), gun, "gun round")
            add(label, f"{name} had {what} in {count}.", (name, what, count), count, plan["rounds"], EARLY)

    signed = []
    for one in repeated["plans"]["groups"]:
        if one["side"] == side:
            signed += [(sign, what) for p in one["plans"] if (what := _positions(side, p["name"], sites)) for sign in p["signs"]]
    signed = sorted(signed, key=lambda s: (-len(s[0]["followed"]), len(s[0]["rounds"])))[:SIGNS]
    for sign, what in signed:
        spot = _spot(repeated, side, sign)
        who, agent, ability = players[sign["player"]], _agent(sign["agent"]), _ability(sign["ability"])
        where, when = _from(spot["place"]), f"usually {_when(spot['t'])}"
        count = _of(len(sign["followed"]), len(sign["rounds"]), "gun round")
        late = f"In {len(sign['late'])} of those {len(sign['rounds'])} rounds the lineup came after {EARLY:.0f} seconds, too late to be a sign." if sign["late"] else ""
        text = f"When {who} ({agent}) used {ability} {where}, {when}, the team had {what} in {count}."
        names = (who, agent, ability, where, when, what, count, *([late.removesuffix(".")] if late else []))
        add("Spot it", f"{text} {late}".strip(), names, count, sign["followed"], spot["t"], late)

    if side == "attack" and group and (planted := _planted(group)):
        count, ids = planted
        add("Plants", f"They planted {count}.", (count,), count, ids, EARLY)

    operator = report["sides"][side]["operator"]
    if (holders := operator["holders"]) and len(holders[0]["rounds"]) >= ROUNDS:
        holder = holders[0]
        who, count = players[holder["player"]], _of(len(holder["rounds"]), rounds, "round")
        text, names = f"{who} started with an Operator in {count}.", (who, "Operator", count)
        at = next((s for s in operator["spots"] if s["player"] == holder["player"]), None)
        if at and at["place"] and len(at["rounds"]) >= 2:
            place = at["place"] if at["place"].startswith("near ") else f"in {at['place']}"
            stood = f"At {EARLY:.0f} seconds they were {place} in {len(at['rounds'])} of them"
            text, names = f"{text} {stood}.", (*names, stood)
        add("Operator", text, names, count, holder["rounds"], EARLY)

    taken = {(s["player"], s["agent"], s["ability"], s["spot"]) for s, _ in signed}
    spots = [
        (a, spot) for a in repeated["abilities"] if a["side"] == side
        for number, spot in enumerate(a["spots"], 1) if (a["player"], a["agent"], a["ability"], number) not in taken
    ]
    for used, spot in sorted(spots, key=lambda s: -s[1]["rounds"])[:SPOTS]:
        who, agent, ability = players[used["player"]], _agent(used["agent"]), _ability(used["ability"])
        where = "from the same spot"
        if place := spot["place"]:
            where += f" {place}" if place.startswith("near ") else f" in {place}"
        when, count = f"usually {_when(spot['t'])}", _of(spot["rounds"], rounds, "round")
        ids = list(dict.fromkeys(t["round"] for t in spot["throws"]))
        add("Repeated lineup", f"{who} ({agent}) used {ability} {where}, {when}, in {count}.", (who, agent, ability, where, when, count), count, ids, spot["t"])

    return found[:MOST]


def _positions(side: str, plan: str, sites: list[str]) -> str | None:
    """A plan told by where the players were, because players don't know our names for the plans. None if it can't be told."""
    if side == "attack":
        if plan == "Spread out":
            who = f"fewer than 3 players toward {', '.join(sites[:-1])} or {sites[-1]}"
        else:
            who = f"{'4 or 5' if plan.startswith(playbook.GROUP_UP) else '3'} players toward {plan.split()[-1]}"
    elif plan == "Other shapes":
        return None
    elif not (who := HAVEN_DEFENSE.get(plan)):
        # Such as "2-1, 2 between", see plans.name.
        shape, _, between = plan.partition(", ")
        parts = [(int(n), f"near {site}") for site, n in zip(sites, shape.split("-"), strict=True)]
        parts.append((int(between.split()[0]) if between else 0, "between the sites"))
        parts = [(n, where) for n, where in parts if n]
        said = [f"{n} {where}" for n, where in parts]
        said[0] = f"{parts[0][0]} {'player' if parts[0][0] == 1 else 'players'} {parts[0][1]}"
        who = f"{', '.join(said[:-1])} and {said[-1]}" if len(said) > 1 else said[0]
    return f"{who} at {EARLY:.0f} seconds"


def _planted(group: dict) -> tuple[str, list[str]] | None:
    """Where the spike went in their gun rounds, the most used site first, and those rounds."""
    sites: dict[str, list[str]] = {}
    unknown = []
    for plan in group["plans"]:
        for plant in plan["plants"]:
            sites.setdefault(plant["site"], []).extend(plant["rounds"])
        unknown += plan["siteUnknown"]
    parts = [(f"on {site}", ids) for site, ids in sorted(sites.items(), key=lambda s: (-len(s[1]), s[0]))]
    if unknown:
        parts.append(("on an unknown site", unknown))
    if not parts:
        return None
    said = [f"{where} in {len(ids)}" for where, ids in parts]
    said = f"{', '.join(said[:-1])} and {said[-1]}" if len(said) > 1 else said[0]
    return f"{said} of {group['rounds']} gun {'round' if group['rounds'] == 1 else 'rounds'}", [i for _, ids in parts for i in ids]


def _spot(repeated: dict, side: str, sign: dict) -> dict:
    return next(
        a for a in repeated["abilities"]
        if (a["side"], a["player"], a["agent"], a["ability"]) == (side, sign["player"], sign["agent"], sign["ability"])
    )["spots"][sign["spot"] - 1]


def _of(some: int, every: int, word: str) -> str:
    return f"{some} of {every} {word}{'' if every == 1 else 's'}"


def _from(place: str | None) -> str:
    """As the page says it, see `fromPlace` in the web app."""
    if place is None:
        return "from an unknown place"
    return place if place.startswith("near ") else f"from {place}"


def _when(t: float) -> str:
    """In the past, unlike `whenOf` in the web app."""
    seconds = round(abs(t))
    if not seconds:
        return "as the barriers dropped"
    return f"{seconds} s {'before the barriers dropped' if t < 0 else 'into the round'}"


def _agent(agent: str) -> str:
    return "KAY/O" if agent == "kay/o" else agent[:1].upper() + agent[1:]


def _ability(ability: str) -> str:
    return ABILITIES[ability]["name"] if ability in ABILITIES else ability.replace("-", " ").title()


def validate(text: str, cites: Sequence[str], facts: Sequence[Planned]) -> str | None:
    """The reason to remove an AI line, or None. It is the check of all AI text, and stricter: one fact, whole, and short."""
    fact = next((f for f in facts if [f.id] == list(cites)), None)
    if fact is None:
        return "it needs exactly one fact"
    if fact.count not in text or fact.caveat not in text:
        return "it leaves out the count or the warning of its fact"
    # A few of the code's own sentences are longer, and a draft may be as long as those.
    if len(text.strip()) > max(LONGEST, len(fact.text)):
        return "it is too long"
    return check(text, cites, facts)


def _line(fact: Planned, ai: Line | None = None) -> dict:
    """One line as the page gets it: the AI's words if there are any, otherwise the code's."""
    return {
        "label": fact.label, "text": ai.text if ai else fact.text, "facts": [fact.id], "rounds": list(fact.rounds),
        "model": ai.model if ai else None, "t": fact.t,
    }


def _name(facts: Sequence[Planned]) -> str:
    """The saved draft's name. Other facts have another one, so they never show an old draft."""
    return f"plan-{fingerprint(facts)}"


def _by_ai(writer: Writer | Prepared, facts: Sequence[Planned]) -> dict[str, Line]:
    """The AI's lines that pass the check, by fact. Never sends anything."""
    ai: dict[str, Line] = {}
    for line in writer.read(_name(facts), facts).lines:
        if line.model and validate(line.text, line.facts, facts) is None:
            ai.setdefault(line.facts[0], line)
    return ai


def draft(writer: Writer, facts: Sequence[Planned]) -> dict | None:
    """The saved AI draft of one side, or None if no line of it is the AI's. Never sends anything."""
    ai = _by_ai(writer, facts)
    if not ai:
        return None
    lines = [_line(f, ai.get(f.id)) for f in facts]
    key = hashlib.sha256(orjson.dumps(lines)).hexdigest()
    return {"key": key, "accepted": _accepted(writer.store, _name(facts)) == key, "lines": lines}


def write(writer: Writer, facts: Sequence[Planned]) -> tuple[dict | None, str | None]:
    """Ask the AI for a new draft. A failure keeps the draft from before, and comes back as the problem."""
    written = writer.write(_name(facts), facts, instructions=INSTRUCTIONS, validate=validate)
    return draft(writer, facts), written.problem


def accept(writer: Writer, facts: Sequence[Planned], key: str) -> dict | None:
    """The coach takes this draft. None if the saved one is another, so nobody accepts lines they haven't seen."""
    found = draft(writer, facts)
    if found is None or found["key"] != key:
        return None
    write_json(writer.store.accepted_plan(_name(facts)), {"key": key})
    return found | {"accepted": True}


def discard(store: Store, facts: Sequence[Planned]) -> None:
    """Back to the lines made by code."""
    store.accepted_plan(_name(facts)).unlink(missing_ok=True)
    store.text(_name(facts)).unlink(missing_ok=True)


def _accepted(store: Store, name: str) -> str | None:
    try:
        return read_json(store.accepted_plan(name))["key"]
    except (OSError, ValueError, KeyError, TypeError):  # never accepted, or a damaged file
        return None
