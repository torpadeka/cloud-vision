"""Choosing the AI on the settings page, and keeping its key safe."""

import json
import stat
import sys

import httpx2
import pytest
from fastapi.testclient import TestClient

from cloudvision import doctor
from cloudvision.ai.choice import Choice
from cloudvision.ai.models import NOT_STORED, OpenRouterModels
from cloudvision.ai.service import Off, Service
from cloudvision.ai.writer import Writer
from cloudvision.server.app import create_app
from cloudvision.settings import Settings
from cloudvision.store import Store, read_json

HERE = "http://127.0.0.1:8710"
KEY, OTHER_KEY = "test-key-secret-wxyz9876", "test-key-another-abcd4321"
ROUTER, OTHER, LOCAL = "https://openrouter.ai/api/v1", "https://ai.example/v1", "http://127.0.0.1:11434/v1"
SHAPE = ["response_format", "structured_outputs"]


def listed(name, price="0.000009", **more):
    return {"id": name, "name": name.title(), "pricing": {"prompt": price, "completion": price}, **more}


def offer(name, prompt="0.000002", completion="0.00001", parameters=SHAPE, **more):
    return {"model_id": name, "pricing": {"prompt": prompt, "completion": completion}, "supported_parameters": parameters, **more}


MODELS = [
    listed("maker/writer"), listed("maker/keeper"), listed("maker/stored"), listed("maker/shapeless"), listed("maker/fast-only"),
    listed("~maker/latest", alias_target={"slug": "maker/writer"}), listed("router/auto", "-1"),
]
OFFERS = [
    offer("maker/writer", "0.000003", "0.000015"), offer("maker/writer"), offer("maker/writer", "0.000001", "0.000001", ["response_format"]),
    offer("maker/writer", "0.0000001", "0.0000001", service_tier="flex"),
    offer("maker/keeper", "0.0000001", "0.0000005", safety_retention=True), offer("maker/shapeless", parameters=["tools"]),
    offer("maker/fast-only", service_tier="priority"), offer("maker/unlisted"),
]


class World:
    """OpenRouter's lists and every AI service, all made up."""

    def __init__(self, tmp_path, env=Off()):
        self.settings = Settings(project=tmp_path / "project", grid=tmp_path / "grid", data=tmp_path / "data", ai=env)
        self.store = Store(self.settings.data)
        self.offline = False
        self.asked: list[httpx2.Request] = []
        self.sent: list[httpx2.Request] = []
        self.start()

    def start(self):
        """Start the app, also a second time with the same files."""
        self.choice = Choice(self.settings.ai, self.store, OpenRouterModels(httpx2.MockTransport(self._lists)))
        self.writer = Writer(self.choice.service, self.store, httpx2.MockTransport(self._service))
        self.client = TestClient(create_app(self.settings, writer=self.writer, choice=self.choice), base_url=HERE, headers={"origin": HERE})

    def _lists(self, request):
        self.asked.append(request)
        if self.offline:
            raise httpx2.ConnectError("no internet", request=request)
        return httpx2.Response(200, json={"data": OFFERS if str(request.url) == NOT_STORED else MODELS})

    def _service(self, request):
        self.sent.append(request)
        content = '{"lines": [{"text": "kestrel won the opening duel.", "facts": ["test-3"]}]}'
        return httpx2.Response(200, json={"choices": [{"finish_reason": "stop", "message": {"content": content}}]})

    def save(self, kind="other", url=OTHER, model="m", key=None):
        return self.client.put("/api/ai", json={"kind": kind, "url": url, "model": model, "key": key})

    def test(self, **draft):
        return self.client.post("/api/ai/test", **({"json": draft} if draft else {}))

    @property
    def page(self):
        return self.client.get("/api/ai").json()

    @property
    def last_key(self):
        return self.sent[-1].headers.get("authorization")


@pytest.fixture
def world(tmp_path):
    return World(tmp_path)


def test_a_saved_choice_works_at_once_and_after_a_restart(world):
    assert world.page["source"] is None
    assert world.save("openrouter", ROUTER, "maker/writer", KEY).json() == world.page
    for _ in range(2):
        page = world.page
        assert (page["on"], page["kind"], page["service"], page["model"], page["source"]) == (True, "openrouter", "OpenRouter", "maker/writer", "app")
        world.test()
        assert world.last_key == f"Bearer {KEY}"
        world.start()


def test_a_local_model_needs_no_key_and_asks_nobody_else(world):
    assert world.save("local", LOCAL, "small").status_code == 200
    world.test()
    assert world.last_key is None and str(world.sent[-1].url) == f"{LOCAL}/chat/completions"
    assert not world.asked


@pytest.mark.parametrize("model", ["big:cloud", "big:120b-cloud", "Big:Cloud"])
def test_a_cloud_model_is_not_a_local_one(world, model):
    assert "leave this PC" in world.save("local", LOCAL, model).json()["problem"]


def test_saved_settings_win_over_the_file_and_can_be_dropped(tmp_path):
    env = Service(OTHER, "from-file", KEY)
    world = World(tmp_path, env)
    assert (world.page["model"], world.page["source"]) == ("from-file", "env")
    world.save(model="from-app")
    assert (world.page["model"], world.page["source"], world.page["inEnv"]) == ("from-app", "app", True)
    world.test()
    assert json.loads(world.sent[-1].content)["model"] == "from-app"
    assert world.last_key == f"Bearer {KEY}", "the key from .env still belongs to this address"
    assert world.client.delete("/api/ai").json()["model"] == "from-file"
    assert not world.store.ai_settings.exists()


def test_off_wins_over_the_file_too(tmp_path):
    world = World(tmp_path, Service(OTHER, "from-file", KEY))
    world.client.put("/api/ai", json={"kind": "off"})
    for _ in range(2):
        assert (world.page["on"], world.page["source"], world.page["problem"]) == (False, "app", None)
        world.test()
        assert not world.sent
        world.start()


def test_a_damaged_file_turns_ai_off_instead_of_using_env(tmp_path):
    world = World(tmp_path, Service(OTHER, "from-file", KEY))
    world.save(model="from-app")
    for damage in (b"{", b"[]", b'{"format":1,"on":true,"url":"http://ai.example","model":"m"}'):
        world.store.ai_settings.write_bytes(damage)
        world.start()
        assert not world.page["on"] and "can't be read" in world.page["problem"]
    assert world.save(model="again").json()["model"] == "again"


# The key

def test_only_the_end_of_a_key_ever_comes_back(world):
    replies = [world.save(key=KEY), world.client.get("/api/ai"), world.test(), world.test(kind="other", url=OTHER, model="m", key=KEY)]
    assert world.page["keyEnd"] == KEY[-4:]
    assert all(KEY not in r.text and r.status_code == 200 for r in replies)


@pytest.mark.parametrize("wrong", [{"extra": KEY}, {"key": [KEY]}, {"kind": KEY}, {"key": f"{KEY} "[:9] + " " + KEY}], ids=["extra", "list", "kind", "space"])
def test_a_refused_request_does_not_repeat_the_key(world, wrong):
    reply = world.client.put("/api/ai", json={"kind": "other", "url": OTHER, "model": "m", "key": KEY} | wrong)
    assert reply.status_code in (400, 422) and reply.json()["problem"]
    assert KEY not in reply.text


def test_the_key_is_saved_outside_the_project_for_this_user_only(world):
    world.save(key=KEY)
    path = world.store.ai_settings
    assert read_json(path)["key"] == KEY
    assert not path.is_relative_to(world.settings.project)
    if sys.platform != "win32":
        assert stat.S_IMODE(path.stat().st_mode) == 0o600


def test_another_model_keeps_the_key_and_a_new_address_removes_it(world):
    world.save(key=KEY)
    world.save(url=f"{OTHER}/", model="other")
    assert world.page["hasKey"]
    world.test(kind="other", url="https://evil.example/v1", model="m")
    assert world.last_key is None, "a test of a new address does not get the key either"
    world.save(url="https://evil.example/v1")
    world.test()
    assert world.last_key is None and not world.page["hasKey"]
    assert KEY not in world.store.ai_settings.read_text()
    world.save()
    assert not world.page["hasKey"], "going back does not bring the key back"


def test_the_key_from_env_is_not_sent_to_a_new_address(tmp_path):
    world = World(tmp_path, Service(ROUTER, "maker/writer", KEY))
    world.save(url="https://openrouter.ai.evil.example/api/v1")
    world.test()
    assert world.last_key is None


def test_a_new_key_replaces_the_old_one(world):
    world.save(key=KEY)
    world.save(key=OTHER_KEY)
    world.test()
    assert world.last_key == f"Bearer {OTHER_KEY}"


# Other websites

@pytest.mark.parametrize("origin", ["https://evil.example", "http://127.0.0.1:9999", "null", None], ids=["website", "other port", "null", "no name"])
def test_only_our_own_page_can_change_or_test(world, origin):
    world.save(key=KEY)
    del world.client.headers["origin"]
    headers = {"origin": origin} if origin else {}
    draft = {"kind": "other", "url": "https://evil.example/v1", "model": "m"}
    for method, path, body in [("PUT", "/api/ai", draft), ("DELETE", "/api/ai", None), ("POST", "/api/ai/test", draft), ("POST", "/api/ai/test", None)]:
        assert world.client.request(method, path, json=body, headers=headers).status_code == 403
    assert world.page["url"] == OTHER and not world.sent


# Addresses

@pytest.mark.parametrize(("change", "said"), [
    ({"url": "http://ai.example/v1"}, "https://"),
    ({"url": "http://192.168.0.7:11434/v1", "kind": "local"}, "https://"),
    ({"url": "http://127.0.0.1.evil.example/v1", "kind": "local"}, "https://"),
    ({"url": "https://ai.example/v1", "kind": "local"}, "not on this PC"),
    ({"url": "https://ai.example/v1", "kind": "openrouter", "key": KEY}, "not the address of OpenRouter"),
    ({"url": "https://user:hidden@ai.example/v1"}, "can't hold"),
    ({"url": "https://ai.example/v1?hidden"}, "can't hold"),
    ({"url": ""}, "Enter the address"),
    ({"model": " "}, "Enter a model"),
    ({"url": ROUTER, "kind": "openrouter", "model": "maker/writer"}, "needs a key"),
], ids=["http", "home network", "looks local", "not local", "not openrouter", "password", "query", "no address", "no model", "no key"])
def test_unsafe_or_incomplete_settings_are_refused(world, change, said):
    draft = {"kind": "other", "url": OTHER, "model": "m"} | change
    for reply in (world.client.put("/api/ai", json=draft), world.test(**draft)):
        assert reply.status_code == 400 and said in reply.json()["problem"]
        assert "hidden" not in reply.text
    assert not world.store.ai_settings.exists() and not world.sent


# OpenRouter's models

def test_only_fitting_models_are_listed_with_the_cheapest_fitting_price(world):
    assert world.client.get("/api/ai/models").json() == {"models": [
        {"id": "maker/keeper", "name": "Maker/Keeper", "input": 0.1, "output": 0.5, "mayKeep": True},
        {"id": "maker/writer", "name": "Maker/Writer", "input": 2, "output": 10, "mayKeep": False},
    ], "suggested": "anthropic/claude-haiku-5.5", "fallback": "anthropic/claude-sonnet-5.6"}
    world.client.get("/api/ai/models")
    assert len(world.asked) == 2, "both lists, once"
    assert all("authorization" not in r.headers for r in world.asked)


@pytest.mark.parametrize(("model", "said"), [
    ("maker/stored", "only offers this model with storage"),
    ("maker/fast-only", "only offers this model with storage"),
    ("maker/shapeless", "fixed answer shape"),
    ("maker/writr", "no model with exactly this name"),
    ("maker/writer:online", "no model with exactly this name"),
    ("~maker/latest", "models that change"),
    ("router/auto", "models that change"),
])
@pytest.mark.parametrize("kind", ["openrouter", "other"])
def test_a_typed_model_that_does_not_fit_is_not_saved_or_tested(world, model, said, kind):
    draft = {"kind": kind, "url": ROUTER, "model": model, "key": KEY}
    for reply in (world.client.put("/api/ai", json=draft), world.test(**draft)):
        assert reply.status_code == 400 and said in reply.json()["problem"]
    assert not world.page["on"] and not world.sent


def test_without_the_lists_no_openrouter_model_is_saved(world):
    world.offline = True
    assert "could not be loaded" in world.client.get("/api/ai/models").json()["problem"]
    assert world.save("openrouter", ROUTER, "maker/writer", KEY).status_code == 502
    assert not world.page["on"]
    world.offline = False
    assert world.save("openrouter", ROUTER, "maker/writer", KEY).status_code == 200


def test_the_doctor_names_the_choice_in_use(tmp_path):
    world = World(tmp_path, Service(OTHER, "from-file", KEY))
    said = lambda: doctor._ai(world.settings).detail
    assert said() == "ai.example, model from-file (from .env)"
    world.save(model="from-app")
    assert said() == "ai.example, model from-app (saved in the app)"
    world.client.put("/api/ai", json={"kind": "off"})
    assert said() == "Turned off in the app"
