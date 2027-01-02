import json
import subprocess
import sys

import pytest

from cloudvision import repo_check, settings
from cloudvision.repo_check import (
    check_file,
    check_history,
    check_staged,
    check_tracked,
)
from cloudvision.settings import PROJECT
from cloudvision.store import Store

from .test_site_files import drawing, shape

FAKE_KEY = "sk-or-v1-" + "0a" * 32  # joined here, so this file itself passes the check
MATCH = json.dumps({"format": 1, "id": "123-1", "seriesId": "123", "rounds": []}).encode()


@pytest.mark.parametrize("path", [
    "val/events_1_grid.jsonl.zst", "data.jsonl", "out/positions.npz", "model.pkl", "MODEL.PKL", "x.parquet", "app.db",
    "prototype/README.md", "stl-hackathon-2026-grid-starter/LICENSE.md", "web/public/sample-grid/meta/games.csv",
])
def test_data_files_and_folders_are_blocked(path):
    assert check_file(path, b"anything")


@pytest.mark.parametrize(("path", "content"), [
    ("web/public/match.json", MATCH),
    ("notes.txt", b'{"includesFullState": true}'),
    ("teams.csv", b"title,team_id,name\nval,1,X\n"),
    ("games.csv", b"\xef\xbb\xbftitle,series_id,game_id\nval,1,X\n"),
    ("src/pasted.ts", b'{"seriesId": "1"},' * 60),
    ("big.svg", b"x" * 5_000_001),
])
def test_match_content_is_blocked(path, content):
    assert check_file(path, content)


def test_map_files_may_hold_only_the_shape():
    path = "src/cloudvision/maps/haven.json"
    assert check_file(path, json.dumps(shape("haven")).encode()) is None
    for key, value in {"players": [], "t": 3.5, "seriesId": "1"}.items():
        assert check_file(path, json.dumps(shape("haven", **{key: value})).encode())
        assert check_file(path, json.dumps(shape("haven", check=shape("haven")["check"] | {key: value})).encode())
    assert check_file(path, b"not json")
    assert check_file(path, json.dumps(shape("summit", games=3)).encode())


def test_drawings_of_real_maps_may_not_hold_place_names():
    path = "web/public/data/drawings/haven.json"
    assert check_file(path, json.dumps(drawing("haven", names=[])).encode()) is None
    assert "place names" in check_file(path, json.dumps(drawing("haven")).encode())


@pytest.mark.parametrize("content", [
    f'KEY = "{FAKE_KEY}"', "CLOUDVISION_AI_" + "KEY=" + "x1" * 10, "sk-ant-" + "api03-" + "Ab1" * 12, "AIza" + "B" * 35, "ghp_" + "c" * 36,
])
def test_keys_are_blocked_everywhere(content):
    assert check_file("src/config.py", content.encode())
    assert check_file("README.md", content.encode())


@pytest.mark.parametrize(("path", "content"), [
    (".env.example", b"\n".join([b"# CLOUDVISION_AI_KEY=", b"CLOUDVISION_AI_KEY=", b""])),
    ("src/importer.py", b'event["seriesState"], {"game_id": 1}'),
    ("web/package.json", b'{"name": "cloudvision"}'),
    ("docs/plan.csv", b"day,task\n1,build\n"),
])
def test_normal_files_pass(path, content):
    assert check_file(path, content) is None


@pytest.mark.parametrize("path", [".env", ".env.local", "web/.env.production"])
def test_env_files_are_blocked(path):
    assert check_file(path, b"")


def test_files_added_by_force_are_found(git_repo):
    repo = git_repo({".gitignore": b"*.zst\n.env\n", "a b/ü.jsonl": b"{}", "x.zst": b"1", ".env": b"A=1", "src/app.py": b"print(1)\n"})
    assert sorted(p.path for p in check_staged(repo)) == [".env", "a b/ü.jsonl", "x.zst"]
    assert len(check_tracked(repo)) == 3


def test_the_staged_version_counts_not_the_one_on_disk(git_repo):
    repo = git_repo({"config.py": f'KEY = "{FAKE_KEY}"'.encode()})
    (repo / "config.py").write_text("KEY = None")
    assert [p.path for p in check_staged(repo)] == ["config.py"]


def test_git_refuses_the_commit(git_repo):
    """The whole way: the hook runs, names the file and stops the commit."""
    repo = git_repo({"src/app.py": b"print(1)\n"})
    (repo / ".githooks").mkdir()
    hook = repo / ".githooks" / "pre-commit"
    hook.write_text(f'#!/bin/sh\nexec "{sys.executable}" -m cloudvision check-repo\n'.replace("\\", "/"), newline="\n")
    hook.chmod(0o755)  # git skips hooks that aren't executable on macOS and Linux
    assert repo_check.install_hook(repo) and repo_check.hook_is_on(repo)
    assert not repo_check.install_hook(repo), "switched on only once"

    def commit():
        who = ["-c", "user.name=t", "-c", "user.email=t@example.com"]
        return subprocess.run(["git", *who, "commit", "-qm", "x"], cwd=repo, capture_output=True, text=True, encoding="utf-8", check=False)

    assert commit().returncode == 0
    git_repo({"match.json": MATCH})
    stopped = commit()
    assert stopped.returncode != 0 and "match.json" in stopped.stdout + stopped.stderr


def test_this_repo_is_clean():
    if not (PROJECT / ".git").exists():
        pytest.skip("not a git clone")
    downloaded = settings.load().data / Store.MINIMAPS
    assert check_tracked(PROJECT, downloaded) == [] and check_staged(PROJECT, downloaded) == []


def test_riots_minimaps_are_blocked(git_repo, tmp_path):
    """By folder, and by content under any other name."""
    downloaded = tmp_path / "minimaps"
    downloaded.mkdir()
    (downloaded / "haven.png").write_bytes(b"\x89PNG haven")
    repo = git_repo({"docs/shot.png": b"\x89PNG haven", "docs/own.png": b"\x89PNG own", "web/public/data/minimaps/x.json": b"{}", "web/public/ability-icons/new.png": b"new"})
    for check in (check_staged, check_tracked):
        assert [p.path for p in check(repo, downloaded)] == ["docs/shot.png", "web/public/ability-icons/new.png", "web/public/data/minimaps/x.json"]
    assert "Riot" in check_staged(repo, downloaded)[0].reason
    assert [p.path for p in check_staged(repo, tmp_path / "never downloaded")] == ["web/public/ability-icons/new.png", "web/public/data/minimaps/x.json"]


def found(repo, **more):
    return [(p.path, p.commit) for p in check_history(repo, **more)]


def test_a_deleted_file_is_still_in_the_history(git_repo, git):
    repo = git_repo({"app.py": b"1"})
    git(repo, "commit", "-qm", "one")
    git_repo({"data/ü match.json": MATCH})
    git(repo, "commit", "-qm", "two")
    bad = git(repo, "rev-parse", "HEAD")
    git(repo, "rm", "-q", "data/ü match.json")
    git(repo, "commit", "-qm", "three")
    assert check_tracked(repo) == []
    assert found(repo) == [("data/ü match.json", bad)]


def test_history_names_the_first_commit_and_each_bad_version_once(git_repo, git):
    repo = git_repo({"match.json": MATCH})
    git(repo, "commit", "-qm", "one")
    first = git(repo, "rev-parse", "HEAD")
    git(repo, "mv", "match.json", "moved.json")
    git(repo, "commit", "-qm", "two")
    second = git(repo, "rev-parse", "HEAD")
    git_repo({"app.py": b"1"})
    git(repo, "commit", "-qm", "three")
    assert found(repo) == [("match.json", first), ("moved.json", second)]


def test_the_same_content_is_checked_at_every_path(git_repo, git):
    """Git stores it once, and here only the folder makes it wrong."""
    repo = git_repo({"a.txt": b"harmless", "prototype/b.txt": b"harmless"})
    git(repo, "commit", "-qm", "one")
    assert [path for path, _ in found(repo)] == ["prototype/b.txt"]


def test_history_has_other_branches_and_what_only_a_merge_holds(git_repo, git):
    repo = git_repo({"app.py": b"1"})
    git(repo, "commit", "-qm", "one")
    git(repo, "switch", "-qc", "other")
    git_repo({"b.py": b"1"})
    git(repo, "commit", "-qm", "two")
    git(repo, "switch", "-q", "-")
    git_repo({"c.py": b"1"})
    git(repo, "commit", "-qm", "three")
    git(repo, "merge", "-q", "--no-commit", "other")
    git_repo({"match.json": MATCH})
    git(repo, "commit", "-qm", "merge")
    merge = git(repo, "rev-parse", "HEAD")
    git(repo, "switch", "-qc", "old", "HEAD~1")
    git_repo({"x.npz": b"1"})
    git(repo, "commit", "-qm", "on a branch")
    branch = git(repo, "rev-parse", "HEAD")
    git(repo, "switch", "-q", "other")
    assert sorted(found(repo)) == [("match.json", merge), ("x.npz", branch)]


def test_history_without_a_branch_is_searched_when_asked(git_repo, git):
    """Like the last commit of a pull request whose branch is gone."""
    repo = git_repo({"app.py": b"1"})
    git(repo, "commit", "-qm", "one")
    git(repo, "switch", "-q", "--detach")
    git_repo({"match.json": MATCH})
    git(repo, "commit", "-qm", "two")
    lost = git(repo, "rev-parse", "HEAD")
    git(repo, "switch", "-q", "-")
    assert found(repo) == [] and found(repo, also=[lost]) == [("match.json", lost)]


def test_a_key_in_the_text_of_a_commit_is_found(git_repo, git):
    repo = git_repo({"app.py": b"1"})
    git(repo, "commit", "-qm", f"used {FAKE_KEY}")
    assert [p.reason for p in check_history(repo)] == ["it contains an OpenRouter key"]


def test_a_part_of_the_history_is_not_enough(git_repo, git, tmp_path):
    repo = git_repo({"match.json": MATCH})
    git(repo, "commit", "-qm", "one")
    git(repo, "rm", "-q", "match.json")
    git(repo, "commit", "-qm", "two", "--allow-empty")
    git(tmp_path, "clone", "-q", "--depth", "1", repo.as_uri(), "part")
    with pytest.raises(RuntimeError, match="only a part of the history"):
        check_history(tmp_path / "part")
