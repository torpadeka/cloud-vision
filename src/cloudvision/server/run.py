"""Start the server on this computer only, and open the page."""

from __future__ import annotations

import socket
import threading
import webbrowser

import uvicorn

from .. import repo_check
from ..library import Library
from ..settings import Settings
from .app import create_app

HOST = "127.0.0.1"


def open_socket(port: int) -> socket.socket:
    """Listen on the usual port, or on any free one if it is taken."""
    for number in (port, 0):
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):  # Windows: don't share a port another app uses
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        try:
            sock.bind((HOST, number))
            return sock
        except OSError:
            sock.close()
            if not number:
                raise
    raise AssertionError("unreachable")


def start(settings: Settings, port: int, open_browser: bool) -> int:
    if repo_check.install_hook(settings.project):
        print("Switched on the commit check for this folder. It keeps match data and keys out of git.")
    library = Library(settings)
    sock = open_socket(port)
    actual = sock.getsockname()[1]
    address = f"http://{HOST}:{actual}"
    if actual != port:
        print(f"Port {port} is already in use, so the app runs on another one.")
    if not settings.has_grid:
        print("No match data found, so the app shows made-up matches. To add real ones: uv run cloudvision doctor")

    server = uvicorn.Server(uvicorn.Config(create_app(settings, library), log_level="warning"))
    library.get_minimaps()
    library.get_ability_icons()
    library.make_samples()
    library.find_sample_key_rounds()
    print(f"CloudVision is running at {address}\nPress Ctrl+C to stop.", flush=True)
    if open_browser:
        threading.Timer(0.8, webbrowser.open, [address]).start()
    try:
        server.run(sockets=[sock])
    finally:
        library.close()
    return 0
