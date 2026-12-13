import io
import tempfile
import unittest
from dataclasses import replace
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from jfcp import deployment, gbc, launch, menu
from jfcp.files import digest
from jfcp.game import PAKS


class LaunchTests(unittest.TestCase):
    """Protect the signed client, old receipts and private files. Never start Steam."""

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.local, self.game = Path(temp.name) / "toolkit", Path(temp.name) / "test"
        self.local.mkdir()
        (self.game / PAKS).mkdir(parents=True)
        self.enterContext(redirect_stdout(io.StringIO()))
        self.paths, packages = {}, {}
        for kind, existing in menu.PACKAGES.items():
            source = self.local / existing.filename
            source.write_bytes(b"synthetic menu " + kind.encode())
            self.paths[kind] = source
            packages[kind] = deployment.Package(existing.filename, existing.binder, digest(source))
        self.enterContext(patch.dict(menu.PACKAGES, packages))
        self.game_check = self.enterContext(patch.object(deployment, "closed_game"))
        self.archive_check = self.enterContext(patch.object(launch, "steam_source"))
        self.steam = self.enterContext(patch.object(launch, "start_steam"))

    def test_every_route_opens_the_original_game_without_an_unsigned_package(self):
        with patch.object(deployment, "install") as install, patch.object(menu, "build") as build:
            for name in menu.PACKAGES:
                launch.launch(self.local, self.game, name, None)
                self.assertIsNone(launch.installed(self.local, self.game))
                self.assertEqual(list((self.game / PAKS).rglob("*.pak")), [])
            install.assert_not_called()
            build.assert_not_called()
        self.assertEqual(self.steam.call_count, len(menu.PACKAGES))
        self.archive_check.assert_called_with(self.game, full_hash=False)

    def test_bad_routes_and_running_game_never_invoke_steam(self):
        for rejected in ("ranked", "../../home", "offline?skip=1", "gbc", None, ["offline"]):
            with self.assertRaises(ValueError):
                launch.launch(self.local, self.game, rejected, None)
        self.game_check.side_effect = ValueError("playing")
        with self.assertRaises(ValueError):
            launch.launch(self.local, self.game, "home", None)
        self.steam.assert_not_called()
        self.archive_check.assert_not_called()

    def test_no_gameplay_mod_or_unrelated_file_may_ride_along(self):
        existing = self.game / PAKS / "unrelated.pak"
        existing.write_bytes(b"original")
        with self.assertRaises(ValueError):
            launch.launch(self.local, self.game, "online", None)
        self.assertEqual(existing.read_bytes(), b"original")
        existing.unlink()
        (self.local / gbc.RECEIPT).write_text("{}")
        with self.assertRaises(ValueError):
            launch.launch(self.local, self.game, "offline", None)
        self.steam.assert_not_called()

    def test_older_unsigned_install_must_be_removed_even_when_route_is_unchanged(self):
        current = menu.PACKAGES["home"]
        source = self.local / "older.pak"
        source.write_bytes(b"older synthetic home")
        old = replace(current, sha256=digest(source))
        menu.PACKAGES["home"] = replace(current, previous=(old.sha256,))
        deployment.install(self.local, self.game, source, "home", old, menu.RECEIPT)
        target = deployment.destination(self.game, current)
        self.assertEqual(launch.installed(self.local, self.game), "home")
        for previous in ("home", None):
            with self.assertRaises(ValueError):
                launch.launch(self.local, self.game, "home", previous)
        self.assertEqual(digest(target), old.sha256)
        deployment.remove(self.local, self.game, menu.PACKAGES, menu.RECEIPT)
        self.assertFalse(target.exists())
        self.steam.assert_not_called()

    def test_altered_mod_cannot_be_silently_removed(self):
        pkg = menu.PACKAGES["home"]
        deployment.install(self.local, self.game, self.paths["home"], "home", pkg, menu.RECEIPT)
        target = deployment.destination(self.game, pkg)
        target.write_bytes(b"user data")
        with self.assertRaises(ValueError):
            launch.launch(self.local, self.game, "home", None)
        with self.assertRaises(ValueError):
            deployment.remove(self.local, self.game, menu.PACKAGES, menu.RECEIPT)
        self.assertEqual(target.read_bytes(), b"user data")
        self.steam.assert_not_called()

    def test_launch_failure_has_no_effect_on_saved_files(self):
        self.steam.side_effect = ValueError("Steam unavailable")
        with self.assertRaises(ValueError):
            launch.launch(self.local, self.game, "missions", None)
        self.assertIsNone(launch.installed(self.local, self.game))
        self.assertFalse(list((self.game / PAKS).iterdir()))

    def test_install_and_launch_rejects_wrong_game_version(self):
        self.archive_check.side_effect = ValueError("build mismatch")
        with self.assertRaises(ValueError):
            launch.launch(self.local, self.game, "offline", None)
        self.steam.assert_not_called()
