import codecs
import io
import struct
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from jfcp import game_text as gt
from jfcp.files import read_json
from jfcp.text_ini import Settings
from jfcp.text_tables import GROUPS, PROFILES, RECORDS, stxt_rows, summarize


class TextSettingsTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.local = self.root / "workspace"
        self.path = self.root / "GameUserSettings.ini"
        self.receipt = self.local / "game-text/restore.json"
        self.enterContext(redirect_stdout(io.StringIO()))

    def select(self, code):
        gt.update(self.path, self.local, code)

    def test_steam_selected_language_is_not_the_stale_mount_value(self):
        game = self.root / "common/JUMP FORCE"
        game.mkdir(parents=True)
        manifest = self.root / "appmanifest_816020.acf"
        manifest.write_text(
            '"UserConfig" { "language" "tchinese" }\n"MountedConfig" { "language" "schinese" }',
            encoding="utf-8",
        )
        self.assertEqual(gt.steam_languages(game), ("tchinese", "schinese"))
        with patch.object(gt, "config_path", return_value=self.path):
            self.assertEqual(gt.preferences(game), ("tchinese", None))
        manifest.write_text('"MountedConfig" { "language" "english" }', encoding="utf-8")
        self.assertEqual(gt.steam_languages(game), (None, "english"))

    def test_steam_writes_original_bytes_back_at_exit(self):
        self.path.write_bytes(b"\r\n")
        self.select("ja")
        self.path.write_bytes(b"\r\n")
        with patch.object(gt, "write_if_unchanged") as write:
            self.select(None)
            write.assert_not_called()
        self.assertFalse(self.receipt.exists())
        self.assertEqual(self.path.read_bytes(), b"\r\n")

    def test_fresh_preference_after_game_regenerates_previous_file(self):
        self.path.write_bytes(b"\r\n")
        self.select("ja")
        self.path.write_bytes(b"\r\n")
        self.select("zh-TW")
        self.assertIn(b"zh-Hant", self.path.read_bytes())
        self.select(None)
        self.assertEqual(self.path.read_bytes(), b"\r\n")

    def test_all_locales_chain_restore_preserves_original_file(self):
        body = (
            "; 日本語 中文\n[Internationalization]\n  Language = fr  ; chosen\n"
            "Locale=fr-CA\n[Internationalization.AssetGroupCultures]\n+Audio=ja\n"
            "[Audio]\nLanguage=unrelated\nVolume=0.45"
        )
        for bom, codec in (
            (b"", "utf-8"),
            (codecs.BOM_UTF8, "utf-8"),
            (codecs.BOM_UTF16_LE, "utf-16-le"),
            (codecs.BOM_UTF16_BE, "utf-16-be"),
        ):
            original = bom + body.encode(codec)
            self.path.write_bytes(original)
            for code, (_, culture) in PROFILES.items():
                self.select(code)
                expected = body.replace("Language = fr ", "Language = " + culture + " ")
                self.assertEqual(self.path.read_bytes(), bom + expected.encode(codec))
                self.assertEqual(read_json(self.receipt)["code"], code)
            self.select(None)
            self.assertEqual(self.path.read_bytes(), original)
            self.assertFalse(self.receipt.exists())

    def test_noop_and_preview_have_no_side_effect(self):
        original = b"[Internationalization]\r\nLanguage=ja\r\n"
        self.path.write_bytes(original)
        gt.update(self.path, self.local, "en", preview=True)
        self.select("ja")
        self.assertEqual(self.path.read_bytes(), original)
        self.assertFalse(self.local.exists())

    def test_created_settings_removed_only_when_unmodified(self):
        self.select("ja")
        self.assertEqual(Settings.read(self.path.read_bytes()).language, "ja")
        self.select(None)
        self.assertFalse(self.path.exists())
        self.select("en")
        self.path.write_bytes(self.path.read_bytes() + b"[Video]\r\nMode=2\r\n")
        self.select(None)
        self.assertEqual(self.path.read_bytes(), b"[Video]\r\nMode=2\r\n")

    def test_conflicting_language_preserves_user_setting_and_backup(self):
        self.path.write_bytes(b"[Internationalization]\r\nLanguage=fr\r\n")
        self.select("zh-CN")
        user = b"[Internationalization]\nLanguage=it\n"
        self.path.write_bytes(user)
        for code in ("ja", None):
            with self.assertRaisesRegex(ValueError, "elsewhere"):
                self.select(code)
        self.assertEqual(self.path.read_bytes(), user)
        self.assertTrue(self.receipt.is_file())

    def test_keep_unrelated_changes_across_multiple_switches(self):
        self.path.write_bytes(b"[Internationalization]\nLanguage=de\n[Audio]\nLevel=3\n")
        self.select("en")
        self.path.write_bytes(self.path.read_bytes().replace(b"Level=3", b"Level=8"))
        self.select("ja")
        self.select(None)
        self.assertEqual(
            self.path.read_bytes(), b"[Internationalization]\nLanguage=de\n[Audio]\nLevel=8\n"
        )

    def test_newlines_empty_files_and_no_final_newline(self):
        for before in (
            b"",
            b"\r\n",
            b"[System]\nMode=2",
            b"[Internationalization]",
            b"[Internationalization]\r\nLocale=ja\r\n",
            b"[Audio]\nLanguage=ko",
        ):
            self.path.write_bytes(before)
            self.select("zh-TW")
            self.assertEqual(Settings.read(self.path.read_bytes()).language, "zh-Hant")
            self.select(None)
            self.assertEqual(before, self.path.read_bytes())

    def test_ambiguous_files_are_rejected(self):
        for content in (
            b"\0",
            b"\xff",
            b"[Internationalization]\nLanguage=ja\nlanguage=fr",
            b"[Internationalization]\n[Internationalization]\n",
            b"[Internationalization]\n+Language=it\n",
        ):
            self.path.write_bytes(content)
            with self.assertRaises(ValueError):
                self.select("en")
            self.assertEqual(self.path.read_bytes(), content)
            self.assertFalse(self.receipt.exists())

    def test_write_failure_and_subsequent_edits(self):
        before = b"[Video]\nSetting=1\n"
        self.path.write_bytes(before)
        with (
            patch("jfcp.game_text.write_if_unchanged", side_effect=OSError("simulated")),
            self.assertRaises(OSError),
        ):
            self.select("ja")
        self.assertFalse(self.receipt.exists())
        with self.assertRaises(ValueError):
            gt.write_if_unchanged(self.path, b"outdated", b"wrong")
        self.assertEqual(self.path.read_bytes(), before)

    def test_invalid_locale_and_running_game_block_writes(self):
        with (
            patch.object(gt, "closed_game", side_effect=ValueError("running")),
            patch.object(gt, "update") as change,
        ):
            for action, code in (
                ("set", "unknown"),
                ("set", None),
                ("set", "ja"),
                ("restore", None),
                ("status", "en"),
            ):
                with self.assertRaises(ValueError):
                    gt.execute(self.local, self.root, action, code)
            change.assert_not_called()


class TextTableTests(unittest.TestCase):
    def test_directory_matches_the_four_expected_groups(self):
        self.assertEqual(set(RECORDS), {tag for tag, _ in PROFILES.values()})
        for profile in RECORDS.values():
            self.assertEqual(set(profile), set(GROUPS))
            for offset, compressed, size, checksum in profile.values():
                self.assertGreater(size, compressed)
                self.assertLess(offset + compressed, 2532409095)
                self.assertRegex(checksum, r"^[a-f0-9]{64}$")

    def test_synthetic_ids_are_matched_by_key(self):
        head = struct.pack("<8s6I", b"STXTJALL", 2, 32, 8, 2, 1200, 0)
        data = head + struct.pack("<4I", 7, 48, 19, 52) + b"A\0\0\0\0\0"
        self.assertEqual(stxt_rows(data, "JA"), {7: True, 19: False})
        for bad in (
            data[:-3],
            data[:16],
            head + struct.pack("<4I", 7, 48, 7, 48) + b"a\0\0\0",
            data.replace(b"JA", b"EN"),
        ):
            with self.assertRaises(ValueError):
                stxt_rows(bad, "JA")
        key = ("systemtext", "E-SystemMenu.stx", 7)
        result = summarize({"ja": {key: True}, "en": {key: False}})
        self.assertEqual(result["languages"]["en"]["empty_where_other_has_text"], 1)
        with self.assertRaises(ValueError):
            summarize({"ja": {key: True}, "en": {}})
