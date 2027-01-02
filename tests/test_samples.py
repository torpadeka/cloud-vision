import csv
from collections import Counter

import pytest

from cloudvision import catalog, settings, timeline
from cloudvision.analysis import landings
from cloudvision.importer.build import import_map
from cloudvision.sample import make
from cloudvision.sample.arena import foundry
from cloudvision.sample.teams import AGENTS, TEAMS
from cloudvision.store import Store, read_json


@pytest.fixture(scope="module")
def one(tmp_path_factory):
    """One made-up match, played and imported."""
    folder, out = tmp_path_factory.mktemp("sample"), Store(tmp_path_factory.mktemp("out"))
    fixture = make.fixtures()[0]
    game, series = make.play(fixture, folder)
    make.write_table(folder / "meta" / "games.csv", [game])
    make.write_table(folder / "val" / "series.csv", [series])
    [entry] = catalog.read((folder, True)).usable(made_up=True)
    report = import_map(entry, folder, out)
    return folder, read_json(out.game(entry.id)), report


def test_playing_again_gives_the_same_files(one, tmp_path):
    folder, _, _ = one
    make.play(make.fixtures()[0], tmp_path)
    names = [p.relative_to(tmp_path) for p in tmp_path.rglob("*.zst")]
    assert len(names) == 2
    assert all((tmp_path / n).read_bytes() == (folder / n).read_bytes() for n in names)


def test_the_import_finds_no_gaps(one):
    _, match, report = one
    assert report["gaps"] == [] and match["madeUp"]
    assert len(match["players"]) == 10
    assert max(t["score"] for t in match["teams"]) >= 13


def test_there_is_something_to_review(one):
    _, match, _ = one
    rounds = match["rounds"]
    reasons = Counter(r["endReason"] for r in rounds)
    assert reasons["opponentEliminated"] and reasons["bombDefused"] + reasons["bombExploded"]
    assert any(r["plant"] for r in rounds)
    assert sum(len(r["casts"]) for r in rounds) / len(rounds) > 12
    assert {r["n"] for r in rounds if "pistol" in {t["buy"] for t in r["teams"].values()}} == {1, 13}
    assert all(p for r in rounds for p in r["positions"].values()), "every player is on the map in every round"


def test_every_landing_label_except_confirmed(one):
    _, match, _ = one
    found = Counter(known["label"] for labels in landings.find(match)["rounds"].values() for known in labels.values())
    assert found.keys() == {"estimated_line", "near_player", "estimated_area", "unknown", "not_possible", "not_tracked"}
    assert min(found.values()) >= 5, "enough to come across each of them"


def test_positions_are_as_fresh_as_in_real_matches(one):
    """In 60 real matches, 93% of players were seen in the 5 seconds before the barriers dropped, and 77% during a round."""
    _, match, _ = one

    def fresh(times):
        found = [timeline.where(r, p, t) for r in match["rounds"] for p in r["positions"] for t in times(r)]
        found = [w for w in found if w.kind in ("last", "moving")]
        return sum(w.kind == "moving" or w.age <= 5 for w in found) / len(found)

    assert fresh(lambda r: [0]) > 0.9
    assert 0.65 < fresh(lambda r: range(1, int(r["decided"]), 5)) < 0.95


def test_players_stay_on_the_floor(one):
    _, match, _ = one
    arena = foundry()
    for r in match["rounds"]:
        for samples in r["positions"].values():
            for _, x, y in samples:
                right, up = (y + 5000) / 100, (x + 5000) / 100
                point = arena.points[arena.closest(right, up)]
                assert max(abs(point[0] - right), abs(point[1] - up)) < 1.2


def test_eight_matches_with_four_teams():
    games = make.fixtures()
    assert len(games) == 8 and {i for g in games for i in g.teams} == {0, 1, 2, 3}
    assert len({g.series for g in games}) == 8


def test_the_made_up_map_has_a_ramp_boxes_and_an_upper_floor():
    arena = foundry()
    heights = arena.points[:, 2]
    assert ((heights > 0.2) & (heights < 1.8)).sum() > 100, "ramps"
    columns = Counter(map(tuple, (arena.points[:, :2] // 1).astype(int).tolist()))
    assert sum(n > 1 for n in columns.values()) > 50, "two floors on one spot"
    for target in (*arena.sites.values(), *arena.spawns.values()):
        assert arena.ways_to(target)[0].max() < 1000, "no unreachable places"


@pytest.mark.grid
def test_made_up_names_are_not_real_ones():
    folder = settings.load().grid / "meta"
    real = set()
    for name in ("teams.csv", "players.csv"):
        with (folder / name).open(encoding="utf-8-sig", newline="") as file:
            for row in csv.DictReader(file):
                real |= {n.strip().lower() for n in [row["name"], *row["other_names"].split(";")]}
    ours = {t.name.lower() for t in TEAMS} | {name.lower() for t in TEAMS for name, _ in t.players}
    assert not ours & real


def test_every_player_has_a_known_agent():
    assert all(agent in AGENTS for t in TEAMS for _, agent in t.players)
