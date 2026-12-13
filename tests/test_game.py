import io
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from jfcp import game
from jfcp.files import ROOT, read_json, save_json, slug
from jfcp.platforms import supported


def dummy_game(root):
    root.mkdir(parents=True)
    manifest = root.parent.parent / "appmanifest_816020.acf"
    manifest.write_text(
        '"AppState"\n{\n"appid" "816020"\n"installdir" "JUMP FORCE"\n"buildid" "8523149"\n}',
        encoding="utf-8",
    )
    program = root / game.SHIPPING
    program.parent.mkdir(parents=True)
    program.write_bytes(b"fixture")
    (root / "JUMP_FORCE.exe").write_bytes(b"launcher")
    folder = root / game.PAKS
    folder.mkdir(parents=True)
    for name in game.PACKAGES:
        pak = folder / name
        pak.write_bytes(b"fake" + game.V4_FOOTER.pack(1, 0x5A6F12E1, 4, 0, 4, bytes(20)))
        pak.with_suffix(".sig").write_bytes(b"fixture")


class GameTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name).resolve()
        self.game = self.base / "steamapps/common/JUMP FORCE"
        self.local = self.base / "work/.local"
        self.pak = self.game / game.PAKS / sorted(game.PACKAGES)[0]
        self.manifest = self.base / "steamapps/appmanifest_816020.acf"
        dummy_game(self.game)

    def test_auto_discovery_and_explicit_override(self):
        with patch.object(game, "steam_libraries", return_value=[self.base, self.base]):
            self.assertEqual(game.locate(self.local), self.game)
        save_json(self.local / "config.json", {"game": str(self.base / "old")})
        with self.assertRaises(ValueError):
            game.locate(self.local)
        self.assertEqual(game.locate(self.local, self.game), self.game)

    def test_cli_with_unicode_checkout_and_redirected_output(self):
        checkout = self.base / "项目 test"
        shutil.copytree(
            ROOT / "jfcp", checkout / "jfcp", ignore=shutil.ignore_patterns("__pycache__")
        )
        save_json(checkout / ".local/config.json", {"game": str(self.game)})
        env = os.environ.copy()
        env["JFCP_LANG"] = "en"
        if os.name == "nt":
            env["PYTHONIOENCODING"] = "cp1252"
        for command in ("snapshot", "verify"):
            result = subprocess.run(
                [sys.executable, "-m", "jfcp", command],
                cwd=checkout,
                env=env,
                capture_output=True,
                encoding="utf-8",
                timeout=30,
            )
            if not supported():
                self.assertEqual(result.returncode, 1)
                self.assertIn("Windows 11 x64", result.stderr)
                self.assertFalse((checkout / ".local/snapshots").exists())
                continue
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("项目 test" if command == "snapshot" else "Differences: 0", result.stdout)

    def test_library_vdf_with_escaped_backslashes(self):
        steam = self.base / "Steam/steamapps"
        steam.mkdir(parents=True)
        (steam / "libraryfolders.vdf").write_text(r'"path"  "F:\\SteamLibrary"', encoding="utf-8")
        with patch.dict(os.environ, {"PROGRAMFILES(X86)": str(self.base)}):
            self.assertIn(Path(r"F:\SteamLibrary"), list(game.steam_libraries()))

    def test_workspace_must_be_separate(self):
        with self.assertRaises(ValueError):
            game.locate(self.game / ".local", self.game)
        with self.assertRaises(ValueError):
            game.locate(self.base, self.game)

    def test_inspection_and_unknown_build(self):
        self.assertEqual(
            game.inspect_game(self.game),
            {
                "build": "8523149",
                "encrypted": 6,
                "warnings": [],
            },
        )
        self.manifest.unlink()
        self.assertTrue(game.inspect_game(self.game)["warnings"])

    def test_wrong_app(self):
        self.manifest.write_text('"appid" "42"', encoding="utf-8")
        with self.assertRaises(ValueError):
            game.inspect_game(self.game)

    def test_missing_signature(self):
        self.pak.with_suffix(".sig").unlink()
        with self.assertRaisesRegex(ValueError, "signature"):
            game.inspect_game(self.game)

    def test_footer_checks(self):
        for flag, magic, version, start, size in (
            (0, 0, 4, 0, 4),
            (0, 0x5A6F12E1, 8, 0, 4),
            (2, 0x5A6F12E1, 4, 0, 4),
            (1, 0x5A6F12E1, 4, -1, 5),
            (1, 0x5A6F12E1, 4, 0, 0),
            (0, 0x5A6F12E1, 4, 0, 9),
        ):
            with self.subTest(flag=flag, magic=magic, version=version, start=start, size=size):
                footer = game.V4_FOOTER.pack(flag, magic, version, start, size, bytes(20))
                self.pak.write_bytes(b"data" + footer)
                with self.assertRaises(ValueError):
                    game.encrypted_index(self.pak)
        self.pak.write_bytes(b"short")
        with self.assertRaises(ValueError):
            game.encrypted_index(self.pak)

    def test_local_modifications_are_reported(self):
        alternate = self.game / "NoEAC/JUMP_FORCE.noeac.exe"
        alternate.parent.mkdir()
        alternate.write_bytes(b"launcher")
        extra = self.game / game.PAKS / "custom/extra.pak"
        extra.parent.mkdir()
        extra.write_bytes(b"extra")
        warnings = game.inspect_game(self.game)["warnings"]
        self.assertEqual(len(warnings), 2)
        self.assertIn("custom/extra.pak", warnings[0])
        self.assertIn("modified", warnings[1])

    def test_snapshot_is_private_immutable_and_compares_changes(self):
        dest = self.local / "initial.json"
        out = io.StringIO()
        with redirect_stdout(out):
            game.snapshot(self.game, dest)
            self.assertTrue(game.verify(self.game, dest))
            with self.assertRaises(FileExistsError):
                game.snapshot(self.game, dest)
            (self.game / "added").touch()
            self.pak.unlink()
            (self.game / game.SHIPPING).write_bytes(b"different")
            self.manifest.unlink()
            self.assertFalse(game.verify(self.game, dest))
        for message in ("added:", "removed:", "changed:", "Steam build changed"):
            self.assertIn(message, out.getvalue())
        self.assertNotIn(str(self.base), str(read_json(dest)))

    def test_rejects_unsafe_names(self):
        for value in ("", "../../escape", "abs/path", "C:\\bad", "con", "lpt1", ".local", "a" * 49):
            with self.subTest(value=value), self.assertRaises(ValueError):
                slug(value)
        self.assertEqual(slug("gbc-01_a"), "gbc-01_a")
