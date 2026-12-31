"""The AI in use: the one saved in the app, or the one from `.env`."""

from __future__ import annotations

import threading
from typing import Literal

from pydantic import BaseModel, ConfigDict

from ..store import Store, read_json, write_json
from .models import OpenRouterModels
from .service import BadService, Off, Service, build, tidy

FORMAT = 1
DAMAGED = Off("The saved AI settings can't be read, so AI text is off. Save them again.")


class Draft(BaseModel):
    """What the user entered on the settings page."""

    model_config = ConfigDict(extra="forbid")
    kind: Literal["off", "openrouter", "local", "other"]
    url: str = ""
    model: str = ""
    key: str | None = None
    """None keeps the key that belongs to this address."""


class _Saved(BaseModel):
    format: Literal[1]
    on: bool
    url: str = ""
    model: str = ""
    key: str | None = None


class Choice:
    def __init__(self, env: Service | Off, store: Store, models: OpenRouterModels | None = None):
        self.env = env
        self.models = models or OpenRouterModels()
        self._path = store.ai_settings
        self._lock = threading.Lock()
        self._saved = self._load()

    @property
    def is_saved(self) -> bool:
        """True if a choice made in the app is in use, not the one from `.env`."""
        return self._saved is not None

    @property
    def service(self) -> Service | Off:
        saved = self._saved
        return self.env if saved is None else saved

    def check(self, draft: Draft) -> Service | Off:
        """The service this draft stands for. Raises BadService, or NoList if OpenRouter's lists can't be read."""
        if draft.kind == "off":
            return Off()
        url, model, key = draft.url.strip(), draft.model.strip(), (draft.key or "").strip()
        if not url:
            raise BadService("Enter the address.")
        if not model:
            raise BadService("Enter a model.")
        service = build(url, model, key or self._key_for(url))
        if draft.kind == "local" and not service.is_local:
            raise BadService("This address is not on this PC. Pick another service instead.")
        if draft.kind == "openrouter" and not service.is_openrouter:
            raise BadService("This is not the address of OpenRouter.")
        if service.is_openrouter and (problem := self.models.why_not(model)):
            raise BadService(problem)
        return service

    def save(self, draft: Draft) -> None:
        """Use this from now on. `.env` stays as it is."""
        with self._lock:
            chosen = self.check(draft)
            write_json(self._path, _as_saved(chosen), private=True)
            self._saved = chosen

    def forget(self) -> None:
        """Go back to `.env`."""
        with self._lock:
            self._path.unlink(missing_ok=True)
            self._saved = None

    def _key_for(self, url: str) -> str | None:
        """A key belongs to one address and is never used for another."""
        for service in (self._saved, self.env):
            if isinstance(service, Service) and service.key and service.url == tidy(url):
                return service.key
        return None

    def _load(self) -> Service | Off | None:
        """A damaged file turns AI off. Falling back to `.env` could send facts after the user said no."""
        try:
            saved = _Saved.model_validate(read_json(self._path))
            return build(saved.url, saved.model, saved.key) if saved.on else Off()
        except FileNotFoundError:
            return None
        except (OSError, ValueError, BadService):  # ValueError covers bad JSON and wrong fields
            return DAMAGED


def _as_saved(chosen: Service | Off) -> dict:
    if isinstance(chosen, Off):
        return {"format": FORMAT, "on": False}
    return {"format": FORMAT, "on": True, "url": chosen.url, "model": chosen.model, "key": chosen.key}
