import pytest

from cloudvision.settings import SettingsError, load


def test_folders_are_next_to_the_project_by_default(tmp_path):
    project = tmp_path / "cloudvision"
    project.mkdir()
    s = load({}, project)
    assert s.grid == tmp_path / "stl-hackathon-2026-grid-starter"
    assert s.data == tmp_path / "cloudvision-data"
    assert not s.has_grid


@pytest.mark.parametrize("name", ["CLOUDVISION_DATA_DIR", "STL_DATA_DIR"])
@pytest.mark.parametrize("folder", ["data", ".", "web/public/data", "../cloudvision/data"])
def test_data_inside_the_project_is_refused(tmp_path, name, folder):
    project = tmp_path / "cloudvision"
    project.mkdir()
    with pytest.raises(SettingsError, match="inside the project folder"):
        load({name: folder}, project)


def test_env_file_works_and_the_computer_wins(tmp_path):
    project = tmp_path / "p"
    project.mkdir()
    (project / ".env").write_text('# comment\nCLOUDVISION_DATA_DIR="../from-file"\nSTL_DATA_DIR = ../grid\n', encoding="utf-8")
    s = load({}, project)
    assert (s.data.name, s.grid.name) == ("from-file", "grid")
    assert load({"CLOUDVISION_DATA_DIR": "../from-pc"}, project).data.name == "from-pc"
