"""Which AI service `.env` points to, if any."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from urllib.parse import urlsplit

URL, MODEL, KEY = "CLOUDVISION_AI_URL", "CLOUDVISION_AI_MODEL", "CLOUDVISION_AI_KEY"
LOCAL_HOSTS = {"127.0.0.1", "localhost", "::1"}


@dataclass(frozen=True)
class Service:
    url: str
    """The address without `/chat/completions`."""
    model: str
    key: str | None = field(default=None, repr=False)

    @property
    def host(self) -> str:
        return (urlsplit(self.url).hostname or "").rstrip(".")

    @property
    def is_local(self) -> bool:
        return self.host in LOCAL_HOSTS

    @property
    def is_openrouter(self) -> bool:
        return self.host == "openrouter.ai" or self.host.endswith(".openrouter.ai")

    @property
    def name(self) -> str:
        if self.is_openrouter:
            return "OpenRouter"
        return "This PC" if self.is_local else self.host


@dataclass(frozen=True)
class Off:
    """No AI. `problem` says what to fix in `.env`, or is None if nothing is set there."""

    problem: str | None = None


def from_env(values: Mapping[str, str]) -> Service | Off:
    """Read the three AI variables. A wrong value turns AI off and never raises."""
    url, model, key = (values.get(name, "").strip() for name in (URL, MODEL, KEY))
    if not (url or model or key):
        return Off()
    if missing := [name for name, value in ((URL, url), (MODEL, model)) if not value]:
        return Off(f"Add {' and '.join(missing)} to .env.")
    if problem := _url_problem(url):
        return Off(problem)
    service = Service(url.rstrip("/").removesuffix("/chat/completions").rstrip("/"), model, key or None)
    if key and not all(c.isascii() and c.isprintable() and not c.isspace() for c in key):
        return Off(f"{KEY} holds a space or a character that keys don't have. Copy the key again.")
    if service.is_openrouter and not key:
        return Off(f"OpenRouter needs a key. Add {KEY} to .env.")
    return service


def _url_problem(url: str) -> str | None:
    """The address is shown on a page, so no message here repeats it."""
    broken = f"{URL} is not a valid address."
    if any(c.isspace() or not c.isprintable() for c in url):
        return broken
    try:
        parts = urlsplit(url)
        _ = parts.port  # a bad port only fails when it is read
    except ValueError:
        return broken
    if parts.username is not None or parts.password is not None or "?" in url or "#" in url:
        return f"{URL} can't hold a user name, password, ? or #, because the app shows the address. Put the key in {KEY}."
    host = (parts.hostname or "").rstrip(".")
    if parts.scheme != "https" and not (parts.scheme == "http" and host in LOCAL_HOSTS):
        return f"{URL} must start with https:// (http:// only for a model on this PC)."
    return None if host else broken
