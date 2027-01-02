import sys
from dataclasses import replace

import pytest

from cloudvision import cli, settings, submission
from cloudvision.submission import Result, Step

from .test_repo_check import MATCH

README = b"""# CloudVision

Review matches.

![The replay](docs/replay.png)

## Start
## Real matches from GRID
## AI text
## Limits
## Credits
## License
"""
GOOD = {"README.md": README, "docs/method.md": b"# Method\n", "LICENSE": b"MIT License\n", ".run/Tests.run.xml": b'<option value="file://$PROJECT_DIR$/tests" />'}


@pytest.fixture
def entry(git_repo, git, tmp_path):
    """A repository that is ready, and its copy on "GitHub"."""
    repo = git_repo(GOOD)
    git(repo, "commit", "-qm", "one")
    git(repo, "branch", "-M", "main")
    git(tmp_path, "init", "-q", "--bare", "github.git")
    git(repo, "remote", "add", "origin", (tmp_path / "github.git").as_uri())
    git(repo, "push", "-q", "-u", "origin", "main")
    return repo


def quick(repo, tmp_path):
    some = replace(settings.load(), data=tmp_path / "out")
    return {step.title: step.run().problems for step in submission.steps(repo, some, quick=True)}


def test_a_repository_that_is_ready(entry, tmp_path):
    assert quick(entry, tmp_path) == {title: [] for title in ("Same as on GitHub", "All files", "Whole history", "License", "README and method", "JetBrains files")}


def test_match_data_in_an_old_commit_names_the_commit_and_the_file(entry, git_repo, git, tmp_path):
    git_repo({"match.json": MATCH})
    git(entry, "commit", "-qm", "two")
    commit = git(entry, "rev-parse", "HEAD")
    git(entry, "rm", "-q", "match.json")
    git(entry, "commit", "-qm", "three")
    git(entry, "push", "-q")
    found = quick(entry, tmp_path)
    assert found["All files"] == []
    assert found["Whole history"][0] == f"match.json in commit {commit[:10]}: it contains match data"


def test_what_is_checked_must_be_what_github_has(entry, git_repo, git, tmp_path):
    (entry / "new.txt").write_text("x")
    assert quick(entry, tmp_path)["Same as on GitHub"] == ["1 file is not committed, such as new.txt"]
    git_repo({"new.txt": b"x"})
    git(entry, "commit", "-qm", "two")
    assert "not the newest main" in quick(entry, tmp_path)["Same as on GitHub"][0]
    git(entry, "push", "-q")
    assert quick(entry, tmp_path)["Same as on GitHub"] == []
    git(entry, "remote", "set-url", "origin", (tmp_path / "gone").as_uri())
    assert "could not be asked" in quick(entry, tmp_path)["Same as on GitHub"][0]


def test_pull_requests_of_others_are_searched_too(entry, git, tmp_path):
    """Their commits are public on GitHub, also without a branch."""
    git(tmp_path, "clone", "-q", (tmp_path / "github.git").as_uri(), "friend")
    friend = tmp_path / "friend"
    (friend / "match.json").write_bytes(MATCH)
    git(friend, "add", "-A")
    git(friend, "commit", "-qm", "two")
    git(friend, "push", "-q", "origin", "HEAD:refs/pull/7/head", "HEAD:refs/pull/7/merge")
    found = quick(entry, tmp_path)
    assert "1 branches or pull requests" in found["Same as on GitHub"][0] and "refs/pull/7/head" in found["Same as on GitHub"][0]
    git(entry, "fetch", "-q", "origin", "refs/pull/7/head")
    found = quick(entry, tmp_path)
    assert found["Same as on GitHub"] == [] and found["Whole history"][0].startswith("match.json in commit")


@pytest.mark.parametrize(("change", "says"), [
    ({"README.md": README.replace(b"## Limits\n", b"")}, "the README has no heading about the limits"),
    ({"README.md": README.replace(b"## Credits\n", b"```bash\n## Credits\n```\n")}, "the README has no heading about the credits"),
    ({"README.md": README.replace(b"![", b"[")}, "the README has no screenshot"),
    ({"README.md": README.replace(b"Review matches.\n", b"")}, "the README doesn't say at the top what the app is"),
    ({"README.md": README.replace(b"Review", b"**Work in progress.** Review")}, 'the README still says "Work in progress"'),
    ({"README.md": README.replace(b"\n", b"\r\n")}, None),
    ({"docs/method.md": b"\n"}, "there is no docs/method.md"),
])
def test_what_the_texts_need(git_repo, change, says):
    assert submission.texts(git_repo(GOOD | change)).problems == ([says] if says else [])


def test_the_license_has_to_be_there(git_repo):
    assert submission.license_file(git_repo({"README.md": README})).problems
    assert submission.license_file(git_repo({"LICENSE": b"All rights reserved"})).problems


@pytest.mark.parametrize(("path", "content"), [
    (".idea/misc.xml", rb'<x name="~\Desktop\app\.venv" />'), (".idea/misc.xml", rb'<x name="C:\work\app" />'), (".run/a.xml", b'<x path="/Users/kim/app" />'),
    (".run/a.xml", b'<x path="$USER_HOME$/app" />'), (".idea/workspace.xml", b"<x />"), (".idea/dataSources.local.xml", b"<x />"), (".idea/httpRequests/1.http", b"GET /"),
])
def test_personal_settings_of_the_ide_are_found(git_repo, path, content):
    found = submission.ide_files(git_repo(GOOD | {path: content})).problems
    assert len(found) == 1 and found[0].startswith(path)


def test_shared_settings_of_the_ide_are_fine(git_repo):
    fine = {".idea/.gitignore": b"/workspace.xml\n", ".idea/modules.xml": b'<m fileurl="file://$PROJECT_DIR$/a.iml" url="https://x.y/z" />', ".idea/misc.xml": b'<x name="uv (cloudvision)" />'}
    assert submission.ide_files(git_repo(GOOD | fine)).problems == []
    assert submission.ide_files(git_repo({"README.md": b""})).problems == []  # .run is still there


def test_without_any_file_of_the_ide(git_repo):
    assert "no PyCharm files" in submission.ide_files(git_repo({"README.md": README})).problems[0]


def test_a_command_that_fails_shows_the_end_of_what_it_said(tmp_path):
    bad = submission.command(tmp_path, sys.executable, "-c", "print('\\n'.join(map(str, range(40)))); raise SystemExit(3)").problems
    assert len(bad) == 16 and bad[-1].strip() == "39"
    good = submission.command(tmp_path, sys.executable, "-c", "print('\\033[32m12 passed, 3 skipped\\033[0m in 2.1s'); print('bye')", note=r"^(\d+ passed.*?)(?: in .*)?$")
    assert good == Result(note="12 passed, 3 skipped")
    assert submission.command(tmp_path, "no-such-program").problems == ["no-such-program is not installed"]


def test_all_tests_and_the_demo_are_part_of_it(entry, tmp_path):
    some = replace(settings.load(), data=tmp_path / "out")
    titles = [step.title for step in submission.steps(entry, some)]
    assert titles[6:] == ["Web page builds", "Web tests", "Python tests", "Demo is made", "Demo has no match data or keys", "Demo names nobody real"]


@pytest.mark.parametrize(("problems", "flags", "code", "says", "never"), [
    ([], [], 0, "Video link", "Not ready"), (["no"], [], 1, "Not ready. 1 check found", "Video link"), ([], ["--quick"], 0, "once more without --quick", "Video link"),
])
def test_the_list_for_a_person_comes_only_when_all_is_fine(monkeypatch, capsys, problems, flags, code, says, never):
    monkeypatch.setattr(submission, "steps", lambda *_: [Step("A", lambda: Result(note="5 files")), Step("B", lambda: Result(problems))])
    assert cli.main(["check-submission", *flags]) == code
    said = capsys.readouterr().out
    assert says in said and never not in said and "A ... ok (5 files)" in said
    if code == 0 and not flags:
        assert all(item in said for item in submission.BY_HAND) and len(submission.BY_HAND) == 5
