"""The web app has the same rule in `web/src/replay/where.ts`, and its tests read the same cases."""

import json
from pathlib import Path

import pytest

from cloudvision.timeline import Where, where

CASES = json.loads(Path(__file__).with_name("where_cases.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("case", CASES, ids=lambda c: c["what"])
def test_where_a_player_was(case):
    rnd = {
        "positions": {"p": case["samples"]},
        "kills": [{"t": t, "victim": "p"} for t in case.get("deaths", [])],
        "revives": [{"t": t, "player": "p"} for t in case.get("revives", [])],
    }
    gives = case["gives"]
    assert where(rnd, "p", case["t"]) == Where(gives["kind"], tuple(gives["pos"]) if "pos" in gives else None, gives.get("age", 0))


def test_a_player_the_round_does_not_know():
    assert where({"positions": {}, "kills": [], "revives": []}, "p", 5) == Where("none")
