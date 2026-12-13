"""Opt-in verification using a local Steam install. Never deploys to the actual game."""

import io
import shutil
import subprocess
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from jfcp import game_text, gbc
from jfcp.combat import EXPORTS, members, read_export, sha, steam_source
from jfcp.files import LOCAL, digest
from jfcp.game import PAKS, locate
from jfcp.guard_flow import EXPERIMENT, GUARD, STOCK, Graph
from jfcp.load_check import STAND
from jfcp.text_ini import Settings
from jfcp.text_tables import PROFILES, audit, read_language
from jfcp.toolchain import REPAK


class SteamCheck(unittest.TestCase):
    def test_feedback_evidence_labels(self):
        """Check text presence only. No display or gameplay conclusions follow."""
        pak = steam_source(locate(LOCAL), full_hash=False)
        ids = {
            "E-SystemMenu": (3, 6, 8, 9, 16, 43, 48, 83, 84, 85, 86, 87, 95, 100, 101),
            "F-BattleCounter": (6, 8, 13, 14, 15, 29, 49),
            "P-Pause": (4, 7, 8, 14, 29, 46),
            "D-Battle": (37, 39),
            "R-ETC": (105, 127, 148, 151, 170),
            "K-TipsInfo": (9, 19, 27, 28, 29, 30, 31, 45, 46),
            "K-BattleTutorial": (1013, 1014, 2005, 3007, 3008),
            "P-ActionInfo": (5,),
        }
        self.assertEqual(sum(map(len, ids.values())), 50)
        for locale in PROFILES:
            rows = read_language(pak, locale)
            for table, keys in ids.items():
                for key in keys:
                    with self.subTest(locale=locale, table=table, key=key):
                        self.assertTrue(rows["systemtext", table + ".stx", key])

    def test_installed_text_and_settings_copy_only(self):
        game = locate(LOCAL)
        pak = steam_source(game, full_hash=False)
        live = game_text.config_path()
        original = game_text.file_data(live)
        with tempfile.TemporaryDirectory() as work, redirect_stdout(io.StringIO()):
            local = Path(work).resolve()
            self.assertFalse(local.is_relative_to(game))
            stats = audit(pak, local)
            self.assertEqual(stats["rows_per_language"], 40544)
            self.assertEqual(stats["blank_in_all"], 12788)
            copied = local / "user" / game_text.CONFIG
            if original is not None:
                copied.parent.mkdir(parents=True)
                copied.write_bytes(original)
            with (
                patch.object(game_text, "config_path", return_value=copied),
                patch.object(game_text, "closed_game"),
            ):
                for code, (_, culture) in PROFILES.items():
                    self.assertEqual(stats["languages"][code]["system_menu_nonempty"], 120)
                    self.assertEqual(stats["languages"][code]["font_references"], 2)
                    before = game_text.file_data(copied)
                    game_text.execute(local, game, "preview", code)
                    self.assertEqual(game_text.file_data(copied), before)
                    game_text.execute(local, game, "set", code)
                    self.assertEqual(Settings.read(copied.read_bytes()).language, culture)
                game_text.execute(local, game, "restore", None)
            self.assertEqual(game_text.file_data(copied), original)
            self.assertEqual(game_text.file_data(live), original)

    def test_private_packages_and_disposable_installation(self):
        game = locate(LOCAL)
        pak = steam_source(game, full_hash=True)
        original = read_export(pak, EXPORTS["common_action_flow"])
        reference = members(original)
        with tempfile.TemporaryDirectory() as folder:
            scratch = Path(folder).resolve()
            self.assertFalse(scratch.is_relative_to(game))
            for kind, member_name, changes, routes in (
                ("gbc", GUARD, 26, EXPERIMENT),
                ("load-check", STAND, 3, STOCK),
            ):
                with self.subTest(kind=kind):
                    config = scratch / kind / "toolkit"
                    exe = REPAK.path(config)
                    exe.parent.mkdir(parents=True)
                    shutil.copyfile(REPAK.checked(LOCAL), exe)
                    fake = scratch / kind / "Test Steam 安装"
                    (fake / PAKS).mkdir(parents=True)
                    candidate, report = gbc.inspect(pak, load_check=kind == "load-check")
                    self.assertEqual(report["member"], member_name)
                    path = gbc.build(config, candidate, kind)
                    gbc.install(config, fake, path, kind)
                    target = gbc.destination(fake, kind)
                    self.assertEqual(digest(target), gbc.PACKAGES_BY_KIND[kind].sha256)
                    body = subprocess.check_output(
                        [REPAK.checked(config), "get", target, gbc.ENTRY],
                        timeout=30,
                    )
                    self.assertEqual(sha(body), gbc.PACKAGES_BY_KIND[kind].binder)
                    self.assertEqual(members(body), reference)
                    changed = [
                        key
                        for key, info in reference.items()
                        if info.read(original) != info.read(body)
                    ]
                    self.assertEqual(changed, [member_name])
                    self.assertEqual(
                        sum(a != b for a, b in zip(original, body, strict=True)), changes
                    )
                    self.assertEqual(Graph(reference[GUARD].read(body)).guard_routes(), routes)
                    gbc.remove(config, fake)
                    self.assertFalse((config / gbc.RECEIPT).exists())
                    self.assertEqual(list((fake / PAKS).iterdir()), [])
