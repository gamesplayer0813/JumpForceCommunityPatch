"""A private loopback UI. Only static app assets can be read without the session token."""

import hmac
import json
import secrets
import subprocess
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from . import deployment, intro, launch, menu, offline, offline_session, save_copy
from .avatar_catalog import Catalog
from .avatars import LIMIT, Library
from .combat import require, steam_source
from .files import ROOT
from .game import REFERENCE_BUILD
from .i18n import ACTIVE, LANGUAGES, tr
from .text_lookup import TextLookup

STATIC = {
    "/": ("index.html", "text/html"),
    "/app.css": ("app.css", "text/css"),
    "/i18n.js": ("i18n.js", "text/javascript"),
    "/model.js": ("model.js", "text/javascript"),
    "/app.js": ("app.js", "text/javascript"),
}


class Station:
    def __init__(self, local: Path, game: Path):
        self.local, self.game = local, game
        self.language = ACTIVE.get()
        pak = steam_source(game, full_hash=False)
        self.catalog = Catalog(pak)
        self.lookup = TextLookup(pak)
        self.session = offline_session.Session(local, game)
        self.library = Library(local, self.catalog)
        self.stopping = threading.Event()
        self.lock = threading.Lock()
        self.last_used = time.monotonic()

    def request(self, path: str, body: dict) -> dict:
        self.last_used = time.monotonic()
        if path == "/api/open":
            return {
                **self.library.read(),
                "language": ACTIVE.get(),
                "build": REFERENCE_BUILD,
                "catalog": self.catalog.localized(ACTIVE.get()),
                "installed": launch.installed(self.local, self.game),
                "session": self.session.status(),
                "baseLanguage": offline.steam_language(self.game),
            }
        if path == "/api/save":
            return self.library.save(body.get("revision"), body.get("state"))
        if path == "/api/lookup":
            return self.lookup.search(body.get("group"), body.get("query"))
        if path == "/api/backup":
            require(body.get("confirmed") is True, tr("menu_request"))
            record = save_copy.capture(self.local, self.game)
            return {"sha256": record["sha256"]}
        if path == "/api/intro":
            action = body.get("action")
            if action != "status":
                require(
                    self.session.status()["state"] in ("idle", "finished", "failed"),
                    tr("offline_pending"),
                )
            require(
                action in ("status", "short", "restore")
                and (action == "status" or body.get("confirmed") is True),
                tr("menu_request"),
            )
            if action == "short":
                steam_source(self.game, full_hash=False)
            return {"intro": intro.update(self.game, action)}
        if path == "/api/status":
            return {"installed": launch.installed(self.local, self.game)}
        if path == "/api/session":
            return self.session.status()
        if path == "/api/pair":
            require(body.get("confirmed") is True, tr("menu_request"))
            require(
                self.session.status()["state"] in ("idle", "finished", "failed"),
                tr("offline_pending"),
            )
            options = offline.Options.from_request(body.get("route"), body.get("options"))
            return {"file": offline.pair(self.local, self.game, options).name}
        if path == "/api/offline":
            require(body.get("confirmed") is True, tr("menu_request"))
            options = offline.Options.from_request(body.get("route"), body.get("options"))
            self.session.start(options, background=True)
            return self.session.status()
        if path == "/api/restore":
            require(
                body.get("confirmed") is True and self.session.status()["state"] == "recover",
                tr("wrong_receipt"),
            )
            offline_session.restore(self.local, self.game)
            self.session = offline_session.Session(self.local, self.game)
            return self.session.status()
        if path == "/api/undo":
            return self.library.undo(body.get("revision"))
        if path == "/api/launch":
            route = body.get("route")
            require(body.get("confirmed") is True and "installed" in body, tr("menu_request"))
            require(
                self.session.status()["state"] in ("idle", "finished", "failed"),
                tr("offline_pending"),
            )
            launch.launch(self.local, self.game, route, body["installed"])
            return {"installed": None}
        if path == "/api/remove":
            before = launch.installed(self.local, self.game)
            require(
                before and before == body.get("installed") and body.get("confirmed") is True,
                tr("wrong_receipt"),
            )
            deployment.closed_game()
            deployment.remove(self.local, self.game, menu.PACKAGES, menu.RECEIPT)
            return {"installed": None}
        if path == "/api/close":
            self.stopping.set()
            return {}
        raise ValueError(tr("menu_request"))


class Server(ThreadingHTTPServer):
    # Wait for any in-progress install before closing the process.
    daemon_threads = False

    def __init__(self, station):
        super().__init__(("127.0.0.1", 0), Handler)
        self.timeout = 0.5
        self.station = station
        self.host = f"127.0.0.1:{self.server_port}"
        self.origin = "http://" + self.host
        self.token = secrets.token_urlsafe(32)


class Handler(BaseHTTPRequestHandler):
    def setup(self):
        super().setup()
        self.connection.settimeout(8)

    def log_message(self, *args):
        pass

    def send(self, status, content, media="application/json"):
        if isinstance(content, dict):
            content = json.dumps(content, ensure_ascii=False, separators=(",", ":")).encode()
        self.send_response(status)
        self.send_header("Content-Type", media + "; charset=utf-8")
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; "
            "img-src 'self' data:; frame-ancestors 'none'; form-action 'none'; base-uri 'none'",
        )
        self.end_headers()
        self.wfile.write(content)

    def do_GET(self):
        if self.headers.get("Host") != self.server.host or self.path not in STATIC:
            self.send(404, {})
            return
        name, media = STATIC[self.path]
        asset = ROOT / "menu" / name
        self.send(200, asset.read_bytes(), media)

    def do_POST(self):
        session = self.headers.get("X-JFCP-Session", "")
        if (
            self.headers.get("Host") != self.server.host
            or self.headers.get("Origin") != self.server.origin
            or not session.isascii()
            or not hmac.compare_digest(session, self.server.token)
            or self.headers.get_content_type() != "application/json"
            or self.headers.get("Transfer-Encoding")
        ):
            self.send(403, {})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= LIMIT:
                self.send(413, {})
                return
            body = json.loads(self.rfile.read(length).decode("utf-8"))
            if not isinstance(body, dict):
                raise ValueError
        except (ValueError, RecursionError):
            self.send(400, {})
            return
        station = self.server.station
        lang = body.get("language", station.language)
        if lang not in LANGUAGES:
            self.send(400, {})
            return
        token = ACTIVE.set(lang)
        try:
            with station.lock:
                result = station.request(self.path, body)
        except (ValueError, OSError, subprocess.SubprocessError) as exc:
            self.send(409, {"error": str(exc)})
            return
        finally:
            ACTIVE.reset(token)
        self.send(200, result)


def play(local: Path, game: Path):
    station = Station(local, game)
    print(tr("menu_open"), flush=True)
    with Server(station) as server:
        # URL fragments stay in the browser. JS moves the token to this tab's
        # session storage and immediately removes the fragment.
        require(webbrowser.open(server.origin + "/#" + server.token, new=1), tr("menu_browser"))
        try:
            while not station.stopping.is_set() and time.monotonic() - station.last_used < 7200:
                server.handle_request()
        except KeyboardInterrupt:
            pass
    print(tr("menu_closed"))
