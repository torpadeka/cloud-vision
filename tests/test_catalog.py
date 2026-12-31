import pytest

from cloudvision import catalog, settings
from cloudvision.maps.versions import map_of

from .feed import table


def row(sid, number, game_id, *, map_name="haven", valid="True", finished="True", session="1", one=("1", "One"), two=("2", "Two"), start="2026-01-01T10:00:00Z"):
    return {
        "title": "val", "series_id": sid, "game_id": game_id, "game_number": number, "map": map_name, "started_at": start, "finished": finished,
        "team1_id": one[0], "team1_name": one[1], "team1_score": 13, "team2_id": two[0], "team2_name": two[1], "team2_score": 7,
        "session": session, "session_valid": valid,
    }


@pytest.fixture
def read(tmp_path):
    def run(*rows, abilities=("s1", "s2", "s3")):
        info = {r["series_id"]: {"series_id": r["series_id"], "event": f"Cup {r['started_at'][:4]}", "stage": "Final", "scheduled_start": r["started_at"], "teams": "One vs Two"} for r in rows}
        table(tmp_path / "meta" / "games.csv", [*rows, row("lol", "1", "x") | {"title": "lol"}])
        table(tmp_path / "val" / "series.csv", list(info.values()))
        (tmp_path / "val-ability-supplements").mkdir(exist_ok=True)
        for sid in abilities:
            (tmp_path / "val-ability-supplements" / f"{sid}.jsonl.zst").touch()
        return catalog.read((tmp_path, False))

    return run


def test_newest_first_and_only_valorant(read):
    found = read(row("s1", "1", "a"), row("s2", "1", "b", start="2026-03-01T10:00:00Z"))
    assert [s.id for s in found.series] == ["s2", "s1"]


def test_maps_that_cannot_be_opened_say_why(read):
    found = read(row("s1", "1", "a"), row("s1", "2", "b", valid="False"), row("s2", "1", "c", finished="False"), row("s4", "1", "d"))
    assert {i: g.why_not for i, g in found.games.items()} == {
        "s1-1": None, "s1-2": catalog.NOT_VALID, "s2-1": catalog.NOT_FINISHED, "s4-1": catalog.NO_ABILITIES,
    }
    assert [g.id for g in found.usable()] == ["s1-1"]
    assert found.usable("lotus") == []


def test_a_map_number_that_appears_twice_keeps_both(read):
    found = read(row("s1", "1", "a", valid="False"), row("s1", "1", "b", session="2"))
    assert {i: g.game_id for i, g in found.games.items()} == {"s1-1-s1": "a", "s1-1": "b"}


def test_teams_are_followed_by_id(read):
    found = read(
        row("s1", "1", "a", one=("7", "MIBR "), two=("8", "Twin")),
        row("s2", "1", "b", one=("7", "MIBR (2)"), two=("9", "Twin"), start="2026-02-01T10:00:00Z"),
    )
    assert found.team_names["7"] == {"name": "MIBR (2)", "older": ["MIBR"], "hint": ""}
    assert found.team_names["8"]["hint"] and found.team_names["9"]["hint"], "two teams with one name can be told apart"


@pytest.mark.grid
def test_counts_match_the_data_of_30_december_2026():
    found = catalog.read((settings.load().grid, False))
    assert len(found.series) == 857
    assert len(found.usable()) == 1983
    assert found.games["2934546-1"].why_not == catalog.NOT_VALID


def test_a_match_gets_the_version_of_the_map_it_was_played_on(read):
    found = read(
        row("s1", "1", "a", map_name="abyss", start="2025-11-02T10:00:00Z"),
        row("s2", "1", "b", map_name="abyss", start="2025-11-20T10:00:00Z"),
        row("s3", "1", "c", start="2025-01-17T10:00:00Z"),
    )
    page = {g["id"]: (g["map"], g["mapFile"]) for s in found.for_page(set())["series"] for g in s["games"]}
    assert page == {"s1-1": ("abyss", "abyss-old"), "s2-1": ("abyss", "abyss"), "s3-1": ("haven", "haven")}
    assert len(found.usable("abyss")) == 2, "it is still one map in the list"
    assert (map_of("abyss-old"), map_of("abyss"), map_of("haven")) == ("abyss", "abyss", "haven")
