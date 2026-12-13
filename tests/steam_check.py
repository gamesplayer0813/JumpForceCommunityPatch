"""Opt-in verification using a local Steam install. Never deploys to the actual game."""

import io
import shutil
import subprocess
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from jfcp import deployment, game_text, gbc, gbc_actors, menu, menu_data, menu_lua
from jfcp.avatar_catalog import Catalog
from jfcp.combat import EXPORTS, members, read_export, sha, steam_source
from jfcp.files import LOCAL, digest
from jfcp.game import PAKS, locate
from jfcp.guard_flow import EXPERIMENT, GUARD, STOCK, Graph
from jfcp.load_check import STAND
from jfcp.text_ini import Settings
from jfcp.text_lookup import TextLookup, folded, read_group
from jfcp.text_tables import GROUPS, PROFILES, RECORDS, audit, read_language
from jfcp.toolchain import REPAK
from test_menu import exercise


class SteamCheck(unittest.TestCase):
    def test_character_guard_references(self):
        report = gbc_actors.inspect(steam_source(locate(LOCAL), full_hash=False))
        self.assertEqual((report["records"], report["actor_ids"]), (104, 63))
        self.assertEqual(report["members"], report["parsed"] + len(report["unclassified"]))
        names = {row["owner"] for row in report["findings"] if row["guard_hit_name"]}
        self.assertTrue({"chr1960", "chr1970"} <= names)
        self.assertEqual(len(report["attack_ids_without_indexed_flow"]), 10)

    def test_menu_and_dialogue_lookup_without_logging_game_text(self):
        pak = steam_source(locate(LOCAL), full_hash=False)
        lookup = TextLookup(pak)
        for group in GROUPS:
            with self.subTest(group=group):
                rows = read_group(pak, "ja", group)
                candidates = [folded(text) for text in rows.values() if text.strip()]
                phrase = max((s for s in candidates if s.isprintable() and len(s) <= 96), key=len)
                result = lookup.search(group, phrase)
                self.assertTrue(
                    any(folded(row["text"]["ja"]) == phrase for row in result["matches"])
                )
                self.assertTrue(
                    all(row["text"].keys() == PROFILES.keys() for row in result["matches"])
                )

    def test_local_avatar_catalog(self):
        catalog = Catalog(steam_source(locate(LOCAL), full_hash=False))
        self.assertEqual(len(catalog.rules), 51423)
        expected = {"move": 134, "ultimate": 22, "modifier": 43, "jskill": 270}
        for code in PROFILES:
            lookup = catalog.localized(code)
            for group, size in expected.items():
                self.assertEqual(len(lookup[group]), size)
                self.assertTrue(all(name for _, name in lookup[group]))
        catalog.validate("moves", {"move1": 0, "ultimate": 3})
        catalog.validate("looks", {"top": 8001, "bottom": 9001})
        with self.assertRaises(ValueError):
            catalog.validate("looks", {"top": 8017, "bottom": 9000})

    def test_steam_shortcuts_with_no_game_or_network(self):
        pak = steam_source(locate(LOCAL), full_hash=False)
        original, scripts, report = menu.inspect(pak)
        payloads = menu.candidate(pak, original, scripts, report)
        expected = {
            "offline": "offline",
            "online": "login,ok,online",
            "missions": "mission",
            "shop": "shop",
            "upgrade": "upgrade",
            "viewer": "viewer",
            "story": "",
            "avatar": "94/95/96",
        }
        with tempfile.TemporaryDirectory(dir=LOCAL) as temp:
            local = Path(temp)
            exe = REPAK.path(local)
            exe.parent.mkdir(parents=True)
            shutil.copyfile(REPAK.checked(LOCAL), exe)
            for route, event in expected.items():
                with self.subTest(route=route):
                    data = menu_lua.patch_scripts(original, scripts, route)
                    payloads[menu.entry(menu.SCRIPT)] = data
                    built = menu.build(local, payloads, route)
                    self.assertEqual(digest(built), menu.PACKAGES[route].sha256)
                    directory = members(data)
                    code = [
                        directory[name].read(data)
                        for name in (
                            "0000_System.lua",
                            "1000_ProxyApiWrapper.lua",
                            "1006_Network.lua",
                            "2000_LuaApi.lua",
                            menu_lua.DESK,
                        )
                    ]
                    lua = menu_lua.runtime()
                    run = lua.execute(
                        Path(__file__).with_name("menu_harness.lua").read_bytes(), *code
                    )
                    result = run(lua.table(), True, 200, False, 19).decode()
                    sequence = ["registered", event]
                    sequence.append("80/81/82/83")
                    self.assertEqual(result, ",".join(filter(None, sequence)))

    def test_menu_package_original_callbacks_and_private_rollback(self):
        from jfcp.combat import Export

        pak = steam_source(locate(LOCAL), full_hash=True)
        original, scripts, report = menu.inspect(pak)
        payloads = menu.candidate(pak, original, scripts, report)
        self.assertEqual(len(payloads), 5)
        with tempfile.TemporaryDirectory(dir=LOCAL) as temp:
            local = Path(temp) / "toolkit"
            exe = REPAK.path(local)
            exe.parent.mkdir(parents=True)
            shutil.copyfile(REPAK.checked(LOCAL), exe)
            fake = Path(temp) / "模擬 Steam インストール"
            (fake / PAKS).mkdir(parents=True)
            built = menu.build(local, payloads)
            self.assertEqual(menu.build(local, payloads), built)
            deployment.install(local, fake, built, "home", menu.PACKAGE, menu.RECEIPT)
            target = deployment.destination(fake, menu.PACKAGE)
            self.assertEqual(digest(target), menu.PACKAGE.sha256)
            for path, data in payloads.items():
                self.assertEqual(
                    subprocess.check_output([exe, "get", target, path], timeout=30), data
                )

            updated = payloads[menu.entry(menu.SCRIPT)]
            before, after = members(original), members(updated)
            changed = {k for k, v in before.items() if v.read(original) != after[k].read(updated)}
            self.assertEqual(changed, {menu_lua.DESK, menu_lua.UNUSED})
            # Only load these exact digest-pinned chunks inside the fixture environment.
            code = [
                after[name].read(updated)
                for name in (
                    "0000_System.lua",
                    "1000_ProxyApiWrapper.lua",
                    "1006_Network.lua",
                    "2000_LuaApi.lua",
                    menu_lua.DESK,
                )
            ]
            exercise(self, menu_lua.runtime(), code)
            for code, (tag, _) in PROFILES.items():
                old = read_export(pak, Export(*RECORDS[tag]["lobbytext"]))
                new = payloads[menu.entry("lobbytext_" + tag)]
                directory = members(new)
                for name, entry in members(old).items():
                    expected = menu_data.messages(entry.read(old), tag)
                    if name == menu_data.SHEET:
                        expected.update(enumerate(menu.labels(code), menu_data.FIRST_ID))
                    self.assertEqual(menu_data.messages(directory[name].read(new), tag), expected)
                self.assertEqual(report["languages"][code]["preserved"], 6843)

            with self.assertRaises(ValueError):
                gbc.remove(local, fake)
            deployment.remove(local, fake, menu.PACKAGES, menu.RECEIPT)
            self.assertFalse((local / menu.RECEIPT).exists())
            self.assertEqual(list((fake / PAKS).iterdir()), [])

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
                    survey = report["attack_coverage"]
                    self.assertEqual(survey["character_tables"]["rows"], 5944)
                    self.assertEqual(len(survey["character_tables"]["exceptions"]), 15)
                    self.assertEqual(len(survey["shared_table"]["exceptions"]), 47)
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
