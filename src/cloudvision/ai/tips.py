"""A short, replayable brief from the same evidence as the beaten-plan tables."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import asdict

from ..abilities import ABILITIES
from ..analysis.beaten import TYPES
from .check import check
from .facts import Fact, Line, fingerprint, own_sentences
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


def _action(key: str, side: str) -> tuple[str, str] | None:
    """The observed action and its practice form. Results have no translation."""
    if key == "operator":
        return f"one of the {side} started with an Operator", "starting the round with an Operator"
    kind, _, place = key.partition("-")
    if kind == "near":
        site, _, least = place.partition("-")
        if site and least in ("2", "3"):
            return f"at least {least} {side} were near {site} at 10 seconds", f"having at least {least} {side} near {site} at 10 seconds"
    if kind == "setup":
        return f"{side} used utility near {place} before the barriers dropped", f"using utility near {place} before the barriers drop"
    if kind in TYPES:
        what = f"{TYPES[kind].lower()} near {place} in the first 20 seconds"
        return f"{side} used {what}", f"using {what}"
    return None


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
    spot = Fact("spot", f"Look for {shape} at 10 seconds.", (plan,), watch)
    if sign := tip.get("sign"):
        ability = ABILITIES[sign["ability"]]["name"]
        agent = "KAY/O" if sign["agent"] == "kay/o" else sign["agent"].replace("-", " ").title()
        place = sign["place"]
        text = (f'Look for {agent} using {ability} from {place}. This team used the plan in {len(sign["followed"])} of '
                f'{len(sign["rounds"])} gun rounds with that lineup.')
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
        n = len(drills) + 1
        observation, drill = forms
        wins = tip["worked"]
        comparison = f'{action["worked"]} of {wins} when it worked' if wins else "no wins to compare"
        if wins and action.get("same"):
            comparison = f'{action["worked"]} of {wins}, just as common when it worked'
        text = f'In these rounds, {observation} ({action["beaten"]} of {tip["beaten"]} when beaten, {comparison}).'
        observations.append(Fact(f"beaten-{n}", text, (), examples))
        drills.append(Fact(f"practice-{n}", f"Try {drill}.", (), examples))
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


def brief(tip: dict, writer: Writer | None = None, *, write: bool = False) -> dict | None:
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
