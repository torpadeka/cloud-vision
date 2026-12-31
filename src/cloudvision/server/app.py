"""The local server. It hands out the page and the imported files, and runs imports.

The page reads the same files from a plain web server, so everything under /data is a
file name, and everything that needs Python is under /api.
"""

from __future__ import annotations

from dataclasses import asdict
from importlib.metadata import version
from urllib.parse import urlsplit

import orjson
from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles

from .. import doctor
from ..ai.service import Off, Service
from ..ai.writer import Writer
from ..library import Library, as_dict
from ..settings import Settings
from ..store import SAFE_ID

LOCAL_NAMES = {"127.0.0.1", "localhost", "[::1]"}
FRESH = {"Cache-Control": "no-cache"}

NOT_BUILT = """<!doctype html><html lang="en"><meta charset="utf-8"><title>CloudVision</title>
<body style="font:17px/1.6 system-ui;max-width:40rem;margin:4rem auto;padding:0 1rem">
<h1>One step left</h1><p>The web app is not built yet. Run these two commands in the project folder, then reload this page:</p>
<pre style="background:#eef2f6;padding:1rem;border-radius:8px">{commands}</pre></body></html>"""


def create_app(settings: Settings, library: Library | None = None, writer: Writer | None = None) -> FastAPI:
    library = library or Library(settings)
    writer = writer or Writer(settings.ai, library.store)
    app = FastAPI(title="CloudVision", docs_url=None, redoc_url=None, openapi_url=None)
    app.state.library = library

    @app.middleware("http")
    async def only_this_computer(request: Request, call_next):
        """Keep other websites in the same browser away from the data and the actions."""
        host = request.headers.get("host", "")
        if urlsplit(f"//{host}").hostname not in {n.strip("[]") for n in LOCAL_NAMES}:
            return Response("This app only answers on this computer.", 403)
        origin = request.headers.get("origin")
        if request.method not in ("GET", "HEAD") and origin and urlsplit(origin).netloc != host:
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

    @app.post("/api/games/{name}/import", status_code=202)
    def start_import(name: str) -> dict:
        return as_dict(library.start_import(name))

    @app.get("/api/games/{name}/import")
    def import_progress(name: str) -> dict:
        job = library.job(name)
        if job is None:
            raise HTTPException(404)
        return as_dict(job)

    @app.get("/api/ai")
    def ai_status() -> dict:
        return _ai_for_page(writer.service)

    @app.post("/api/ai/test")
    def test_ai() -> dict:
        return asdict(writer.test())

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


def _ai_for_page(ai: Service | Off) -> dict:
    """What the page may know. Of the key, only the end of a long one."""
    if isinstance(ai, Off):
        return {"on": False, "service": None, "url": None, "model": None, "keyEnd": None, "problem": ai.problem}
    key_end = ai.key[-4:] if ai.key and len(ai.key) >= 12 else None
    return {"on": True, "service": ai.name, "url": ai.url, "model": ai.model, "keyEnd": key_end, "problem": None}


class _Page(StaticFiles):
    """The built web app. The page itself is always checked for a newer version."""

    def file_response(self, full_path, *args, **kwargs):
        response = super().file_response(full_path, *args, **kwargs)
        if str(full_path).endswith(".html"):
            response.headers.update(FRESH)
        return response
