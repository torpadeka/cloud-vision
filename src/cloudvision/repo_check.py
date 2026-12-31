"""Stops licensed match data, Riot's pictures and API keys from being committed.

Runs before every commit (see `.githooks/pre-commit`) and only uses the standard
library, so it stays fast.
"""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
from collections.abc import Iterable, Set
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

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
MATCH_KEYS = {
    "players", "player", "rounds", "round", "positions", "casts", "kills", "killer", "victim",
    "seriesId", "gameId", "matches", "roundIds", "t", "time", "second",
}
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


@dataclass(frozen=True)
class Problem:
    path: str
    reason: str


def check_file(path: str, content: bytes, pictures: Set[bytes] = frozenset()) -> str | None:
    """Say why this file must not be committed, or None if it is fine. `pictures` are hashes of Riot's images."""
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
    if len(content) > TOO_BIG:
        return "it is larger than 5 MB, and nothing in this repo should be"
    for name, pattern in KEYS:
        if pattern.search(content):
            return f"it contains {name}"
    if p.suffix.lower() in CODE:
        return "it holds pasted match data" if len(GRID_KEYS.findall(content)) > PASTED else None
    if p.suffix.lower() in {".csv", ".tsv"} and GRID_TABLE.search(content):
        return "it is a table with GRID IDs"
    if GRID_KEYS.search(content):
        return "it contains match data"
    if p.suffix.lower() == ".json" and "maps" in folders and (found := _match_content(content)):
        return f"a map file must hold only the shape, but this one has {found}"
    return None


def _match_content(content: bytes) -> str | None:
    """Look for players, times or match IDs in a map file."""
    try:
        todo = [json.loads(content)]
    except ValueError:
        return "text that isn't valid JSON"
    while todo:
        item = todo.pop()
        if isinstance(item, dict):
            if bad := sorted(MATCH_KEYS & item.keys()):
                return f'"{bad[0]}"'
            todo += item.values()
        elif isinstance(item, list) and item and isinstance(item[0], dict | list):
            todo += item
    return None


def check_staged(project: Path, *pictures: Path) -> list[Problem]:
    """Check what is about to be committed. `pictures` are the folders with the downloaded images."""
    return _check(project, pictures, "diff", "--cached", "--name-only", "--diff-filter=ACMRT", "-z")


def check_tracked(project: Path, *pictures: Path) -> list[Problem]:
    """Check every file git knows. Used before a release."""
    return _check(project, pictures, "ls-files", "-z")


def _hash(content: bytes) -> bytes:
    return hashlib.sha256(content).digest()


def _check(project: Path, pictures: tuple[Path, ...], *list_files: str) -> list[Problem]:
    known = {_hash(image.read_bytes()) for folder in pictures for image in folder.glob("*.png")}
    paths = [p.decode() for p in _git(project, *list_files).split(b"\0") if p]
    return [Problem(path, reason) for path, content in _staged_content(project, paths) if (reason := check_file(path, content, known))]


def _staged_content(project: Path, paths: list[str]) -> Iterable[tuple[str, bytes]]:
    """Read the files as git will store them, not as they are on disk."""
    if not paths:
        return
    out = _git(project, "cat-file", "--batch", stdin="".join(f":{p}\n" for p in paths).encode())
    at = 0
    for path in paths:
        end = out.index(b"\n", at)
        header = out[at:end].split()
        if header[-1] == b"missing":
            raise RuntimeError(f"git could not read {path}")
        size = int(header[-1])
        yield path, out[end + 1 : end + 1 + size]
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
