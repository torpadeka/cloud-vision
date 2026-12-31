"""Checks the setup and says how to fix each problem."""

from __future__ import annotations

import shutil
from dataclasses import dataclass

from . import repo_check
from .ai.choice import Choice
from .ai.service import Off
from .settings import GRID_FOLDERS, GRID_REPO, Settings
from .store import Store

LOW_DISK_GB = 5


@dataclass(frozen=True)
class Check:
    ok: bool
    title: str
    detail: str
    fix: str = ""
    needed: bool = True
    """False for things the app also works without."""


def clone_commands(settings: Settings) -> str:
    """How to download the GRID match data to the folder the app expects."""
    return "\n".join([
        f'git clone --filter=blob:none --sparse {GRID_REPO} "{settings.grid}"',
        f'git -C "{settings.grid}" sparse-checkout set {" ".join(GRID_FOLDERS)}',
    ])


def run(settings: Settings) -> list[Check]:
    return [_grid(settings), _output(settings), _disk(settings), _web(settings), _commits(settings), _ai(settings)]


def _grid(settings: Settings) -> Check:
    title = "Match data"
    help_text = f"Download it with these two commands (1 GB, about 2 GB on disk):\n{clone_commands(settings)}"
    if not settings.has_grid:
        return Check(False, title, f"Not found in {settings.grid}. The app shows only the made-up matches.", help_text, needed=False)
    missing = [f for f in GRID_FOLDERS if not any((settings.grid / f).glob("*.*"))]
    if missing:
        return Check(False, title, f"{settings.grid} has no files in: {', '.join(missing)}.", help_text)
    count = sum(1 for _ in (settings.grid / "val").glob("events_*.zst"))
    return Check(True, title, f"{count} matches in {settings.grid}")


def _output(settings: Settings) -> Check:
    title = "Output folder"
    probe = settings.data / ".write-test"
    try:
        settings.data.mkdir(parents=True, exist_ok=True)
        probe.write_text("ok")
        probe.unlink()
    except OSError as error:
        return Check(False, title, f"The app can't write to {settings.data} ({error.strerror}).",
                     "Set CLOUDVISION_DATA_DIR in .env to a folder you can write to.")
    return Check(True, title, str(settings.data))


def _disk(settings: Settings) -> Check:
    folder = next(p for p in (settings.data, *settings.data.parents) if p.exists())
    free = shutil.disk_usage(folder).free / 1e9
    enough = free >= LOW_DISK_GB
    return Check(enough, "Disk space", f"{free:.0f} GB free",
                 "" if enough else "All imported matches need about 1 GB. Free up some space first.", needed=False)


def _web(settings: Settings) -> Check:
    if (settings.web / "index.html").is_file():
        return Check(True, "Web app", "built")
    return Check(False, "Web app", "Not built yet.", web_commands())


def web_commands() -> str:
    return "npm --prefix web ci\nnpm --prefix web run build"


def _commits(settings: Settings) -> Check:
    title = "Commit check"
    if not (settings.project / ".git").exists():
        return Check(True, title, "not needed, this folder is not a git clone")
    if repo_check.hook_is_on(settings.project):
        return Check(True, title, "on, match data and keys can't be committed by accident")
    return Check(False, title, "Off. Match data could be committed by accident.", "git config --local core.hooksPath .githooks")


def _ai(settings: Settings) -> Check:
    choice = Choice(settings.ai, Store(settings.data))
    title, ai = "AI text", choice.service
    where = "saved in the app" if choice.is_saved else "from .env"
    if not isinstance(ai, Off):
        return Check(True, title, f"{ai.name}, model {ai.model} ({where})", needed=False)
    if ai.problem:
        return Check(False, title, f"Off. {ai.problem}", needed=False)
    if choice.is_saved:
        return Check(True, title, "Turned off in the app", needed=False)
    return Check(False, title, "Off, because no AI service is set up. Everything else works.", needed=False)


def show(checks: list[Check]) -> str:
    """The checks as text for the terminal."""
    lines = []
    for c in checks:
        mark = "ok  " if c.ok else ("FIX " if c.needed else "note")
        lines.append(f"[{mark}] {c.title}: {c.detail}")
        lines += [f"         {line}" for line in c.fix.splitlines()]
    return "\n".join(lines)

