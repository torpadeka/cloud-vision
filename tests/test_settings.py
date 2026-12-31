from pathlib import Path

import pytest

from cloudvision.ai.service import Off, Service, from_env
from cloudvision.settings import PROJECT, SettingsError, load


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


def env(url="https://ai.example/v1", model="m", key=""):
    return {"CLOUDVISION_AI_URL": url, "CLOUDVISION_AI_MODEL": model, "CLOUDVISION_AI_KEY": key}


@pytest.mark.parametrize("values", [{}, env("", "", "")], ids=["absent", "empty"])
def test_ai_is_off_without_a_problem_when_nothing_is_set(values):
    assert from_env(values) == Off()


@pytest.mark.parametrize(("url", "address", "name"), [
    ("https://ai.example/v1/", "https://ai.example/v1", "ai.example"),
    ("https://openrouter.ai/api/v1/chat/completions/", "https://openrouter.ai/api/v1", "OpenRouter"),
    ("http://127.0.0.1:11434/v1", "http://127.0.0.1:11434/v1", "This PC"),
    ("http://localhost:1234/v1", "http://localhost:1234/v1", "This PC"),
    ("http://[::1]:8000/v1", "http://[::1]:8000/v1", "This PC"),
], ids=["slash", "full path", "ip", "localhost", "ipv6"])
def test_ai_service_from_env(url, address, name):
    ai = from_env(env(url, key="test-key-abcdef"))
    assert ai == Service(address, "m", "test-key-abcdef")
    assert ai.name == name
    assert "test-key" not in repr(ai)


def test_only_openrouter_needs_a_key():
    assert isinstance(from_env(env()), Service)
    assert "CLOUDVISION_AI_KEY" in from_env(env("https://openrouter.ai/api/v1")).problem


@pytest.mark.parametrize(("values", "named"), [
    (env(url=""), "CLOUDVISION_AI_URL"),
    (env(model=""), "CLOUDVISION_AI_MODEL"),
    (env("", "", "test-key"), "CLOUDVISION_AI_URL"),
    (env("http://ai.example/v1"), "https://"),
    (env("ftp://127.0.0.1/v1"), "https://"),
    (env("ai.example/v1"), "https://"),
    (env("https:///v1"), "not a valid address"),
    (env("https://[hidden"), "not a valid address"),
    (env("https://hidden.example:port/v1"), "not a valid address"),
    (env("https://exa mple.com/v1"), "not a valid address"),
    (env("https://user:hidden@ai.example/v1"), "can't hold"),
    (env("https://ai.example/v1?key=hidden"), "can't hold"),
    (env("https://ai.example/v1#hidden"), "can't hold"),
    (env(key="hidden key"), "CLOUDVISION_AI_KEY"),
    (env(key="hidden\x07"), "CLOUDVISION_AI_KEY"),
    (env(key="hiddené"), "CLOUDVISION_AI_KEY"),
], ids=[
    "no url", "no model", "only a key", "http", "ftp", "no scheme", "no host", "bad ipv6", "bad port", "space", "password",
    "query", "fragment", "key with space", "key with control", "key not ascii",
])
def test_wrong_ai_settings_turn_ai_off_and_never_repeat_the_value(values, named):
    ai = from_env(values)
    assert isinstance(ai, Off) and named in ai.problem
    assert "hidden" not in ai.problem


def test_a_wrong_ai_setting_does_not_stop_the_app(tmp_path):
    project = tmp_path / "p"
    project.mkdir()
    assert load(env("https://[broken"), project).ai.problem
    assert load({}, project).ai == Off()


def test_the_env_example_holds_no_key_and_is_off_as_copied(tmp_path):
    example = Path(PROJECT / ".env.example").read_text(encoding="utf-8")
    assert all(line.endswith("CLOUDVISION_AI_KEY=") for line in example.splitlines() if "CLOUDVISION_AI_KEY" in line)
    project = tmp_path / "p"
    project.mkdir()
    (project / ".env").write_text(example, encoding="utf-8")
    assert load({}, project).ai == Off()
