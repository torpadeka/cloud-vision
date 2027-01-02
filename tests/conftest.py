import subprocess
from pathlib import Path

import pytest

from cloudvision import settings
from cloudvision.importer.build import import_map
from cloudvision.store import Store, read_json

from .feed import Feed, save


@pytest.fixture
def load(tmp_path):
    """Import made-up feeds and return the match and its report."""

    def run(*feeds: Feed, number: int = 1, **more):
        games = save(tmp_path / "grid", *feeds, **more)
        store = Store(tmp_path / "out")
        report = import_map(games[number - 1], tmp_path / "grid", store)
        return read_json(store.game(games[number - 1].id)), report

    return run


@pytest.fixture
def git_repo(tmp_path):
    """An empty git repository. Call it with paths and contents to stage files, even ignored ones."""
    repo = tmp_path / "repo"
    repo.mkdir()
    subprocess.run(["git", "init", "-q"], cwd=repo, check=True)

    def add(files: dict[str, bytes]) -> Path:
        for name, content in files.items():
            path = repo / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content)
        subprocess.run(["git", "add", "-f", "--", *files], cwd=repo, check=True, capture_output=True)
        return repo

    return add


@pytest.fixture
def git():
    """Run git in a test repository and get what it said. Commits get a made-up author and never run a hook."""
    def run(repo: Path, *args: str) -> str:
        who = ["-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "core.hooksPath=", "-c", "protocol.file.allow=always"]
        return subprocess.run(["git", *who, *args], cwd=repo, check=True, capture_output=True, text=True, encoding="utf-8").stdout.strip()

    return run


def pytest_collection_modifyitems(items):
    if settings.load().has_grid:
        return
    for item in items:
        if "grid" in item.keywords:
            item.add_marker(pytest.mark.skip(reason="needs the GRID match data, see: uv run cloudvision doctor"))
