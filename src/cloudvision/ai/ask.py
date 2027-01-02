"""Asks the AI service. Every request to it starts here."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

import httpx2
import orjson
from pydantic import BaseModel, ConfigDict, ValidationError

from .check import SMALL_WORDS
from .facts import Fact, for_ai
from .service import Service

Transport = httpx2.BaseTransport
TRIES = 2
TIMEOUT = httpx2.Timeout(180, connect=10)

INSTRUCTIONS = """You write short lines for a VALORANT coach from counted facts.
- Write at most {max_lines} lines. Use only the facts in the list, and give the IDs of the facts behind each line.
- Copy numbers exactly, as digits, and keep phrases like "7 of 12" together. Never work out a new number.
- Copy names exactly, with the same capital letters.
- Use only the words of the facts you cite, plus these words: {words}.
- Say only what happened. No advice and no reasons. Never say that something works, is the best, always happens, will happen
  or raises the chance to win.
- Start each line with a name or one of the words above, but never with the article "A"."""

SHAPE = {
    "type": "object",
    "properties": {
        "lines": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {"text": {"type": "string"}, "facts": {"type": "array", "items": {"type": "string"}}},
                "required": ["text", "facts"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["lines"],
    "additionalProperties": False,
}


class _Line(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")
    text: str
    facts: list[str]


class _Content(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")
    lines: list[_Line]


class _Message(BaseModel):
    content: str | None = None


class _Choice(BaseModel):
    message: _Message | None = None
    finish_reason: str | None = None
    error: Any = None


class _Envelope(BaseModel):
    model: str | None = None
    choices: list[_Choice] | None = None
    error: Any = None


@dataclass(frozen=True)
class Answer:
    lines: list[tuple[str, tuple[str, ...]]]
    """Each line's text and the fact IDs it cites. Not checked yet."""
    model: str
    cost: float | None
    request: dict
    """What was sent. It holds no key."""


class NoText(Exception):
    """No usable answer. The text is shown to the user and never repeats the service's own words."""

    def __init__(self, problem: str, cost: float | None = None, another_may_help: bool = False):
        super().__init__(problem)
        self.problem = problem
        self.cost = cost
        self.another_may_help = another_may_help
        """False if another model of the same service would fail the same way."""


def ask(service: Service, facts: Sequence[Fact], max_lines: int, transport: Transport | None = None, *, instructions: str = INSTRUCTIONS) -> Answer:
    """Ask for lines about these facts. An answer in the wrong shape gets one more try."""
    body = _body(service, facts, max_lines, instructions)
    cost = None
    # No redirects, so the key never follows one. A proxy never sees requests to this PC.
    with httpx2.Client(transport=transport, follow_redirects=False, timeout=TIMEOUT, trust_env=not service.is_local) as client:
        for _ in range(TRIES):
            try:
                reply = _post(client, service, body)
            except NoText as failed:
                raise NoText(failed.problem, cost, failed.another_may_help) from None
            if (spent := _cost(reply)) is not None:
                cost = (cost or 0) + spent
            try:
                envelope = _Envelope.model_validate(reply)
                _raise_error(service, envelope, cost)
                choice = envelope.choices[0] if envelope.choices else _Choice()
                if choice.finish_reason != "stop" or choice.message is None or choice.message.content is None:
                    continue
                content = _Content.model_validate_json(choice.message.content)
            except ValidationError:
                continue
            lines = [(line.text, tuple(line.facts)) for line in content.lines]
            return Answer(lines, envelope.model or service.model, cost, body)
    raise NoText("This model doesn't suit the app, because it didn't answer in the fixed shape twice. Pick another one.", cost, another_may_help=True)


def _body(service: Service, facts: Sequence[Fact], max_lines: int, instructions: str = INSTRUCTIONS) -> dict:
    body = {
        "model": service.model,
        "messages": [
            {"role": "system", "content": instructions.format(max_lines=max_lines, words=", ".join(sorted(SMALL_WORDS)))},
            {"role": "user", "content": orjson.dumps([for_ai(f) for f in facts]).decode()},
        ],
        "response_format": {"type": "json_schema", "json_schema": {"name": "lines", "strict": True, "schema": SHAPE}},
    }
    if service.is_openrouter:
        # The match data license asks for no storage and no training.
        body["provider"] = {"require_parameters": True, "data_collection": "deny", "zdr": True}
    return body


def _post(client: httpx2.Client, service: Service, body: dict) -> Any:
    headers = {"Authorization": f"Bearer {service.key}"} if service.key else {}
    try:
        response = client.post(f"{service.url}/chat/completions", json=body, headers=headers)
    except httpx2.TimeoutException:
        raise NoText("The AI service took too long to answer.", another_may_help=True) from None
    except (httpx2.HTTPError, httpx2.InvalidURL):
        hint = "Check that the model program is running." if service.is_local else "Check the address and your internet connection."
        raise NoText(f"Can't reach the AI service. {hint}") from None
    if not response.is_success:
        raise NoText(_problem(service, response.status_code), another_may_help=_another_may_help(response.status_code))
    try:
        return response.json()
    except ValueError:
        raise NoText("The address didn't answer like an AI service. Check the address.") from None


def _raise_error(service: Service, envelope: _Envelope, cost: float | None) -> None:
    """Some services report a failure inside a successful reply."""
    error = envelope.error or next((c.error for c in (envelope.choices or [])[:1] if c.error), None)
    if error:
        code = error.get("code") if isinstance(error, dict) else None
        status = code if isinstance(code, int) else None
        raise NoText(_problem(service, status), cost, _another_may_help(status))


def _another_may_help(status: int | None) -> bool:
    """Not for a wrong key, an empty account or a redirect."""
    return status not in (401, 402) and not (status is not None and 300 <= status < 400)


def _cost(reply: Any) -> float | None:
    usage = reply.get("usage") if isinstance(reply, dict) else None
    cost = usage.get("cost") if isinstance(usage, dict) else None
    return float(cost) if isinstance(cost, int | float) else None


def _problem(service: Service, status: int | None) -> str:
    no_provider = "No provider for this model answers in a fixed shape without storing or training on requests. Pick another model."
    refused_key = "The AI service did not accept the key." if service.key else "The AI service asks for a key. Add one in the settings."
    plain = {
        400: "The AI service refused the request. Check the model name and the key. The model may also not support a fixed answer shape.",
        401: refused_key,
        402: "The AI account has no credit left.",
        403: "The AI service refused the request. The key may not be allowed to use this model.",
        404: no_provider if service.is_openrouter else "The address or the model was not found. Check both in the settings.",
        429: "The AI service is getting too many requests. Try again in a moment.",
        503: no_provider if service.is_openrouter else "The AI service is not available right now.",
    }
    plain[422] = plain[400]
    if status is not None and 300 <= status < 400:
        return "The AI service tried to send the request somewhere else. Check the address."
    return plain.get(status, "The AI service failed. Try again later.")
