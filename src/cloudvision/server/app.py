"""The local server. It hands out the page and the imported files, and runs imports.

The page reads the same files from a plain web server, so everything under /data is a
file name, and everything that needs Python is under /api.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import asdict
from importlib.metadata import version
from urllib.parse import urlsplit

import orjson
from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .. import ability_icons, doctor
from ..abilities import ABILITIES
from ..ai import player_plan
from ..ai.choice import Choice, Draft
from ..ai.models import NoList
from ..ai.service import FALLBACK, SUGGESTED, BadService, Off
from ..ai.tips import brief
from ..ai.writer import Writer
from ..confirmed import Landing, Unreadable
from ..library import Library, as_dict
from ..maps import minimaps
from ..settings import Settings
from ..store import SAFE_ID, read_json, write_json

LOCAL_NAMES = {"127.0.0.1", "localhost", "[::1]"}
FRESH = {"Cache-Control": "no-cache"}


class OurPlan(BaseModel):
    """The coach's own text for one side."""

    text: str = Field(max_length=1000)


NOT_BUILT = """<!doctype html><html lang="en"><meta charset="utf-8"><title>CloudVision</title>
<body style="font:17px/1.6 system-ui;max-width:40rem;margin:4rem auto;padding:0 1rem">
<h1>One step left</h1><p>The web app is not built yet. Run these two commands in the project folder, then reload this page:</p>
<pre style="background:#eef2f6;padding:1rem;border-radius:8px">{commands}</pre></body></html>"""


def create_app(settings: Settings, library: Library | None = None, writer: Writer | None = None, choice: Choice | None = None) -> FastAPI:
    library = library or Library(settings)
    choice = choice or Choice(settings.ai, library.store)
    writer = writer or Writer(choice.service, library.store)
    writer.service = choice.service
    app = FastAPI(title="CloudVision", docs_url=None, redoc_url=None, openapi_url=None)
    app.state.library = library

    @app.middleware("http")
    async def only_this_computer(request: Request, call_next):
        """Keep other websites in the same browser away from the data and the actions."""
        host = request.headers.get("host", "")
        if urlsplit(f"//{host}").hostname not in {n.strip("[]") for n in LOCAL_NAMES}:
            return Response("This app only answers on this computer.", 403)
        origin = request.headers.get("origin")
        # Browsers name the page behind every change. The AI settings can hold a key, and the coach's text and confirmed landings
        # can't be made again, so there a missing name is refused too.
        named = origin or request.url.path.startswith(("/api/ai", "/api/our-plans", "/api/confirmed-landings"))
        if request.method not in ("GET", "HEAD") and named and urlsplit(origin or "").netloc != host:
            return Response("Only CloudVision's own page can do this.", 403)
        return await call_next(request)

    @app.get("/api/status")
    def status() -> dict:
        return {
            "app": "cloudvision",
            "version": version("cloudvision"),
            "hasGrid": settings.has_grid,
            "howToGetGrid": None if settings.has_grid else doctor.clone_commands(settings),
            "samples": library.samples.for_page(),
        }

    @app.get("/data/catalog.json")
    def read_catalog() -> Response:
        return Response(orjson.dumps(library.for_page()), media_type="application/json", headers=FRESH)

    @app.get("/data/games/{name}.json")
    def read_game(name: str) -> FileResponse:
        # A file in an older format counts as missing, so the page imports it again.
        if not SAFE_ID.fullmatch(name) or not library.is_ready(name):
            raise HTTPException(404)
        return FileResponse(library.store.game(name), media_type="application/json", headers=FRESH)

    @app.get("/data/reports/{name}.json")
    def read_report(name: str) -> FileResponse:
        if not SAFE_ID.fullmatch(name) or not library.store.report(name).is_file():
            raise HTTPException(404)
        return FileResponse(library.store.report(name), media_type="application/json", headers=FRESH)

    @app.get("/data/maps/{name}.json")
    def read_map(name: str) -> FileResponse:
        if not SAFE_ID.fullmatch(name) or not library.has_map(name):
            raise HTTPException(404)
        return FileResponse(library.store.map(name), media_type="application/json", headers=FRESH)

    @app.get("/data/places/{name}.json")
    def read_places(name: str) -> FileResponse:
        if not SAFE_ID.fullmatch(name) or not library.store.places(name).is_file():
            raise HTTPException(404)
        return FileResponse(library.store.places(name), media_type="application/json", headers=FRESH)

    @app.get("/data/drawings/{name}.json")
    def read_drawing(name: str) -> FileResponse:
        if not SAFE_ID.fullmatch(name) or not library.has_drawing(name):
            raise HTTPException(404)
        return FileResponse(library.store.drawing(name), media_type="application/json", headers=FRESH)

    @app.get("/data/site-chances/{name}.json")
    def read_site_chances(name: str) -> FileResponse:
        if not SAFE_ID.fullmatch(name) or not library.has_site_chances(name):
            raise HTTPException(404)
        return FileResponse(library.store.site_chances(name), media_type="application/json", headers=FRESH)

    @app.get("/data/win-chances/{name}.json")
    def read_win_chances(name: str) -> FileResponse:
        if not SAFE_ID.fullmatch(name) or not library.has_win_chances(name):
            raise HTTPException(404)
        return FileResponse(library.store.win_chances(name), media_type="application/json", headers=FRESH)

    @app.get("/data/players/{name}.json")
    def read_players(name: str) -> Response:
        if not SAFE_ID.fullmatch(name) or not library.is_ready(name):
            raise HTTPException(404)
        return Response(orjson.dumps(library.players(name)), media_type="application/json", headers=FRESH)

    @app.get("/data/plans/{name}.json")
    def read_plans(name: str) -> Response:
        if not SAFE_ID.fullmatch(name) or not library.is_ready(name):
            raise HTTPException(404)
        return Response(orjson.dumps(library.plans(name)), media_type="application/json", headers=FRESH)

    @app.get("/data/utility/{name}.json")
    def read_utility(name: str) -> Response:
        if not SAFE_ID.fullmatch(name) or not library.is_ready(name):
            raise HTTPException(404)
        return Response(orjson.dumps(library.utility(name)), media_type="application/json", headers=FRESH)

    @app.get("/data/landings/{name}.json")
    def read_landings(name: str) -> Response:
        if not SAFE_ID.fullmatch(name) or not library.is_ready(name):
            raise HTTPException(404)
        return Response(orjson.dumps(library.landings(name)), media_type="application/json", headers=FRESH)

    @app.get("/data/operator/{name}.json")
    def read_operator(name: str) -> Response:
        if not SAFE_ID.fullmatch(name) or not library.is_ready(name):
            raise HTTPException(404)
        return Response(orjson.dumps(library.operator(name)), media_type="application/json", headers=FRESH)

    @app.get("/data/similar/{name}.json")
    def read_similar(name: str) -> Response:
        if not SAFE_ID.fullmatch(name) or not library.is_ready(name):
            raise HTTPException(404)
        return Response(orjson.dumps(library.similar(name)), media_type="application/json", headers=FRESH)

    @app.get("/data/beaten/{name}.json")
    def read_beaten(name: str) -> Response:
        if not SAFE_ID.fullmatch(name) or not library.is_ready(name):
            raise HTTPException(404)
        found = library.beaten(name)
        for tip in found["tips"]:
            tip["brief"] = brief(tip, writer)
        return Response(orjson.dumps(found), media_type="application/json", headers=FRESH)

    @app.post("/api/ai/tips/{name}/{key}")
    def write_tip(name: str, key: str) -> dict:
        """Accept only a reference to the evidence the coach saw, never a browser-supplied prompt."""
        if not SAFE_ID.fullmatch(name) or not library.is_ready(name):
            raise HTTPException(404)
        for tip in library.beaten(name)["tips"]:
            current = brief(tip)
            if current and current["key"] == key:
                return brief(tip, writer, write=True)
        return _problem("The rounds changed. Reopen the tip to see the new counts.", 409)

    @app.get("/data/lineups/{name}.json")
    def read_lineups(name: str) -> Response:
        """One team over several matches. The name holds the team's ID and those of the matches, see `demo.choice_name`."""
        return over_several(library.lineups, name)

    @app.get("/data/playbooks/{name}.json")
    def read_playbook(name: str) -> Response:
        """The scouting report of one team over several matches, named like its lineups."""
        return over_several(library.playbook, name)

    @app.get("/data/player-plans/{name}.json")
    def read_player_plan(name: str) -> Response:
        """The page for the players, named like the lineups. The lines are made by code."""
        return over_several(library.player_plan, name)

    @app.get("/data/similar-plans/{name}.json")
    def read_similar_plans(name: str) -> Response:
        """Similar rounds for each plan of one team over several matches, named like its lineups."""
        return over_several(library.similar_plans, name)

    def of_several[Found](count: Callable[[str, list[str]], Found | None], name: str) -> Found:
        team, *games = name.split("_")
        found = count(team, games) if all(SAFE_ID.fullmatch(part) for part in (team, *games)) else None
        if found is None:
            raise HTTPException(404)
        return found

    def over_several(count: Callable[[str, list[str]], dict | None], name: str) -> Response:
        return Response(orjson.dumps(of_several(count, name)), media_type="application/json", headers=FRESH)

    @app.get("/data/minimaps/{name}.json")
    def read_minimap_place(name: str) -> dict:
        """Where Riot's image lies on the map, in centimeters on GRID's axes."""
        found = minimaps.load(library.store, name) if SAFE_ID.fullmatch(name) else None
        if found is None:
            raise HTTPException(404)
        return {"left": found.left, "top": found.top, "width": found.width, "height": found.height}

    @app.get("/data/minimaps/{name}.png")
    def read_minimap(name: str) -> FileResponse:
        if not SAFE_ID.fullmatch(name) or not library.store.minimap(name).is_file():
            raise HTTPException(404)
        return FileResponse(library.store.minimap(name), media_type="image/png", headers=FRESH)

    @app.get("/data/ability-icons.json")
    def read_ability_icons() -> list[str]:
        """The abilities that have an icon, so the page asks for no other."""
        return ability_icons.names(library.store)

    @app.get("/data/ability-icons/{name}.png")
    def read_ability_icon(name: str) -> FileResponse:
        if not SAFE_ID.fullmatch(name) or not library.store.ability_icon(name).is_file():
            raise HTTPException(404)
        return FileResponse(library.store.ability_icon(name), media_type="image/png", headers=FRESH)

    @app.post("/api/games/{name}/import", status_code=202)
    def start_import(name: str) -> dict:
        return as_dict(library.start_import(name))

    @app.get("/api/games/{name}/import")
    def import_progress(name: str) -> dict:
        job = library.job(name)
        if job is None:
            raise HTTPException(404)
        return as_dict(job)

    @app.exception_handler(RequestValidationError)
    def not_readable(request: Request, error: RequestValidationError) -> JSONResponse:
        """FastAPI's own answer repeats what was sent, and that can hold a key."""
        return _problem("The app could not read this request. Reload the page, then try again.", 422)

    @app.exception_handler(BadService)
    def not_usable(request: Request, error: BadService) -> JSONResponse:
        return _problem(str(error), 400)

    @app.exception_handler(NoList)
    def no_list(request: Request, error: NoList) -> JSONResponse:
        return _problem(str(error), 502)

    @app.get("/api/ai")
    def ai_status() -> dict:
        return _ai_for_page(choice)

    @app.put("/api/ai")
    def save_ai(draft: Draft) -> dict:
        choice.save(draft)
        writer.service = choice.service
        return _ai_for_page(choice)

    @app.delete("/api/ai")
    def use_env_again() -> dict:
        choice.forget()
        writer.service = choice.service
        return _ai_for_page(choice)

    @app.get("/api/ai/models")
    def ai_models() -> dict:
        return {"models": [
            {"id": m.id, "name": m.name, "input": m.input, "output": m.output, "mayKeep": m.may_keep} for m in choice.models.that_fit()
        ], "suggested": SUGGESTED, "fallback": FALLBACK}

    @app.post("/api/ai/test")
    def test_ai(draft: Draft | None = None) -> dict:
        """Test what is on the page before it is saved, or the AI in use."""
        chosen = choice.check(draft) if draft else choice.service
        return asdict(writer.test(chosen))

    @app.get("/api/ai/player-plans/{name}")
    def plan_drafts(name: str) -> dict:
        plan, service = of_several(library.planned, name), writer.service
        off = isinstance(service, Off)
        return {"on": not off, "problem": service.problem if off else None, "drafts": {s: player_plan.draft(writer, f) for s, f in plan.sides.items()}}

    def side_facts(name: str, side: str) -> list[player_plan.Planned]:
        facts = of_several(library.planned, name).sides.get(side)
        if facts is None:
            raise HTTPException(404)
        return facts

    @app.post("/api/ai/player-plans/{name}/{side}")
    def write_plan_draft(name: str, side: str) -> dict:
        draft, problem = player_plan.write(writer, side_facts(name, side))
        return {"draft": draft, "problem": problem}

    @app.put("/api/ai/player-plans/{name}/{side}/{key}", response_model=None)
    def accept_plan_draft(name: str, side: str, key: str) -> dict | JSONResponse:
        draft = player_plan.accept(writer, side_facts(name, side), key)
        return _problem("This draft has changed. Reload the page, then try again.", 409) if draft is None else {"draft": draft}

    @app.delete("/api/ai/player-plans/{name}/{side}")
    def discard_plan_draft(name: str, side: str) -> dict:
        player_plan.discard(library.store, side_facts(name, side))
        return {"draft": None}

    @app.get("/api/our-plans/{team}/{map_file}/{side}", response_model=None)
    def read_our_plan(team: str, map_file: str, side: str) -> dict | JSONResponse:
        if (path := library.our_plan(team, map_file, side)) is None:
            raise HTTPException(404)
        # A text that can't be read must never look like an empty one, because the page would save over it.
        try:
            return {"text": OurPlan.model_validate(read_json(path)).text}
        except FileNotFoundError:
            return {"text": ""}
        except (OSError, ValueError):
            return _problem(f"Your saved text could not be read. The file is {path}.", 500)

    @app.put("/api/our-plans/{team}/{map_file}/{side}", response_model=None)
    def save_our_plan(team: str, map_file: str, side: str, ours: OurPlan) -> dict | JSONResponse:
        if (path := library.our_plan(team, map_file, side)) is None:
            raise HTTPException(404)
        try:
            write_json(path, {"text": ours.text})
        except OSError:
            return _problem("Your text could not be saved. Try again.", 500)
        return {"text": ours.text}

    @app.exception_handler(Unreadable)
    def landings_unreadable(request: Request, error: Unreadable) -> JSONResponse:
        return _problem(str(error), 500)

    @app.put("/api/confirmed-landings", response_model=None)
    def save_landing(landing: Landing) -> dict | JSONResponse:
        if not library.has_map_file(landing.map):
            return _problem("No match in the list was played on this map.", 404)
        if ABILITIES.get(landing.ability, {}).get("landing") == "not_possible":
            return _problem("This ability is placed on a map screen, so its landing can't be confirmed.", 400)
        try:
            return {"id": library.confirmed.save(landing)}
        except OSError:
            return _problem("The landing could not be saved. Try again.", 500)

    @app.delete("/api/confirmed-landings/{key}", response_model=None)
    def remove_landing(key: str) -> dict | JSONResponse:
        try:
            library.confirmed.remove(key)
        except OSError:
            return _problem("The landing could not be removed. Try again.", 500)
        return {"id": key}

    @app.get("/api/{rest:path}")
    def unknown(rest: str):
        raise HTTPException(404)

    if (settings.web / "index.html").is_file():
        app.mount("/", _Page(directory=settings.web, html=True))
    else:
        @app.get("/")
        def not_built() -> HTMLResponse:
            return HTMLResponse(NOT_BUILT.format(commands=doctor.web_commands()))
    return app


def _problem(text: str, status: int) -> JSONResponse:
    return JSONResponse({"problem": text}, status)


def _ai_for_page(choice: Choice) -> dict:
    """What the page may know. Of the key, only the end of a long one."""
    ai = choice.service
    in_env = not isinstance(choice.env, Off)
    source = "app" if choice.is_saved else "env" if in_env or choice.env.problem else None
    page = {"on": False, "kind": "off", "service": None, "url": None, "model": None, "hasKey": False, "keyEnd": None}
    if isinstance(ai, Off):
        return page | {"problem": ai.problem, "source": source, "inEnv": in_env}
    key_end = ai.key[-4:] if ai.key and len(ai.key) >= 12 else None
    return {
        "on": True, "kind": ai.kind, "service": ai.name, "url": ai.url, "model": ai.model, "hasKey": bool(ai.key), "keyEnd": key_end,
        "problem": None, "source": source, "inEnv": in_env,
    }


class _Page(StaticFiles):
    """The built web app. The page itself is always checked for a newer version."""

    def file_response(self, full_path, *args, **kwargs):
        response = super().file_response(full_path, *args, **kwargs)
        if str(full_path).endswith(".html"):
            response.headers.update(FRESH)
        return response
