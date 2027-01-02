"""AI text that was written ahead for the public demo."""

import pytest

from cloudvision.ai import player_plan, tips
from cloudvision.ai.facts import Fact
from cloudvision.ai.player_plan import Plan, Planned
from cloudvision.ai.prepared import Prepared
from cloudvision.store import write_json

COUNT = "6 of 11 rounds"
COUNTED = f"ann started with an Operator in {COUNT}."


def planned(text=COUNTED, count=COUNT):
    return Planned("attack-1", text, ("ann", "Operator", count), ("demo-1-1:3",), label="Operator", t=10, count=count)


@pytest.fixture
def prepared(tmp_path):
    def made(**lines):
        write_json(tmp_path / "prepared.json", {"model": "Some Model", "lines": [{"counted": a, "ai": b} for a, b in lines["pairs"]]})
        return Prepared(tmp_path / "prepared.json")
    return made


def the_line(prepared, fact):
    [line] = Plan("t", "Foxes", ["demo-1-1"], {"attack": [fact], "defense": []}).for_page(prepared)["sides"]["attack"]
    return line["text"], line["model"], line["rounds"]


def test_a_prepared_line_replaces_its_sentence_and_names_the_model(prepared):
    better = f"In {COUNT}, ann started with an Operator."
    found = prepared(pairs=[(COUNTED, better)])
    assert the_line(found, planned()) == (better, "Some Model", ["demo-1-1:3"])
    found.note([{"text": COUNTED, "model": None}])
    assert found.missing() == [better]
    found.note([{"text": better, "model": "Some Model"}])
    assert not found.missing()


def test_text_about_other_numbers_never_shows(prepared):
    found = prepared(pairs=[(COUNTED, f"In {COUNT}, ann started with an Operator.")])
    now = planned("ann started with an Operator in 7 of 11 rounds.", "7 of 11 rounds")
    assert the_line(found, now) == (now.text, None, ["demo-1-1:3"])


@pytest.mark.parametrize("wrong", ["In 7 of 11 rounds, ann started with an Operator.", f"In {COUNT}, ann always started with an Operator.", f"In {COUNT}, bob started with an Operator."])
def test_a_prepared_line_goes_through_the_same_checks(prepared, wrong):
    assert the_line(prepared(pairs=[(COUNTED, wrong)]), planned()) == (COUNTED, None, ["demo-1-1:3"])


def test_a_tip_mixes_both_and_offers_no_writing(prepared, monkeypatch):
    facts = [Fact("watch", "Compare the attackers in the first 20 seconds.", (), ("demo-1-1:3",)), Fact("practice-1", "Try using recon near A.", ("near A",), ("demo-1-1:3",))]
    monkeypatch.setattr(tips, "facts_for", lambda tip: facts)
    brief = tips.brief({}, prepared(pairs=[(facts[0].text, "Review the attackers in the first 20 seconds."), (facts[1].text, "Practice using smoke near A.")]))
    assert [(line["text"], line["model"]) for line in brief["lines"]] == [("Review the attackers in the first 20 seconds.", "Some Model"), (facts[1].text, None)]
    assert brief["canWrite"] is False and brief["problem"] is None


def test_the_file_in_the_repo_is_in_order():
    found = Prepared()
    assert found.model and found.lines
    for counted, ai in found.lines.items():
        assert ai != counted and ai == ai.strip(), ai
        assert len(ai) <= max(player_plan.LONGEST, len(counted)) or counted.startswith("In these rounds,"), ai
