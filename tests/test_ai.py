import json
from dataclasses import replace

import httpx2
import pytest

from cloudvision.ai.facts import MADE_UP, Fact, own_sentences
from cloudvision.ai.service import FALLBACK, SUGGESTED, Off, Service
from cloudvision.ai.writer import Writer
from cloudvision.store import Store, read_json

SECRET = "test-key-secret-wxyz9876"
OTHER = Service("https://ai.example/v1", "small-model", SECRET)
ROUTER = Service("https://openrouter.ai/api/v1", "big-model", SECRET)
GOOD = [("Northwind played Lean A on attack in 7 of 12 rounds.", ["test-1"])]


def reply(lines=GOOD, *, content=..., finish="stop", cost=None, model="served-model") -> httpx2.Response:
    if content is ...:
        content = json.dumps({"lines": [{"text": t, "facts": f} for t, f in lines]})
    body = {"model": model, "choices": [{"finish_reason": finish, "message": {"content": content}}]}
    if cost is not None:
        body["usage"] = {"cost": cost}
    return httpx2.Response(200, json=body)


class Fake:
    """A service that gives these replies in turn and repeats the last one."""

    def __init__(self, *replies):
        self.replies = list(replies) or [reply()]
        self.requests: list[httpx2.Request] = []
        self.transport = httpx2.MockTransport(self._answer)

    def _answer(self, request):
        self.requests.append(request)
        answer = self.replies.pop(0) if len(self.replies) > 1 else self.replies[0]
        if isinstance(answer, type):
            raise answer("boom " + SECRET, request=request)
        return answer

    @property
    def bodies(self):
        return [json.loads(r.content) for r in self.requests]


@pytest.fixture
def store(tmp_path):
    return Store(tmp_path)


def writer(store, fake, service=OTHER):
    return Writer(service, store, fake.transport)


def test_write_shows_checked_lines_with_their_rounds_and_model(store):
    fake = Fake(reply(GOOD + [("Northwind will win.", ["test-1"])]))
    text = writer(store, fake).write("match", MADE_UP)
    assert text.problem is None
    [line] = text.lines
    assert (line.text, line.facts, line.model) == (GOOD[0][0], ("test-1",), "served-model")
    assert line.rounds == MADE_UP[0].rounds
    assert str(fake.requests[0].url) == "https://ai.example/v1/chat/completions"
    assert fake.requests[0].headers["authorization"] == f"Bearer {SECRET}"


def test_at_most_six_lines(store):
    assert len(writer(store, Fake(reply(GOOD * 9))).write("match", MADE_UP).lines) == 6


def test_no_key_no_header(store):
    fake = Fake()
    writer(store, fake, Service("http://127.0.0.1:11434/v1", "local")).write("match", MADE_UP)
    assert "authorization" not in fake.requests[0].headers


def test_the_request_holds_only_the_facts_without_rounds(store):
    fake = Fake()
    writer(store, fake).write("match", MADE_UP)
    [body] = fake.bodies
    sent = json.loads(body["messages"][1]["content"])
    assert sent == [{"id": f.id, "text": f.text, "names": list(f.names)} for f in MADE_UP]
    assert "test-1:" not in fake.requests[0].content.decode()
    assert body["response_format"]["json_schema"]["strict"] is True
    assert set(body) == {"model", "messages", "response_format"}


@pytest.mark.parametrize("url", ["https://openrouter.ai/api/v1", "https://eu.openrouter.ai/api/v1", "https://openrouter.ai./api/v1"])
def test_every_openrouter_request_asks_for_no_storage(store, url):
    fake = Fake(reply(finish="length"), reply())
    ai = writer(store, fake, replace(ROUTER, url=url))
    ai.test()
    ai.write("match", MADE_UP)
    ai.write("match", MADE_UP)
    assert len(fake.bodies) == 4, "a retry, a test and two writes"
    assert all(b["provider"] == {"require_parameters": True, "data_collection": "deny", "zdr": True} for b in fake.bodies)


@pytest.mark.parametrize("url", ["https://ai.example/v1", "https://notopenrouter.ai/v1", "http://localhost:1234/v1"])
def test_other_services_get_no_provider_block(store, url):
    fake = Fake()
    writer(store, fake, replace(OTHER, url=url)).write("match", MADE_UP)
    assert "provider" not in fake.bodies[0]


BAD_SHAPES = {
    "cut off": reply(finish="length"),
    "not json": reply(content="Here you go!"),
    "extra field": reply(content='{"lines": [], "note": "x"}'),
    "wrong type": reply(content='{"lines": [{"text": 1, "facts": []}]}'),
    "null content": reply(content=None),
    "no choices": httpx2.Response(200, json={"choices": []}),
}


@pytest.mark.parametrize("bad", BAD_SHAPES.values(), ids=BAD_SHAPES)
def test_a_bad_answer_gets_one_more_try(store, bad):
    fake = Fake(bad, reply())
    assert writer(store, fake).write("match", MADE_UP).lines[0].model == "served-model"
    assert len(fake.requests) == 2


@pytest.mark.parametrize("bad", BAD_SHAPES.values(), ids=BAD_SHAPES)
def test_two_bad_answers_show_the_facts(store, bad):
    fake = Fake(bad)
    text = writer(store, fake).write("match", MADE_UP)
    assert text.lines == own_sentences(MADE_UP).lines
    assert "doesn't suit the app" in text.problem
    assert len(fake.requests) == 2


def leak(status, **more):
    return httpx2.Response(status, json={"error": {"message": f"bad key {SECRET}", "code": status}}, **more)


FAILURES = {
    "wrong key": (leak(401), "did not accept the key"),
    "no credit": (leak(402), "no credit"),
    "forbidden": (leak(403), "refused"),
    "not found": (leak(404), "not found"),
    "too many": (leak(429), "too many"),
    "bad request": (leak(422), "fixed answer shape"),
    "server": (leak(500), "failed"),
    "redirect": (leak(307, headers={"location": "https://evil.example/"}), "somewhere else"),
    "html": (httpx2.Response(200, text=f"<html>{SECRET}</html>"), "didn't answer like an AI service"),
    "error in a 200": (httpx2.Response(200, json={"error": {"message": SECRET, "code": 402}}), "no credit"),
    "error on the choice": (httpx2.Response(200, json={"choices": [{"error": {"message": SECRET}, "finish_reason": "error"}]}), "failed"),
    "timeout": (httpx2.ReadTimeout, "too long"),
    "no internet": (httpx2.ConnectError, "Can't reach"),
}


@pytest.mark.parametrize(("failure", "said"), FAILURES.values(), ids=FAILURES)
def test_a_failing_service_is_asked_once_and_explained(store, failure, said):
    fake = Fake(failure)
    test = writer(store, fake).test()
    assert said in test.text.problem
    assert (test.passed, test.removed, len(fake.requests)) == (0, 0, 1)
    assert test.text.lines == own_sentences(MADE_UP).lines
    assert SECRET not in repr(test) and SECRET[-4:] not in repr(test)


@pytest.mark.parametrize("status", [404, 503])
def test_openrouter_without_a_private_provider_says_so(store, status):
    assert "without storing or training" in writer(store, Fake(leak(status)), ROUTER).test().text.problem


def test_a_missing_key_is_named(store):
    assert "asks for a key" in writer(store, Fake(leak(401)), replace(OTHER, key=None)).test().text.problem


def test_the_test_counts_lines_adds_up_cost_and_saves_nothing(store, tmp_path):
    fake = Fake(reply(finish="length", cost=0.01), reply(GOOD + [("Vortex did it.", ["test-1"])], cost=0.02))
    test = writer(store, fake).test()
    assert (test.passed, test.removed, test.text.problem) == (1, 1, None)
    assert test.cost == pytest.approx(0.03)
    assert test.seconds >= 0
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize(("lines", "said"), [([], "no lines"), ([("Vortex did it.", ["test-1"])], "removed every line")], ids=["none", "all bad"])
def test_no_line_left_shows_the_facts(store, lines, said):
    test = writer(store, Fake(reply(lines))).test()
    assert said in test.text.problem and test.passed == 0 and test.cost is None
    assert test.text.lines == own_sentences(MADE_UP).lines


def test_saved_text_is_reused(store):
    fake = Fake()
    ai = writer(store, fake)
    written = ai.write("match", MADE_UP)
    assert ai.read("match", MADE_UP) == written
    assert len(fake.requests) == 1
    other = writer(store, fake, replace(OTHER, model="other"))
    assert other.read("match", MADE_UP) == written, "switching the model keeps the text and its model name"


def test_changed_facts_show_their_own_sentences(store):
    ai = writer(store, Fake())
    ai.write("match", MADE_UP)
    changed = (*MADE_UP, Fact("new", "Northwind did it.", ("Northwind",), ()))
    assert ai.read("match", changed) == own_sentences(changed)


def test_write_asks_again_and_a_failure_keeps_the_old_text(store):
    second = [("Ember Foxes set up 2-1-2 on defense.", ["test-2"])]
    fake = Fake(reply(), reply(second), leak(500))
    ai = writer(store, fake)
    ai.write("match", MADE_UP)
    newer = ai.write("match", MADE_UP)
    assert newer.lines[0].text == second[0][0]
    failed = ai.write("match", MADE_UP)
    assert failed.lines == newer.lines and "failed" in failed.problem
    assert ai.read("match", MADE_UP) == newer
    assert len(fake.requests) == 3


def test_the_saved_file_shows_the_request_and_holds_no_key(store):
    fake = Fake()
    writer(store, fake).write("match", MADE_UP)
    saved = read_json(store.text("match"))
    assert saved["request"] == fake.bodies[0]
    assert (saved["format"], saved["model"]) == (1, "served-model")
    assert SECRET not in store.text("match").read_text()


@pytest.mark.parametrize("damage", [b"{", b"[]", b'{"format":1}'], ids=["half", "list", "missing fields"])
def test_a_damaged_file_counts_as_missing(store, damage):
    ai = writer(store, Fake())
    ai.write("match", MADE_UP)
    store.text("match").write_bytes(damage)
    assert ai.read("match", MADE_UP) == own_sentences(MADE_UP)


@pytest.mark.parametrize(("off", "said"), [(Off(), "AI text is off."), (Off("Add X."), "Add X.")], ids=["off", "misconfigured"])
def test_off_shows_the_facts_and_sends_nothing(store, off, said):
    fake = Fake()
    writer(store, fake).write("match", MADE_UP)
    ai = writer(store, fake, off)
    assert ai.read("match", MADE_UP) == ai.write("match", MADE_UP) == own_sentences(MADE_UP, said)
    assert ai.test().text == own_sentences(MADE_UP, said)
    assert store.text("match").is_file() and len(fake.requests) == 1


BAD_LINES = reply([("Vortex did it.", ["test-1"])])
HAIKU = replace(ROUTER, model=SUGGESTED)


@pytest.mark.parametrize("bad", [leak(404), leak(429), leak(500), httpx2.ReadTimeout, BAD_LINES, reply([])],
                         ids=["no provider", "too many", "server", "timeout", "all removed", "no lines"])
def test_the_fallback_writes_when_the_suggested_model_gives_no_text(store, bad):
    fake = Fake(bad, reply(model=FALLBACK))
    text = writer(store, fake, HAIKU).write("match", MADE_UP)
    assert (text.problem, text.lines[0].model) == (None, FALLBACK)
    assert [b["model"] for b in fake.bodies] == [SUGGESTED, FALLBACK]
    assert all(b["provider"]["zdr"] and b["provider"]["data_collection"] == "deny" for b in fake.bodies)
    assert read_json(store.text("match"))["model"] == FALLBACK


def test_the_fallback_writes_after_two_wrong_shapes(store):
    fake = Fake(reply(finish="length"), reply(finish="length"), reply(model=FALLBACK))
    assert writer(store, fake, HAIKU).write("match", MADE_UP).lines[0].model == FALLBACK
    assert [b["model"] for b in fake.bodies] == [SUGGESTED, SUGGESTED, FALLBACK]


@pytest.mark.parametrize("failure", [leak(401), leak(402), httpx2.ConnectError], ids=["wrong key", "no credit", "no internet"])
def test_no_fallback_when_it_would_fail_the_same_way(store, failure):
    fake = Fake(failure)
    assert writer(store, fake, HAIKU).write("match", MADE_UP).problem
    assert len(fake.requests) == 1


def test_if_both_fail_the_problem_is_the_chosen_models(store):
    fake = Fake(BAD_LINES, leak(429))
    text = writer(store, fake, HAIKU).write("match", MADE_UP)
    assert "removed every line" in text.problem and text.lines == own_sentences(MADE_UP).lines


@pytest.mark.parametrize("service", [ROUTER, replace(ROUTER, model=FALLBACK), replace(OTHER, model=SUGGESTED)], ids=["another model", "the fallback", "another service"])
def test_any_other_choice_is_never_swapped(store, service):
    fake = Fake(leak(500))
    writer(store, fake, service).write("match", MADE_UP)
    assert [b["model"] for b in fake.bodies] == [service.model]


def test_the_connection_test_asks_only_the_chosen_model(store):
    fake = Fake(leak(500), reply())
    assert "failed" in writer(store, fake, HAIKU).test().text.problem
    assert len(fake.requests) == 1


def test_no_facts_no_request(store):
    fake = Fake()
    assert writer(store, fake).write("match", ()).lines == ()
    assert not fake.requests
