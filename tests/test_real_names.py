import json

import pytest

from cloudvision import cli, real_names
from cloudvision.real_names import NoTables

UUID = "a314f0ab-93ec-4567-9eaf-db1fca0067f3"


@pytest.fixture
def grid(tmp_path):
    meta = tmp_path / "grid" / "meta"
    meta.mkdir(parents=True)
    (meta / "games.csv").write_text(f"\ufefftitle,series_id,game_id,team1_name,team2_name\nval,2912345,{UUID},Real Wolves,Played Once \n", encoding="utf-8")
    (meta / "teams.csv").write_text("title,team_id,name,other_names\nval,1,Real Wolves,Old Wolves; T1\nval,2,:3,\n", encoding="utf-8")
    (meta / "players.csv").write_text("title,player_id,name,other_names\nval,1,on,Viper\n", encoding="utf-8")
    return tmp_path / "grid"


def found(tmp_path, grid, name, content):
    file = tmp_path / "site" / name
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(content if isinstance(content, str) else json.dumps(content, ensure_ascii=False), encoding="utf-8")
    return [(p.path, p.reason) for p in real_names.search(tmp_path / "site", real_names.read(grid))]


@pytest.mark.parametrize(("name", "content", "reason"), [
    ("data/a.json", {"id": "2912345-1"}, "it has the ID of a real match: 2912345"),
    ("data/a.json", {"series": 2912345}, "it has the ID of a real match: 2912345"),
    ("data/2912345-1.json", {}, "it has the ID of a real match: 2912345"),
    ("index.html", f"<p>{UUID}</p>", f"it has the ID of a real match: {UUID}"),
    ("data/a.json", {"teams": [{"name": "Real Wolves"}]}, "it names a real team: Real Wolves"),
    ("data/a.json", {"text": "Played Once won round 3."}, "it names a real team: Played Once"),
    ("data/a.json", {"Old Wolves": 3}, "it names a real team: Old Wolves"),
    ("data/a.json", {"name": "T1"}, "it names a real team: T1"),
    ("data/a.json", {"name": ":3"}, "it names a real team: :3"),
    ("assets/a.js", 'const x="Real Wolves"', "it names a real team: Real Wolves"),
    ("data/a.json", [{"name": "Viper"}], "it names a real player: Viper"),
])
def test_finds_real_names_and_ids(tmp_path, grid, name, content, reason):
    assert found(tmp_path, grid, name, content) == [(name, reason)]


@pytest.mark.parametrize(("name", "content"), [
    ("data/a.json", {"x": 0.2912345, "y": 12912345, "z": 29123456}),
    ("data/a.json", {"text": "Foxes went on to win. Real Wolvesbane, and a viper on A."}),
    ("data/a.json", {"id": "demo-t1", "agent": "viper"}),
    ("assets/a.js", "var T1=1,on=2,Viper=3"),
])
def test_leaves_made_up_matches_and_code_alone(tmp_path, grid, name, content):
    assert found(tmp_path, grid, name, content) == []


def test_never_says_clean_without_tables(tmp_path, grid):
    teams = grid / "meta" / "teams.csv"
    full = teams.read_text(encoding="utf-8")
    teams.write_text("title,team_id,name\nval,1,Real Wolves\n", encoding="utf-8")
    with pytest.raises(NoTables, match="no column 'other_names'"):
        real_names.read(grid)
    teams.write_text(full, encoding="utf-8")
    (grid / "meta" / "players.csv").write_text("title,player_id,name,other_names\n", encoding="utf-8")
    with pytest.raises(NoTables, match="empty"):
        real_names.read(grid)
    teams.unlink()
    with pytest.raises(NoTables, match="teams.csv can't be read"):
        real_names.read(grid)


def test_the_command_stops_a_build(tmp_path, grid, monkeypatch, capsys):
    monkeypatch.setenv("CLOUDVISION_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("STL_DATA_DIR", str(grid))
    site = tmp_path / "site"
    site.mkdir()
    assert cli.main(["find-real-names", str(site)]) == 1, "an empty folder is a mistake in the build"
    (site / "index.html").write_text("Copper Foxes")
    assert cli.main(["find-real-names", str(site)]) == 0
    (site / "index.html").write_text("Real Wolves")
    capsys.readouterr()
    assert cli.main(["find-real-names", str(site)]) == 1
    assert "index.html\n      it names a real team: Real Wolves" in capsys.readouterr().out
    monkeypatch.setenv("STL_DATA_DIR", str(tmp_path / "nowhere"))
    assert cli.main(["find-real-names", str(site)]) == 1
    assert "can't be read" in capsys.readouterr().err
