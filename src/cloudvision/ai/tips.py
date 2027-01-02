"""A short, replayable brief from the same evidence as the beaten-plan tables."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import asdict

from ..abilities import ABILITIES
from ..analysis.beaten import TYPES
from .check import check
from .facts import Fact, Line, fingerprint, own_sentences
from .prepared import Prepared
from .service import Off
from .writer import Writer

HEADINGS = {"spot": "Spot it", "beaten": "When it was beaten", "watch": "Watch", "practice": "Test in practice"}

# The model can change the framing, never the action, timing or comparison. Keeping
# the clauses intact also prevents swapping two genuine numbers or two genuine sites.
LEADS = {
    "Look for": ("Check for", "Pick out"),
    "Compare": ("Review", "Watch"),
    "Try": ("Practice", "Rehearse"),
    "In these rounds,": ("In the sample,", "Across these rounds,"),
}
INSTRUCTIONS = """Write a short counter tip for a VALORANT coach. Use one line per fact, at most {max_lines}.
Cite exactly its single ID. The prefix of each ID gives the section, in order: Spot it, When it was beaten,
Watch, Test in practice. Write a concise coaching cue for each. Keep the complete evidence after the opening
phrase verbatim, including both counts and all limits. Choose the most natural opening for each line:
""" + "\n".join(f'- "{lead}" may also be "{a}" or "{b}".' for lead, (a, b) in LEADS.items()) + """
Only practice lines may suggest an action. Never add a cause, promise, outcome, new tactic or round number.
The app attaches the section titles and actual replay links. Return only text and fact IDs."""


def _action(key: str, side: str) -> tuple[str, str, tuple[str, ...]] | None:
    """The observation, drill and any place both cite. The lineup can name the same place."""
    if key == "operator":
        return f"one of the {side} started with an Operator", "starting the round with an Operator", ()
    kind, _, place = key.partition("-")
    if kind == "near":
        site, _, least = place.partition("-")
        if site and least in ("2", "3"):
            return (f"at least {least} {side} were near {site} at 10 seconds",
                    f"having at least {least} {side} near {site} at 10 seconds", (f"near {site}",))
    if kind == "setup":
        return (f"{side} used utility near {place} before the barriers dropped",
                f"using utility near {place} before the barriers drop", (f"near {place}",))
    if kind in TYPES:
        what = f"{TYPES[kind].lower()} near {place} in the first 20 seconds"
        return f"{side} used {what}", f"using {what}", (f"near {place}",)
    return None


def _share(seen: int, total: int) -> str:
    if total == 1:
        return "the only round"
    if seen == total:
        return f"all {total} rounds"
    return f"{seen} of the {total} rounds"


def _comparison(tip: dict, action: dict) -> str:
    """Wins and losses belong to the team running the plan, not the side in the drill."""
    team = "attackers" if tip["side"] == "attack" else "defenders"
    losses = _share(action["beaten"], tip["beaten"])
    text = f"This happened in {losses} the {team} lost"
    wins = tip["worked"]
    if not wins:
        return f"{text}. The {team} won no rounds with this plan."
    if not action["worked"]:
        none = "the only round" if wins == 1 else f"any of the {wins} rounds"
        text += f". It didn't happen in {none} the {team} won"
    else:
        text += f' and in {_share(action["worked"], wins)} the {team} won'
    if action.get("same"):
        text += " (just as common when it worked)"
    return text + "."


def facts_for(tip: dict) -> list[Fact]:
    if not tip["source"] or not tip["watch"]:
        return []
    watch = tuple(w["round"] for w in tip["watch"])
    opponents = "defenders" if tip["side"] == "attack" else "attackers"
    plan = tip["plan"]
    shape = f'the "{plan}" shape'
    if plan.startswith("Group up toward "):
        shape = f'at least 4 attackers toward {plan.split()[-1]}'
    elif plan.startswith("Lean "):
        shape = f'3 attackers toward {plan.split()[-1]}'
    elif plan == "Other shapes":
        shape = "how the defenders split across the sites"
    elif plan == "Spread out":
        shape = "how the attackers spread across the map"
    spot = Fact("spot", f"Look for {shape} at 10 seconds.", (plan,), watch)
    if sign := tip.get("sign"):
        ability = ABILITIES[sign["ability"]]["name"]
        agent = "KAY/O" if sign["agent"] == "kay/o" else sign["agent"].replace("-", " ").title()
        place = sign["place"]
        where = place if place.startswith("near ") else f"from {place}"
        count = f'{len(sign["followed"])} of {len(sign["rounds"])} gun rounds with that lineup'
        if plan in ("Other shapes", "Spread out"):
            detail = f'This team fell into the "{plan}" group in {count}. That group covers several setups.'
        else:
            detail = f"This team used the plan in {count}."
        text = f"Look for {agent} using {ability} {where}. {detail}"
        spot = Fact("spot", text, (agent, ability, place), tuple(sign["times"]))

    observations, drills = [], []
    positions_included = set()
    for action in tip["did"]:
        examples = tuple(action.get("examples", action["rounds"])[:2])
        forms = _action(action["id"], opponents)
        if not examples or not forms:
            continue
        # Two and three players in the same area would be two versions of the same drill.
        if action["id"].startswith("near-"):
            position = action["id"].rsplit("-", 1)[0]
            if position in positions_included:
                continue
            positions_included.add(position)
        n = len(observations) + 1
        observation, drill, names = forms
        text = f"In these rounds, {observation}. {_comparison(tip, action)}"
        observations.append(Fact(f"beaten-{n}", text, names, examples))
        # What was more common when the plan worked may have helped it, so the count stays and nobody is told to try it.
        if action["beaten"] * tip["worked"] >= action["worked"] * tip["beaten"]:
            drills.append(Fact(f"practice-{n}", f"Try {drill}.", names, examples))
        if n == 2:
            break
    return [spot, *observations, Fact("watch", f"Compare the {opponents} in the first 20 seconds.", (), watch), *drills]


def validate(text: str, cites: Sequence[str], facts: Sequence[Fact]) -> str | None:
    if len(cites) != 1:
        return "A tip line needs exactly one fact."
    fact = next((f for f in facts if f.id == cites[0]), None)
    if not fact or not fact.rounds:
        return "The fact needs replay evidence."
    # The ordinary writer checks vocabulary, names and promises after normalizing
    # approved lead phrases. Even a rearrangement of known words can invent advice.
    for lead, alternatives in LEADS.items():
        if fact.text.startswith(lead + " "):
            suffix = fact.text[len(lead):]
            if text.strip() in [opening + suffix for opening in (lead, *alternatives)]:
                # Only the exact, code-written comparison may use the otherwise banned "worked".
                canonical = fact.text.replace(" when it worked", "") if fact.id.startswith("beaten-") else fact.text
                return check(canonical, cites, facts)
    return "The line changed the evidence."


def brief(tip: dict, writer: Writer | Prepared | None = None, *, write: bool = False) -> dict | None:
    facts = facts_for(tip)
    if not facts:
        return None
    key = fingerprint(facts)
    name = f"tip-{key}"
    if writer is None:
        result = own_sentences(facts)
    elif write:
        result = writer.write(name, facts, instructions=INSTRUCTIONS, validate=validate)
    else:
        result = writer.read(name, facts)

    # Restore the original order and any missing lines, including after a partial AI answer.
    checked = {}
    for line in result.lines:
        if line.model and validate(line.text, line.facts, facts) is None:
            checked.setdefault(line.facts[0], line)
    lines = []
    for fact in facts:
        ai = checked.get(fact.id)
        line = Line(ai.text if ai else fact.text, (fact.id,), fact.rounds, ai.model if ai else None)
        lines.append(asdict(line) | {"kind": HEADINGS[fact.id.split("-")[0]]})
    return {"key": key, "lines": lines, "problem": result.problem, "canWrite": writer is not None and not isinstance(writer.service, Off)}
