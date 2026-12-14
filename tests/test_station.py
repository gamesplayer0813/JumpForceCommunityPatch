"""Exercise the local HTTP handler with in-memory requests and no listening port."""

import io
import json
import tempfile
import threading
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from jfcp import station
from jfcp.avatars import LIMIT
from jfcp.i18n import ACTIVE


class Request:
    def __init__(self, data):
        self.source, self.result = io.BytesIO(data), io.BytesIO()

    def makefile(self, *args):
        return self.source

    def settimeout(self, *args):
        pass

    def sendall(self, data):
        self.result.write(data)


class StationTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        self.enterContext(patch.object(station, "steam_source"))
        self.enterContext(patch.object(station.offline, "steam_language", return_value="en"))
        self.catalog = self.enterContext(patch.object(station, "Catalog")).return_value
        self.catalog.localized.side_effect = lambda lang: {"label": lang}
        self.launch = self.enterContext(patch.object(station.launch, "launch"))
        self.remove = self.enterContext(patch.object(station.deployment, "remove"))
        self.enterContext(patch.object(station.deployment, "closed_game"))
        self.app = station.Station(root, root / "mock game")
        self.server = SimpleNamespace(
            host="127.0.0.1:9000",
            origin="http://127.0.0.1:9000",
            token="synthetic",
            station=self.app,
        )

    def request(self, path, payload=None, method="POST", **overrides):
        body = json.dumps(payload or {}).encode()
        headers = {
            "Host": self.server.host,
            "Origin": self.server.origin,
            "X-JFCP-Session": self.server.token,
            "Content-Length": str(len(body)),
            "Content-Type": "application/json",
            **overrides,
        }
        lines = [f"{method} {path} HTTP/1.0", *(f"{k}: {v}" for k, v in headers.items())]
        fake = Request(("\r\n".join(lines) + "\r\n\r\n").encode() + body)
        station.Handler(fake, ("127.0.0.1", 10000), self.server)
        head, output = fake.result.getvalue().split(b"\r\n\r\n", 1)
        status = int(head.split()[1])
        return status, output if method == "GET" else json.loads(output)

    def test_only_app_files_are_served_without_token(self):
        for name in station.STATIC:
            status, data = self.request(name, method="GET", **{"X-JFCP-Session": ""})
            self.assertEqual(status, 200)
            self.assertTrue(data)
        for path in ("/api/open", "/api/launch", "/.local/config.json", "/../README.md"):
            self.assertEqual(self.request(path, method="GET")[0], 404)
        self.launch.assert_not_called()

    def test_post_requires_exact_origin_host_media_type_and_session(self):
        for overrides in (
            {"Origin": "https://example.com"},
            {"Host": "example.com"},
            {"X-JFCP-Session": ""},
            {"Content-Type": "text/plain"},
            {"Transfer-Encoding": "chunked"},
        ):
            with self.subTest(overrides=overrides):
                status, _ = self.request(
                    "/api/launch", {"confirmed": True, "installed": None}, **overrides
                )
                self.assertEqual(status, 403)
        self.assertEqual(self.request("/api/save", **{"Content-Length": str(LIMIT + 1)})[0], 413)
        self.assertEqual(self.request("/api/open", {"language": "xx"})[0], 400)
        self.launch.assert_not_called()

    def test_language_requests_are_isolated(self):
        language = ACTIVE.get()
        for lang in ("ja", "en", "zh-CN", "zh-TW"):
            status, result = self.request("/api/open", {"language": lang})
            self.assertEqual(status, 200)
            self.assertEqual(result["catalog"], {"label": lang})
            self.assertEqual(result["revision"], 0)
            self.assertEqual(ACTIVE.get(), language)
        self.assertIsInstance(self.app.stopping, threading.Event)
        self.assertFalse(self.app.stopping.is_set())
        self.assertEqual(self.request("/api/close")[0], 200)
        self.assertTrue(self.app.stopping.is_set())

    def test_offline_options_require_confirmation_and_reject_online(self):
        self.assertEqual(self.request("/api/session")[1]["state"], "idle")
        body = {"route": "offline", "options": {"text": "ja", "guard": True, "tracking": False}}
        with patch.object(self.app.session, "start") as run:
            for fields in (
                body,
                {**body, "confirmed": 1},
                {**body, "route": "online", "confirmed": True},
                {**body, "options": {"short": True, "path": "unknown"}, "confirmed": True},
            ):
                self.assertEqual(self.request("/api/offline", fields)[0], 409)
            run.assert_not_called()
            self.assertEqual(self.request("/api/offline", {**body, "confirmed": True})[0], 200)
            run.assert_called_once_with(
                station.offline.Options("offline", "ja", True), background=True
            )
            self.launch.assert_not_called()

    def test_practice_session_never_launches_stock_or_mixes_rules(self):
        with patch.object(self.app.session, "start") as run:
            for route, experiment in (("gbc-lab", "guard"), ("asta-lab", "tracking")):
                body = {"route": route, "confirmed": True, "options": {experiment: True}}
                for bad in (
                    {**body, "confirmed": False},
                    {**body, "options": {"guard": True, "tracking": True}},
                    {**body, "options": {"battle_id": 10}},
                ):
                    self.assertEqual(self.request("/api/offline", bad)[0], 409)
                run.assert_not_called()
                self.assertEqual(self.request("/api/offline", body)[0], 200)
                run.assert_called_once_with(
                    station.offline.Options(route, **{experiment: True}), background=True
                )
                run.reset_mock()
        self.launch.assert_not_called()

    def test_active_session_blocks_manual_restore_and_online_launch(self):
        with patch.object(station.offline_session, "restore") as restore:
            self.assertEqual(self.request("/api/restore", {"confirmed": True})[0], 409)
            self.app.session.state = "active"
            self.assertEqual(
                self.request(
                    "/api/launch", {"confirmed": True, "installed": None, "route": "online"}
                )[0],
                409,
            )
            self.assertEqual(self.request("/api/restore", {"confirmed": True})[0], 409)
            restore.assert_not_called()
            self.launch.assert_not_called()

    def test_preparing_a_pair_returns_only_the_file_name_without_starting_a_game(self):
        with (
            patch.object(station.offline, "pair", return_value=Path("private/log.json")) as pair,
            patch.object(self.app.session, "start") as start,
        ):
            body = {"route": "gbc-lab", "options": {"text": "ja"}}
            self.assertEqual(self.request("/api/pair", body)[0], 409)
            pair.assert_not_called()
            body["confirmed"] = True
            self.assertEqual(self.request("/api/pair", body), (200, {"file": "log.json"}))
            self.app.session.state = "active"
            self.assertEqual(self.request("/api/pair", body)[0], 409)
            pair.assert_called_once_with(
                self.app.local, self.app.game, station.offline.Options("gbc-lab", "ja")
            )
            start.assert_not_called()
            self.launch.assert_not_called()

    def test_text_comparison_uses_the_session_without_saving_or_starting_the_game(self):
        body = {"language": "zh-TW", "query": "質問", "group": "systemtext"}
        expected = {"count": 1, "matches": [{"text": {"ja": "質問"}}]}
        with (
            patch.object(self.app.lookup, "search", return_value=expected) as search,
            patch.object(self.app.library, "save") as save,
        ):
            self.assertEqual(
                self.request("/api/lookup", body, Origin="https://bad.invalid")[0], 403
            )
            self.assertEqual(self.request("/api/lookup", method="GET")[0], 404)
            search.assert_not_called()
            self.assertEqual(self.request("/api/lookup", body), (200, expected))
            search.assert_called_once_with("systemtext", "質問")
            self.launch.assert_not_called()
            save.assert_not_called()

    def test_intro_requires_an_explicit_action_and_confirmation(self):
        with patch.object(station.intro, "update", return_value="original") as update:
            self.assertEqual(self.request("/api/intro", {"action": "short"})[0], 409)
            self.assertEqual(
                self.request("/api/intro", {"action": "unknown", "confirmed": True})[0], 409
            )
            update.assert_not_called()
            self.assertEqual(
                self.request("/api/intro", {"action": "status"}), (200, {"intro": "original"})
            )
            update.assert_called_once_with(self.app.game, "status")

    def test_backup_is_explicit_and_returns_no_files_or_account_information(self):
        with patch.object(
            station.save_copy, "capture", return_value={"sha256": "x", "bytes": 10}
        ) as capture:
            self.assertEqual(self.request("/api/backup", {})[0], 409)
            capture.assert_not_called()
            self.assertEqual(
                self.request("/api/backup", {"confirmed": True}), (200, {"sha256": "x"})
            )
            capture.assert_called_once_with(self.app.local, self.app.game)

    def test_install_and_remove_require_confirmation_and_matching_state(self):
        for body in ({}, {"confirmed": True}, {"confirmed": 1, "installed": None}):
            self.assertEqual(self.request("/api/launch", body)[0], 409)
        self.launch.assert_not_called()
        payload = {"confirmed": True, "installed": None, "route": "offline"}
        self.assertEqual(self.request("/api/launch", payload), (200, {"installed": None}))
        self.launch.assert_called_once_with(self.app.local, self.app.game, "offline", None)
        with patch.object(station.launch, "installed", return_value="offline"):
            self.assertEqual(self.request("/api/status"), (200, {"installed": "offline"}))
            self.assertEqual(self.request("/api/remove", payload)[0], 409)
            self.remove.assert_not_called()
            payload["installed"] = "offline"
            self.assertEqual(self.request("/api/remove", payload), (200, {"installed": None}))
            self.remove.assert_called_once()

    def test_library_changes_persist_and_stale_requests_fail(self):
        body = {
            "revision": 0,
            "state": {
                "active": 1,
                "slots": [
                    {
                        "number": 1,
                        "name": "A",
                        "moves": {"selected": None, "presets": []},
                        "looks": {"selected": None, "presets": []},
                    }
                ],
            },
        }
        status, saved = self.request("/api/save", body)
        self.assertEqual(status, 200)
        self.assertTrue(saved["canUndo"])
        self.assertEqual(self.request("/api/save", body)[0], 409)
        self.assertEqual(self.request("/api/undo", {"revision": 1})[1]["state"]["active"], None)
