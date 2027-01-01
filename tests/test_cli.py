import pytest

from cloudvision import cli, doctor
from cloudvision.settings import Settings


@pytest.fixture
def folders(tmp_path, monkeypatch):
    monkeypatch.setenv("STL_DATA_DIR", str(tmp_path / "grid"))
    monkeypatch.setenv("CLOUDVISION_DATA_DIR", str(tmp_path / "data"))
    return tmp_path


def test_doctor_shows_how_to_get_the_data(folders, capsys):
    cli.main(["doctor"])
    out = capsys.readouterr().out
    assert "git clone --filter=blob:none --sparse https://github.com/cloud9esports/" in out
    assert "sparse-checkout set meta val val-ability-supplements" in out
    assert str(folders / "grid") in out
    assert "AI text: Off" in out and "Everything else works" in out


def test_missing_match_data_is_only_a_note(tmp_path):
    checks = {c.title: c for c in doctor.run(Settings(project=tmp_path, grid=tmp_path / "grid", data=tmp_path / "data"))}
    assert not checks["Match data"].ok and not checks["Match data"].needed
    assert checks["Output folder"].ok


def test_import_without_data(folders, capsys):
    assert cli.main(["import", "--all"]) == 1
    assert "cloudvision doctor" in capsys.readouterr().err


def test_save_demo_needs_the_built_app(folders, capsys, monkeypatch):
    monkeypatch.setattr("cloudvision.cli._samples", lambda args: 0)
    monkeypatch.setattr("cloudvision.settings.Settings.web", folders / "not-built")
    assert cli.main(["save-demo"]) == 1
    assert "not built yet. Nothing was saved." in capsys.readouterr().err


def test_data_folder_inside_the_project_stops_everything(monkeypatch, capsys):
    monkeypatch.setenv("CLOUDVISION_DATA_DIR", "data")
    assert cli.main(["doctor"]) == 2
    assert "inside the project folder" in capsys.readouterr().err
