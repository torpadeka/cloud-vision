"""Everything a computer can check before we submit, and the list of what a person still has to look at.

The checks look at what git knows, not at the files on disk, because that is what others get. The quick ones come first.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath

from . import demo, repo_check
from .repo_check import Problem
from .settings import Settings
from .store import Store

README_PARTS = {
    "how to start it": r"^(quick )?start",
    "the steps for the GRID data": r"\b(GRID|real matches)\b",
    "the AI setup": r"\bAI\b",
    "the limits": r"\b(limits?|limitations|weak spots)\b",
    "the credits": r"\b(credits?|thanks)\b",
    "the license": r"\blicense\b",
}
"""What a heading of the README has to be about."""

IDE_FOLDERS = (".idea", ".run", ".junie", ".air")
PERSONAL_PATH = re.compile(rb"(?<![A-Za-z])[A-Za-z]:[\\/]|[\\/](?:Users|home)[\\/]|~[\\/]|\$USER_HOME\$")
PERSONAL_FILES = re.compile(r"(^|/)(workspace\.xml|tasks\.xml|usage\.statistics\.xml|dataSources[^/]*|shelf/.*|httpRequests/.*|[^/]*\.private\.env\.json)$", re.IGNORECASE)

BY_HAND = (
    "Video link: on YouTube, public, at most 3 minutes, and it shows the app working with real matches",
    "Category: VALORANT Tactical Scouting, Utility Placement & Operator Profiler",
    "Devpost text: says which JetBrains tools we used and what each one did",
    "Demo link: opens in a private window, without signing in",
    "Team members: everyone is on the entry",
)
"""What no command can know."""

FETCH = 'git fetch origin "+refs/heads/*:refs/remotes/origin/*" "+refs/pull/*/head:refs/remotes/pull/*"'


@dataclass(frozen=True)
class Result:
    problems: list[str] = field(default_factory=list)
    note: str = ""
    """What was looked at, if it went well."""


@dataclass(frozen=True)
class Step:
    title: str
    run: Callable[[], Result]


def steps(project: Path, settings: Settings, quick: bool = False) -> Iterator[Step]:
    """The checks in order. `quick` leaves out the tests and the demo, which take about 5 minutes."""
    pictures = (settings.data / Store.MINIMAPS, settings.data / Store.ABILITY_ICONS)
    github = on_github(project)
    yield Step("Same as on GitHub", lambda: same_as_github(project, github))
    yield Step("All files", lambda: _files(repo_check.check_tracked(project, *pictures)))
    yield Step("Whole history", lambda: history(project, github, *pictures))
    yield Step("License", lambda: license_file(project))
    yield Step("README and method", lambda: texts(project))
    yield Step("JetBrains files", lambda: ide_files(project))
    if quick:
        return
    yield Step("Web page builds", lambda: command(project, "npm", "--prefix", "web", "run", "build"))
    yield Step("Web tests", lambda: command(project, "npm", "--prefix", "web", "test", note=r"^\s*Tests\s+(.*)$"))
    yield Step("Python tests", lambda: command(project, sys.executable, "-m", "pytest", note=r"^(\d+ passed.*?)(?: in .*)?$"))
    site = str(demo.folder_of(settings))
    yield Step("Demo is made", lambda: command(project, sys.executable, "-m", "cloudvision", "save-demo", "--map", "haven"))  # as in demo.yml
    yield Step("Demo has no match data or keys", lambda: command(project, sys.executable, "-m", "cloudvision", "check-site", site))
    yield Step("Demo names nobody real", lambda: command(project, sys.executable, "-m", "cloudvision", "find-real-names", site))


def on_github(project: Path) -> dict[str, str] | None:
    """The newest commit of each branch, tag and pull request on GitHub. None if it can't be asked."""
    try:
        lines = _git(project, "ls-remote", "origin").splitlines()
    except (RuntimeError, subprocess.TimeoutExpired):
        return None
    # `/merge` is a trial merge that GitHub makes itself.
    return {ref: commit for commit, ref in (line.split("\t") for line in lines) if not ref.endswith(("/merge", "^{}"))}


def same_as_github(project: Path, github: dict[str, str] | None) -> Result:
    """Only what is on `main` on GitHub gets judged, so that has to be what is checked here."""
    problems = []
    if changed := _git(project, "status", "--porcelain").splitlines():
        problems.append(f"{len(changed)} {'file is' if len(changed) == 1 else 'files are'} not committed, such as {changed[0][3:]}")
    if github is None:
        return Result([*problems, "GitHub could not be asked. Check the internet connection, then run this again"])
    if github.get("refs/heads/main") != _git(project, "rev-parse", "HEAD").strip():
        problems.append("this is not the newest main of GitHub. Run: git switch main, then: git pull")
    if missing := [ref for ref, commit in github.items() if not _has(project, commit)]:
        problems.append(f"{len(missing)} branches or pull requests of GitHub are not here, such as {missing[0]}, so their files can't be searched. Run: {FETCH}")
    return Result(problems)


def history(project: Path, github: dict[str, str] | None, *pictures: Path) -> Result:
    """Match data in an old commit is public too, even if the file was deleted later."""
    here = [commit for commit in (github or {}).values() if _has(project, commit)]
    try:
        found = repo_check.check_history(project, *pictures, also=here)
    except RuntimeError as error:
        return Result([str(error)])
    if found:
        return Result([*_files(found).problems, "Deleting a file is not enough, because it stays in the history. Talk to the team before you change that"])
    return Result(note=f"{_git(project, 'rev-list', '--count', 'HEAD', '--branches', '--remotes', '--tags', *here).strip()} commits")


def license_file(project: Path) -> Result:
    text = repo_check.tracked(project, "LICENSE").get("LICENSE", b"").decode(errors="replace")
    return Result(note="MIT") if text.startswith("MIT License") else Result(["there is no LICENSE file with the MIT License at the top of the repo"])


def texts(project: Path) -> Result:
    files = repo_check.tracked(project, "README.md", "docs/method.md")
    readme = re.sub(r"^```.*?^```", "", files.get("README.md", b"").decode(errors="replace").replace("\r\n", "\n"), flags=re.MULTILINE | re.DOTALL)
    headings = re.findall(r"^##+ +(.+?) *$", readme, re.MULTILINE)
    intro = re.search(r"\A# .+\n+[^\s#!<[]", readme)
    problems = [] if intro else ["the README doesn't say at the top what the app is"]
    if not re.search(r"!\[[^\]]*\]\(|<img ", readme):
        problems.append("the README has no screenshot")
    problems += [f"the README has no heading about {part}" for part, words in README_PARTS.items() if not any(re.search(words, h, re.IGNORECASE) for h in headings)]
    if "work in progress" in readme.lower():
        problems.append('the README still says "Work in progress"')
    if not files.get("docs/method.md", b"").strip():
        problems.append("there is no docs/method.md")
    return Result(problems)


def ide_files(project: Path) -> Result:
    """The shared PyCharm files show how we worked, and nobody's own folders or settings."""
    files = repo_check.tracked(project, *IDE_FOLDERS)
    if not files:
        return Result(["no PyCharm files are in git. They show which JetBrains tools we used"])
    problems = []
    for path, content in files.items():
        if PERSONAL_FILES.search(path):
            problems.append(f"{path}: it holds personal settings")
        elif line := next((text for text in content.splitlines() if PurePosixPath(path).name != ".gitignore" and PERSONAL_PATH.search(text)), None):
            problems.append(f"{path}: it names a folder on somebody's PC: {line.decode(errors='replace').strip()[:120]}")
    return Result(problems, f"{len(files)} files")


def command(project: Path, *args: str, note: str = r"(.+)") -> Result:
    """Run one of our own commands. If it fails, the end of what it said is the problem."""
    program = shutil.which(args[0])
    if not program:
        return Result([f"{args[0]} is not installed"])
    env = os.environ | {"NO_COLOR": "1", "PYTHONIOENCODING": "utf-8"}
    done = subprocess.run([program, *args[1:]], cwd=project, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, check=False)
    lines = [line for line in re.sub(r"\x1b\[[0-9;]*m", "", done.stdout.decode(errors="replace")).splitlines() if line.strip()]
    if done.returncode:
        return Result(["it failed, and this is the end of what it said:", *(f"  {line}" for line in lines[-15:])])
    said = [found[1].strip() for line in lines if (found := re.search(note, line))]
    return Result(note=said[-1] if said else "")


def _files(found: list[Problem]) -> Result:
    return Result([f"{p.path}{f' in commit {p.commit[:10]}' if p.commit else ''}: {p.reason}" for p in found])


def _has(project: Path, commit: str) -> bool:
    return subprocess.run(["git", "cat-file", "-e", commit], cwd=project, capture_output=True, check=False).returncode == 0


def _git(project: Path, *args: str) -> str:
    env = os.environ | {"GIT_TERMINAL_PROMPT": "0"}
    done = subprocess.run(["git", *args], cwd=project, env=env, stdin=subprocess.DEVNULL, capture_output=True, timeout=60, check=False)
    if done.returncode:
        raise RuntimeError(done.stderr.decode(errors="replace").strip() or f"git {args[0]} failed")
    return done.stdout.decode(errors="replace")
