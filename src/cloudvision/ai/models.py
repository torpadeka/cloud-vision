"""OpenRouter's public model lists: which models fit the app, and what they cost."""

from __future__ import annotations

import threading
import time
from dataclasses import dataclass

import httpx2
from pydantic import BaseModel, ValidationError

from .ask import Transport

MODELS = "https://openrouter.ai/api/v1/models"
NOT_STORED = "https://openrouter.ai/api/v1/endpoints/zdr"
NEEDED = {"response_format", "structured_outputs"}
KEEP_SECONDS = 600


@dataclass(frozen=True)
class Model:
    id: str
    name: str
    input: float
    """US dollars per million tokens, at the cheapest offer that fits."""
    output: float
    may_keep: bool
    """Some offer that fits may keep requests, only to look into abuse."""


class NoList(Exception):
    """OpenRouter's lists could not be read. The text is shown to the user."""


class _Price(BaseModel):
    prompt: float
    completion: float


class _Listed(BaseModel):
    id: str
    name: str
    pricing: _Price
    alias_target: dict | None = None


class _Offer(BaseModel):
    model_id: str
    pricing: _Price
    supported_parameters: list[str]
    service_tier: str | None = None
    safety_retention: bool = False


class _Models(BaseModel):
    data: list[_Listed]


class _Offers(BaseModel):
    data: list[_Offer]


@dataclass(frozen=True)
class _Lists:
    fit: dict[str, Model]
    not_stored: frozenset[str]
    known: dict[str, _Listed]


class OpenRouterModels:
    def __init__(self, transport: Transport | None = None):
        self._transport = transport
        self._lock = threading.Lock()
        self._lists: _Lists | None = None
        self._read_at = 0.0

    def that_fit(self) -> list[Model]:
        """Models with an offer that has both a fixed answer shape and zero storage."""
        return sorted(self._read().fit.values(), key=lambda m: m.name.lower())

    def why_not(self, model: str) -> str | None:
        """Why this model can't be used, or None if it fits."""
        lists = self._read()
        if model in lists.fit:
            return None
        if model not in lists.known:
            return "OpenRouter has no model with exactly this name. Pick one from the list."
        listed = lists.known[model]
        if listed.alias_target or listed.pricing.prompt < 0:  # a router has no price of its own
            return "This name stands for models that change, so the app can't check them. Pick one model from the list."
        if model in lists.not_stored:
            return "OpenRouter offers this model without storage, but not together with a fixed answer shape. Pick one from the list."
        return "OpenRouter only offers this model with storage, which the match data license doesn't allow. Pick one from the list."

    def _read(self) -> _Lists:
        with self._lock:
            if self._lists is None or time.monotonic() - self._read_at > KEEP_SECONDS:
                self._lists = self._ask()
                self._read_at = time.monotonic()
            return self._lists

    def _ask(self) -> _Lists:
        """Both lists are public, so no key is sent."""
        try:
            with httpx2.Client(transport=self._transport, timeout=20) as client:
                models = _Models.model_validate_json(client.get(MODELS).raise_for_status().content)
                offers = _Offers.model_validate_json(client.get(NOT_STORED).raise_for_status().content)
        except (httpx2.HTTPError, ValidationError):
            raise NoList("The model list of OpenRouter could not be loaded. Check your internet connection, then try again.") from None
        known = {m.id: m for m in models.data}
        # Offers with a tier, such as "priority", only answer requests that ask for it.
        usual = [o for o in offers.data if o.service_tier is None]
        fitting: dict[str, list[_Offer]] = {}
        for offer in usual:
            if offer.model_id in known and NEEDED <= set(offer.supported_parameters):
                fitting.setdefault(offer.model_id, []).append(offer)
        return _Lists({name: _model(known[name], found) for name, found in fitting.items()}, frozenset(o.model_id for o in usual), known)


def _model(listed: _Listed, offers: list[_Offer]) -> Model:
    price = min((o.pricing for o in offers), key=lambda p: p.prompt + p.completion)
    return Model(listed.id, listed.name, round(price.prompt * 1e6, 6), round(price.completion * 1e6, 6), any(o.safety_retention for o in offers))
