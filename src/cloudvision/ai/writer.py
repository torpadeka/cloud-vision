"""Writes texts, checks them, saves them and reuses them until the facts change."""

from __future__ import annotations

import time
from collections.abc import Callable, Sequence
from dataclasses import asdict, dataclass

from pydantic import BaseModel

from ..store import Store, read_json, write_json
from .ask import INSTRUCTIONS, Answer, NoText, Transport, ask
from .check import check
from .facts import MADE_UP, Fact, Line, Text, fingerprint, own_sentences
from .service import Off, Service

FORMAT = 1
Check = Callable[[str, Sequence[str], Sequence[Fact]], str | None]
MAX_LINES = 6
ALL_REMOVED = "The checks removed every line this model wrote."
NO_LINES = "The model wrote no lines."


@dataclass(frozen=True)
class Test:
    """What the connection test found."""

    text: Text
    passed: int
    removed: int
    seconds: float
    cost: float | None


class _Saved(BaseModel):
    format: int
    fingerprint: str
    lines: tuple[Line, ...]


class Writer:
    def __init__(self, service: Service | Off, store: Store, transport: Transport | None = None):
        self.service = service
        self.store = store
        self.transport = transport

    def read(self, name: str, facts: Sequence[Fact]) -> Text:
        """The saved text for these facts, or their own sentences. Never sends anything."""
        service = self.service
        if isinstance(service, Off):
            return own_sentences(facts, service.problem or "AI text is off.")
        return self._saved(name, facts) or own_sentences(facts)

    def write(self, name: str, facts: Sequence[Fact], *, instructions: str = INSTRUCTIONS, validate: Check = check) -> Text:
        """Ask again and save the checked lines. A failure keeps the text saved before."""
        if not facts:
            return Text(())
        service = self.service  # the settings page can replace it at any time
        if isinstance(service, Off):
            return self.read(name, facts)
        problem = None  # of the chosen model, not of the fallback
        for candidate in service.in_turn:
            try:
                answer = ask(candidate, facts, MAX_LINES, self.transport, instructions=instructions)
            except NoText as failed:
                problem = problem or failed.problem
                if failed.another_may_help:
                    continue
                break
            lines, _ = _checked(answer, facts, validate)
            if lines:
                return self._save(name, facts, answer, lines)
            problem = problem or (ALL_REMOVED if answer.lines else NO_LINES)
        return self._instead(name, facts, problem)

    def _save(self, name: str, facts: Sequence[Fact], answer: Answer, lines: tuple[Line, ...]) -> Text:
        write_json(self.store.text(name), {
            "format": FORMAT,
            "fingerprint": fingerprint(facts),
            "model": answer.model,
            "lines": [asdict(line) for line in lines],
            "request": answer.request,
        })
        return Text(lines)

    def test(self, service: Service | Off | None = None) -> Test:
        """Send made-up facts, to this service if one is given, and report what came back. Saves nothing.

        It asks only the chosen model, so a fallback never hides that this one fails.
        """
        service = service or self.service
        if isinstance(service, Off):
            return Test(self.read("test", MADE_UP), 0, 0, 0.0, None)
        start = time.monotonic()
        try:
            answer = ask(service, MADE_UP, MAX_LINES, self.transport)
        except NoText as failed:
            return Test(own_sentences(MADE_UP, failed.problem), 0, 0, time.monotonic() - start, failed.cost)
        seconds = time.monotonic() - start
        lines, removed = _checked(answer, MADE_UP)
        text = Text(lines) if lines else own_sentences(MADE_UP, ALL_REMOVED if answer.lines else NO_LINES)
        return Test(text, len(lines), removed, seconds, answer.cost)

    def _instead(self, name: str, facts: Sequence[Fact], problem: str) -> Text:
        saved = self._saved(name, facts)
        return Text(saved.lines, problem) if saved else own_sentences(facts, problem)

    def _saved(self, name: str, facts: Sequence[Fact]) -> Text | None:
        path = self.store.text(name)
        try:
            saved = _Saved.model_validate(read_json(path))
        except (OSError, ValueError):  # ValueError covers bad JSON and wrong fields
            return None
        if saved.format != FORMAT or saved.fingerprint != fingerprint(facts):
            return None
        return Text(saved.lines)


def _checked(answer: Answer, facts: Sequence[Fact], validate: Check = check) -> tuple[tuple[Line, ...], int]:
    """The lines that pass, at most MAX_LINES, and how many were removed."""
    rounds = {f.id: f.rounds for f in facts}
    passed = [(text.strip(), tuple(dict.fromkeys(cites))) for text, cites in answer.lines if validate(text, cites, facts) is None]
    lines = tuple(Line(text, cites, tuple(dict.fromkeys(r for c in cites for r in rounds[c])), answer.model) for text, cites in passed[:MAX_LINES])
    return lines, len(answer.lines) - len(passed)
