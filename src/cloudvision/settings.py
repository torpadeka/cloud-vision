"""Where things live: the project, the GRID data, and everything the app writes.

Match data is licensed, so neither data folder may sit inside the project.
"""

from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from .ai.service import Off, Service, from_env

PROJECT = Path(__file__).resolve().parents[2]
GRID_REPO = "https://github.com/cloud9esports/stl-hackathon-2026-grid-starter.git"
GRID_FOLDERS = ("meta", "val", "val-ability-supplements")


class SettingsError(Exception):
    """A setting that would be unsafe or can't work. The text is shown to the user."""


@dataclass(frozen=True)
class Settings:
    project: Path
    grid: Path
    """The GRID data repo. Only ever read."""
    data: Path
    """Everything the app writes: imported matches, samples, maps, models, AI text."""
    ai: Service | Off = Off()
    """The AI service from `.env`. A wrong value there only turns AI off. A choice saved in the app wins, see `ai.choice`."""

    @property
    def web(self) -> Path:
        """The built web app."""
        return self.project / "web" / "dist"

    @property
    def samples(self) -> Path:
        """Made-up matches in the same layout as the GRID data repo."""
        return self.data / "sample-grid"

    @property
    def has_grid(self) -> bool:
        return (self.grid / "meta" / "games.csv").is_file()


def read_env_file(path: Path) -> dict[str, str]:
    """Read simple NAME=value lines. Missing files count as empty."""
    if not path.is_file():
        return {}
    values = {}
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        name, sep, value = line.partition("=")
        name = name.strip().removeprefix("export ").strip()
        if sep and name and not name.startswith("#"):
            values[name] = value.strip().strip("\"'")
    return values


def load(environ: Mapping[str, str] | None = None, project: Path = PROJECT) -> Settings:
    """Read the settings. Variables set on the computer win over the `.env` file."""
    values = read_env_file(project / ".env") | dict(os.environ if environ is None else environ)
    return Settings(
        project=project.resolve(),
        grid=_folder(values, "STL_DATA_DIR", "../stl-hackathon-2026-grid-starter", project),
        data=_folder(values, "CLOUDVISION_DATA_DIR", "../cloudvision-data", project),
        ai=from_env(values),
    )


def _folder(values: Mapping[str, str], name: str, default: str, project: Path) -> Path:
    folder = (project / Path(values.get(name) or default).expanduser()).resolve()
    if folder.is_relative_to(project.resolve()):
        raise SettingsError(
            f"{name} points to {folder}, which is inside the project folder.\n"
            "Match data is licensed and must stay outside it, so it can't end up in git.\n"
            f"Set {name} to a folder next to the project, or remove it to use {default}."
        )
    return folder
