import pytest

from cloudvision.ai.check import check
from cloudvision.ai.facts import MADE_UP, Fact

FACTS = MADE_UP + (
    Fact("site-1", "Northwind planted on B Site in 3 of 5 rounds.", ("Northwind", "B Site"), ()),
    Fact("site-2", "also held A Main in 2 of 5 rounds.", ("also", "A Main"), ()),
)
PLAN = "Northwind played Lean A on attack in 7 of 12 rounds"


@pytest.mark.parametrize("fact", MADE_UP, ids=lambda f: f.id)
def test_a_facts_own_sentence_passes(fact):
    assert check(fact.text, [fact.id], MADE_UP) is None


@pytest.mark.parametrize(("line", "cites"), [
    (PLAN + ", and Ember Foxes set up 2-1-2 on defense in 5 of 12 rounds also.", ["test-1", "test-2"]),
    ("Northwind's attack was Lean A in 7 out of 12 rounds.", ["test-1"]),
    ("They played Lean A in 7 of those 12 rounds.", ["test-1"]),
    ("Kestrel won the opening duel against Brakk.", ["test-3"]),
    ("In round 9, the chance to win for Northwind went from 18% to 71%.", ["test-6"]),
    ("Brakk’s team had an Operator.", ["test-7"]),
], ids=["two facts", "possessive and out of", "words between", "capital at the start", "chance went", "curly possessive"])
def test_good_lines_pass(line, cites):
    assert check(line, cites, MADE_UP) is None


@pytest.mark.parametrize(("line", "cites"), [
    (PLAN, ["nope"]),
    (PLAN, []),
    ("  ...  ", ["test-1"]),
    (PLAN.replace("7", "8"), ["test-1"]),
    ("Northwind played Lean A in 7 of 5 rounds.", ["test-1", "site-1"]),
    ("Northwind played Lean A in seven of 12 rounds.", ["test-1"]),
    (PLAN + ", or 58%.", ["test-1"]),
    (PLAN + " with Vortex.", ["test-1"]),
    (PLAN + " with zephyr.", ["test-1"]),
    (PLAN + " against mosswire.", ["test-1"]),
    (PLAN + " also.", ["test-1"]),
    ("Northwind planted on A Site in 3 of 5 rounds.", ["site-1", "site-2"]),
    ("A Northwind attack was Lean A.", ["test-1"]),
    ("northwind played Lean A on Attack.", ["test-1"]),
    ("Tavi used Orbital Strike in A Main.", ["test-4"]),
    (PLAN + ". 🔥", ["test-1"]),
    (f"**{PLAN}**", ["test-1"]),
    (PLAN + " <br>", ["test-1"]),
    (PLAN + " →", ["test-1"]),
    (PLAN + "\u200b", ["test-1"]),
    ("In round 9, Northwind win.", ["test-6"]),
    ("Northwind went to 71% to win.", ["test-6"]),
], ids=[
    "unknown fact", "no fact", "empty", "8 of 12", "wrong pair", "number in words", "invented percent", "invented player",
    "invented lowercase player", "name from an uncited fact", "uncited name that is a small word", "A Site mix", "A as article",
    "wrong capitals", "invented ability", "emoji", "markup", "tag", "arrow", "invisible character",
    "result from a chance", "chance as a result",
])
def test_bad_lines_are_removed(line, cites):
    assert check(line, cites, FACTS) is not None


@pytest.mark.parametrize("claim", [
    "it works", "it worked", "it is the best", "they always did", "they never did", "they will", "they'll", "they won’t",
    "it guarantees that", "it was effective", "they should", "they must", "they are going to", "it raised the chance to win",
    "the odds were higher", "to win more, it was up",
])
def test_banned_claims_are_removed_even_if_a_fact_says_them(claim):
    fact = Fact("x", f"Northwind: {claim}.", ("Northwind",), ())
    assert check(fact.text, ["x"], [fact]) is not None
