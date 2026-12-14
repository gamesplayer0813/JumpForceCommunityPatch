"""Run Windows entry points against a fake module. Never start a game or browser."""

import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from jfcp.files import ROOT


@unittest.skipUnless(os.name == "nt", "Windows batch file checks")
class Shortcuts(unittest.TestCase):
    def test_menu_and_offline_shortcut_use_separate_commands(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "JFCP 測試"
            path.mkdir()
            (path / "jfcp.py").write_text(
                "import json, pathlib, sys\n"
                "pathlib.Path('arguments.json').write_text(json.dumps(sys.argv[1:]))\n",
                encoding="utf-8",
            )
            for name, expected in (
                ("Launch-JFCP.cmd", ["menu", "play"]),
                ("Play-GBC.cmd", ["offline", "play", "--start", "offline", "--guard"]),
                ("Check-GBC.cmd", ["battle", "check"]),
                (
                    "Arm-GBC.cmd",
                    [
                        "battle",
                        "run",
                        "--variant",
                        "B",
                        "--case",
                        "pressure",
                        "--wait-for-lock",
                        "--timeout",
                        "420",
                    ],
                ),
            ):
                with self.subTest(name=name):
                    shutil.copyfile(ROOT / name, path / name)
                    subprocess.run(
                        [os.environ["COMSPEC"], "/d", "/c", name],
                        cwd=path,
                        stdin=subprocess.DEVNULL,
                        capture_output=True,
                        timeout=15,
                        check=True,
                    )
                    result = path / "arguments.json"
                    self.assertEqual(json.loads(result.read_text("utf-8")), expected)
                    result.unlink()
