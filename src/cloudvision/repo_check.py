"""Stops licensed match data, Riot's pictures and API keys from being committed.

Runs before every commit (see `.githooks/pre-commit`) and only uses the standard
library, so it stays fast.
"""

from __future__ import annotations

import hashlib
import re
import subprocess
from collections.abc import Iterable, Set
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

from .maps.content import drawing_problem, map_problem

DATA_ENDINGS = {
    ".zst", ".jsonl", ".ndjson", ".npz", ".npy", ".pkl", ".pickle", ".joblib", ".parquet",
    ".feather", ".arrow", ".sqlite", ".sqlite3", ".db", ".duckdb", ".onnx",
}
PICTURE_FOLDERS = {"minimaps", "ability-icons"}
DATA_FOLDERS = {"prototype", "stl-hackathon-2026-grid-starter", "cloudvision-data", "sample-grid"}

# Names that only appear in GRID files, or in files made from them.
GRID_KEYS = re.compile(
    rb'"(?:seriesState|seriesStateDelta|includesFullState|grid_event_id|frame_before|occurred_at'
    rb'|seriesId|gameId|series_id|game_id)"\s*:'
)
GRID_TABLE = re.compile(rb"\A(?:\xef\xbb\xbf)?[^\n]*\b(?:series_id|game_id|player_id|team_id)\b[^\n]*,")
KEYS = [
    ("an OpenRouter key", re.compile(rb"sk-or-v1-[0-9a-f]{32,}")),
    ("an Anthropic key", re.compile(rb"sk-ant-[A-Za-z0-9_-]{24,}")),
    ("an OpenAI-style key", re.compile(rb"\bsk-(?:proj-)?[A-Za-z0-9_-]{32,}")),
    ("a Google key", re.compile(rb"\bAIza[A-Za-z0-9_-]{35}")),
    ("a GitHub token", re.compile(rb"\b(?:gh[pousr]_[A-Za-z0-9]{36}|github_pat_[A-Za-z0-9_]{50,})")),
    ("an AWS key", re.compile(rb"\bAKIA[0-9A-Z]{16}\b")),
    ("a private key", re.compile(rb"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("an AI key", re.compile(rb"CLOUDVISION_AI_KEY[ \t]*=[ \t]*[\"']?[^\s\"'#<]{12,}")),
]
CODE = {".py", ".ts", ".tsx", ".js", ".mjs", ".md", ".css", ".html"}
PASTED = 50
"""Code may mention GRID's field names. This many of them means pasted data."""
TOO_BIG = 5_000_000
SUBMODULE = "160000"
"""The file mode of a link to another repository. It has no content here."""


@dataclass(frozen=True)
class Problem:
    path: str
    reason: str
    commit: str = ""
    """Where the file came into the history, if that is what was searched."""


def check_file(path: str, content: bytes, pictures: Set[bytes] = frozenset()) -> str | None:
    """Say why this file must not be committed, or None if it is fine. `pictures` are hashes of Riot's images."""
    if reason := never(path, content, pictures):
        return reason
    p = PurePosixPath(path)
    folders = {part.lower() for part in p.parts[:-1]}
    if p.suffix.lower() in CODE:
        return "it holds pasted match data" if len(GRID_KEYS.findall(content)) > PASTED else None
    if p.suffix.lower() in {".csv", ".tsv"} and GRID_TABLE.search(content):
        return "it is a table with GRID IDs"
    if GRID_KEYS.search(content):
        return "it contains match data"
    if p.suffix.lower() == ".json":
        found = map_problem(content) if "maps" in folders else drawing_problem(content) if "drawings" in folders else None
        if found:
            return f"a map file must hold only the shape, but this one has {found}"
    return None


def never(path: str, content: bytes, pictures: Set[bytes] = frozenset()) -> str | None:
    """Say why this file may be neither committed nor published, whatever it is for."""
    p = PurePosixPath(path)
    folders = {part.lower() for part in p.parts[:-1]}
    endings = {s.lower() for s in p.suffixes}
    if folders & DATA_FOLDERS:
        return "it is in a folder that holds licensed match data"
    if folders & PICTURE_FOLDERS or (pictures and _hash(content) in pictures):
        return "it is one of Riot's pictures, and Riot has not allowed us to publish them"
    if endings & DATA_ENDINGS:
        return "this file type can hold match data or a trained model"
    if p.name.lower().startswith(".env") and p.name != ".env.example":
        return "it can hold your API key"
    # Code and docs may be named after the feature.
    if p.name.lower().startswith("confirmed-landings") and p.suffix.lower() not in CODE:
        return "it holds the landings that you confirmed, with your notes"
    if len(content) > TOO_BIG:
        return "it is larger than 5 MB, and nothing in this repo should be"
    return _key_in(content)


def _key_in(content: bytes) -> str | None:
    return next((f"it contains {name}" for name, pattern in KEYS if pattern.search(content)), None)


def check_staged(project: Path, *pictures: Path) -> list[Problem]:
    """Check what is about to be committed. `pictures` are the folders with the downloaded images."""
    return _check(project, pictures, "diff", "--cached", "--name-only", "--diff-filter=ACMRT", "-z")


def check_tracked(project: Path, *pictures: Path) -> list[Problem]:
    """Check every file git knows. Used before a release."""
    return _check(project, pictures, "ls-files", "-z")


def check_history(project: Path, *pictures: Path, also: Iterable[str] = ()) -> list[Problem]:
    """Check every version of every file in all commits of this clone, also on other branches and of files deleted since.

    `also` are commits that no branch here points to. Each problem names the first commit that has it.
    """
    if _git(project, "rev-parse", "--is-shallow-repository").strip() == b"true":
        raise RuntimeError("this clone has only a part of the history. Run: git fetch --unshallow")
    known = picture_hashes(*pictures)
    commits = _git(project, "rev-list", "--reverse", "--topo-order", "--ignore-missing", "HEAD", "--branches", "--remotes", "--tags", *also)
    found = []
    for commit, message in zip(commits.decode().split(), _contents(project, commits.decode().split()), strict=True):
        if reason := _key_in(message):
            found.append(Problem("(the text of the commit)", reason, commit))

    # The same content can lie at two paths, and a path decides what is allowed. So this goes through the changes of every
    # commit, for a merge those to each parent. `rev-list --objects` would name only one path for each content.
    changes = iter(_git(project, "diff-tree", "--stdin", "--root", "-m", "-r", "--no-renames", "--raw", "--no-abbrev", "-z", stdin=commits).decode().split("\0"))
    first: dict[tuple[str, str], str] = {}
    commit = ""
    for part in changes:
        if part.startswith(":"):
            _, mode, _, blob, change = part.split()
            path = next(changes)
            if change != "D" and mode != SUBMODULE:
                first.setdefault((path, blob), commit)
        elif part:
            commit = part.split()[0]
    for ((path, _), commit), content in zip(first.items(), _contents(project, [blob for _, blob in first]), strict=True):
        if reason := check_file(path, content, known):
            found.append(Problem(path, reason, commit))
    return found


def picture_hashes(*folders: Path) -> set[bytes]:
    """What `check_file` needs to know Riot's images under any name."""
    return {_hash(image.read_bytes()) for folder in folders for image in folder.glob("*.png")}


def _hash(content: bytes) -> bytes:
    return hashlib.sha256(content).digest()


def _check(project: Path, pictures: tuple[Path, ...], *list_files: str) -> list[Problem]:
    known = picture_hashes(*pictures)
    paths = [p.decode() for p in _git(project, *list_files).split(b"\0") if p]
    return [Problem(path, reason) for path, content in _staged_content(project, paths) if (reason := check_file(path, content, known))]


def tracked(project: Path, *inside: str) -> dict[str, bytes]:
    """The files git knows in these folders, as git stores them."""
    paths = [p.decode() for p in _git(project, "ls-files", "-z", "--", *inside).split(b"\0") if p]
    return dict(_staged_content(project, paths))


def _staged_content(project: Path, paths: list[str]) -> Iterable[tuple[str, bytes]]:
    """Read the files as git will store them, not as they are on disk."""
    return zip(paths, _contents(project, [f":{p}" for p in paths]), strict=True)


def _contents(project: Path, objects: list[str]) -> Iterable[bytes]:
    """What git stores under each of these names."""
    if not objects:
        return
    out = _git(project, "cat-file", "--batch", stdin="".join(f"{o}\n" for o in objects).encode())
    at = 0
    for name in objects:
        end = out.index(b"\n", at)
        header = out[at:end].split()
        if header[-1] == b"missing":
            raise RuntimeError(f"git could not read {name.removeprefix(':')}")
        size = int(header[-1])
        yield out[end + 1 : end + 1 + size]
        at = end + 1 + size + 1


def _git(project: Path, *args: str, stdin: bytes | None = None) -> bytes:
    done = subprocess.run(["git", *args], cwd=project, input=stdin, capture_output=True, check=False)
    if done.returncode:
        raise RuntimeError(done.stderr.decode(errors="replace").strip() or f"git {args[0]} failed")
    return done.stdout


def top_folder(inside: Path) -> Path:
    """The repository this folder belongs to."""
    return Path(_git(inside, "rev-parse", "--show-toplevel").decode().strip())


def install_hook(project: Path) -> bool:
    """Run the check before each commit in this clone. True if it was just switched on."""
    if not (project / ".git").exists() or not (project / ".githooks").is_dir():
        return False
    now = subprocess.run(["git", "config", "--local", "core.hooksPath"], cwd=project, capture_output=True, text=True, check=False)
    if now.stdout.strip():
        return False
    _git(project, "config", "--local", "core.hooksPath", ".githooks")
    return True


def hook_is_on(project: Path) -> bool:
    now = subprocess.run(["git", "config", "--local", "core.hooksPath"], cwd=project, capture_output=True, text=True, check=False)
    return now.stdout.strip() == ".githooks"
