import io
import tempfile
import unittest
from dataclasses import replace
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from jfcp import deployment, gbc, launch, menu
from jfcp.files import digest, read_json
from jfcp.game import PAKS


class LaunchTests(unittest.TestCase):
    """Swap synthetic packages in a disposable game tree. Never start Steam."""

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
        self.preferences = self.enterContext(
            patch.object(menu.game_text, "preferences", return_value=("schinese", None))
        )
        self.enterContext(patch.object(menu, "inspect", return_value=(b"dummy", [], {})))
        self.enterContext(patch.object(menu, "candidate"))
        self.build = self.enterContext(
            patch.object(menu, "build", side_effect=lambda *a: self.paths[a[-1]])
        )
        self.steam = self.enterContext(patch.object(launch, "start_steam"))

    def test_all_routes_and_switching_do_not_accumulate_mods(self):
        previous = None
        for name in menu.PACKAGES:
            launch.launch(self.local, self.game, name, previous)
            self.assertEqual(launch.installed(self.local, self.game), name)
            self.assertEqual(
                list((self.game / PAKS).rglob("*.pak")),
                [deployment.destination(self.game, menu.PACKAGES[name])],
            )
            self.assertEqual(read_json(self.local / menu.RECEIPT)["kind"], name)
            previous = name
        launch.launch(self.local, self.game, previous, previous)
        self.assertEqual(self.build.call_count, len(menu.PACKAGES))
        self.assertEqual(self.steam.call_count, len(menu.PACKAGES) + 1)
        self.archive_check.assert_called_with(self.game, full_hash=True)

    def test_bad_routes_and_running_game_never_invoke_steam(self):
        for rejected in ("ranked", "../../home", "offline?skip=1", "gbc", None, ["offline"]):
            with self.assertRaises(ValueError):
                launch.launch(self.local, self.game, rejected, None)
        self.game_check.side_effect = ValueError("playing")
        with self.assertRaises(ValueError):
            launch.launch(self.local, self.game, "home", None)
        self.steam.assert_not_called()
        self.archive_check.assert_not_called()

    def test_unsupported_lobby_tables_never_replace_an_existing_install(self):
        launch.launch(self.local, self.game, "home", None)
        self.preferences.return_value = ("english", "fr")
        with self.assertRaises(ValueError):
            launch.launch(self.local, self.game, "shop", "home")
        self.assertEqual(launch.installed(self.local, self.game), "home")
        self.steam.assert_called_once()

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

    def test_changed_target_and_stale_ui_do_not_replace_an_install(self):
        launch.launch(self.local, self.game, "home", None)
        with self.assertRaises(ValueError):
            launch.launch(self.local, self.game, "offline", None)
        target = deployment.destination(self.game, menu.PACKAGES["home"])
        target.write_bytes(b"user edit")
        with self.assertRaises(ValueError):
            launch.launch(self.local, self.game, "shop", "home")
        self.assertEqual(target.read_bytes(), b"user edit")
        self.steam.assert_called_once()

    def test_failed_switch_restores_previous_private_package(self):
        launch.launch(self.local, self.game, "shop", None)
        self.paths["missions"].write_bytes(b"damaged")
        with self.assertRaises(ValueError):
            launch.launch(self.local, self.game, "missions", "shop")
        self.assertEqual(launch.installed(self.local, self.game), "shop")
        self.steam.assert_called_once()

    def test_game_opened_during_build_aborts_before_install(self):
        self.game_check.side_effect = [None, ValueError("playing")]
        with self.assertRaises(ValueError):
            launch.launch(self.local, self.game, "home", None)
        self.assertIsNone(launch.installed(self.local, self.game))
        self.steam.assert_not_called()

    def test_url_failure_leaves_a_valid_receipt_for_removal(self):
        self.steam.side_effect = ValueError("Steam unavailable")
        with self.assertRaises(ValueError):
            launch.launch(self.local, self.game, "missions", None)
        self.assertEqual(launch.installed(self.local, self.game), "missions")
        deployment.remove(self.local, self.game, menu.PACKAGES, menu.RECEIPT)
        self.assertIsNone(launch.installed(self.local, self.game))

    def test_previous_known_version_is_upgraded_and_can_be_rolled_back(self):
        current = menu.PACKAGES["home"]
        source = self.local / "older.pak"
        source.write_bytes(b"older synthetic home")
        old = replace(current, sha256=digest(source))
        menu.PACKAGES["home"] = replace(current, previous=(old.sha256,))
        deployment.install(self.local, self.game, source, "home", old, menu.RECEIPT)
        destination = deployment.destination(self.game, current)
        self.assertEqual(launch.installed(self.local, self.game), "home")
        with patch.object(menu, "build", return_value=source), self.assertRaises(ValueError):
            launch.launch(self.local, self.game, "home", "home")
        self.assertEqual(digest(destination), old.sha256)
        self.steam.assert_not_called()
        launch.launch(self.local, self.game, "home", "home")
        self.assertEqual(digest(destination), current.sha256)
        self.steam.assert_called_once()
