"""Which AI service to use, and the rules for its address, model and key."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from urllib.parse import urlsplit

URL, MODEL, KEY = "CLOUDVISION_AI_URL", "CLOUDVISION_AI_MODEL", "CLOUDVISION_AI_KEY"
SUGGESTED, FALLBACK = "anthropic/claude-haiku-5.5", "anthropic/claude-sonnet-5.6"
"""On OpenRouter. The fallback writes only when the suggested model was chosen and gave no usable text."""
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
    def in_turn(self) -> tuple[Service, ...]:
        """This service, then the one to ask if it gives no usable text. Any other choice is never swapped."""
        return (self, replace(self, model=FALLBACK)) if self.is_openrouter and self.model == SUGGESTED else (self,)

    @property
    def kind(self) -> str:
        """The choice on the settings page this service belongs to."""
        if self.is_openrouter:
            return "openrouter"
        return "local" if self.is_local else "other"

    @property
    def name(self) -> str:
        if self.is_openrouter:
            return "OpenRouter"
        return "This PC" if self.is_local else self.host


@dataclass(frozen=True)
class Off:
    """No AI. `problem` says what to fix, or is None if it was never set up or was turned off."""

    problem: str | None = None


class BadService(Exception):
    """A value that would be unsafe or can't work. The text is shown to the user and never repeats the value."""


@dataclass(frozen=True)
class Words:
    """What the three values are called where the user enters them."""

    url: str
    model: str
    key: str
    no_key: str


IN_FILE = Words(URL, MODEL, KEY, f"Add {KEY} to .env.")
ON_PAGE = Words("The address", "The model", "The key", "Enter your key.")


def from_env(values: Mapping[str, str]) -> Service | Off:
    """Read the three AI variables. A wrong value turns AI off and never raises."""
    url, model, key = (values.get(name, "").strip() for name in (URL, MODEL, KEY))
    if not (url or model or key):
        return Off()
    if missing := [name for name, value in ((URL, url), (MODEL, model)) if not value]:
        return Off(f"Add {' and '.join(missing)} to .env.")
    try:
        return build(url, model, key or None, IN_FILE)
    except BadService as bad:
        return Off(str(bad))


def tidy(url: str) -> str:
    """The address in the one form the app compares and saves."""
    return url.strip().rstrip("/").removesuffix("/chat/completions").rstrip("/")


def build(url: str, model: str, key: str | None, words: Words = ON_PAGE) -> Service:
    """A service that is safe to send to. Raises BadService."""
    _check_url(url, words)
    service = Service(tidy(url), model, key)
    if key and not all(c.isascii() and c.isprintable() and not c.isspace() for c in key):
        raise BadService(f"{words.key} holds a space or a character that keys don't have. Copy the key again.")
    if service.is_openrouter and not key:
        raise BadService(f"OpenRouter needs a key. {words.no_key}")
    if service.is_local and model.lower().endswith((":cloud", "-cloud")):
        raise BadService(f"{words.model} is one that Ollama runs on its own servers, so requests would leave this PC. Pick one that runs here.")
    return service


def _check_url(url: str, words: Words) -> None:
    """The address is shown on a page, so no message here repeats it."""
    broken = BadService(f"{words.url} is not valid.")
    if any(c.isspace() or not c.isprintable() for c in url):
        raise broken
    try:
        parts = urlsplit(url)
        _ = parts.port  # a bad port only fails when it is read
    except ValueError:
        raise broken from None
    if parts.username is not None or parts.password is not None or "?" in url or "#" in url:
        raise BadService(f"{words.url} can't hold a user name, password, ? or #, because the app shows it. The key has its own place.")
    host = (parts.hostname or "").rstrip(".")
    if parts.scheme != "https" and not (parts.scheme == "http" and host in LOCAL_HOSTS):
        raise BadService(f"{words.url} must start with https:// (http:// only for a model on this PC).")
    if not host:
        raise broken
