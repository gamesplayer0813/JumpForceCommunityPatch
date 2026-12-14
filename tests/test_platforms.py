import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from jfcp import platforms
from jfcp.__main__ import execute, parser


class PlatformsTests(unittest.TestCase):
    def matches(self, build, product=1, release="11", cpu="AMD64", system="win32", nt=(10, 0)):
        info = SimpleNamespace(product_type=product, major=nt[0], minor=nt[1], build=build)
        with (
            patch("sys.platform", system),
            patch("sys.getwindowsversion", return_value=info, create=True),
            patch("platform.release", return_value=release),
            patch("platform.machine", return_value=cpu),
            patch.dict(os.environ, {"PROCESSOR_ARCHITEW6432": ""}),
        ):
            return platforms.supported()

    def test_windows_11_workstation_x64_only(self):
        self.assertTrue(self.matches(22000))
        self.assertTrue(self.matches(26300, release="10"))  # CPython 3.11
        self.assertTrue(self.matches(22631, cpu="x86_64"))
        self.assertFalse(self.matches(19045, release="10"))
        self.assertFalse(self.matches(21999))
        self.assertFalse(self.matches(26100, product=3))
        self.assertFalse(self.matches(26100, product=2))
        self.assertFalse(self.matches(26100, cpu="ARM64"))
        self.assertFalse(self.matches(26100, cpu="x86"))
        self.assertFalse(self.matches(26100, system="linux"))
        self.assertFalse(self.matches(26100, system="darwin"))
        self.assertFalse(self.matches(30000, release="12"))
        self.assertFalse(self.matches(30000, nt=(11, 0)))

    def test_unsupported_system_stops_before_writing_locating_or_downloading(self):
        with (
            tempfile.TemporaryDirectory() as folder,
            patch.object(platforms, "supported", return_value=False),
            patch("jfcp.game.locate") as locate,
            patch("urllib.request.urlopen") as fetch,
        ):
            local = Path(folder) / "empty"
            cli = parser()
            for action in (
                "setup",
                "doctor",
                "tools",
                "smoke",
                "probe",
                "survey",
                "pack mod",
                "snapshot",
                "verify",
                "gbc install",
                "gbc remove",
                "gbc build",
                "gbc inspect",
                "battle check",
                "battle run --locked",
                "battle suite",
                "offline play --guard",
                "offline play --start gbc-lab --guard",
                "offline build --start asta-lab --tracking",
                "offline pair --start gbc-lab",
                "offline restore",
                "asta inspect",
                "menu inspect",
                "menu play",
                "menu backup",
                "intro status",
                "intro short",
                "intro restore",
                "menu build --start offline",
                "menu install",
                "menu remove",
                "text audit",
                "text set ja",
                "text restore",
            ):
                with self.subTest(action=action), self.assertRaisesRegex(ValueError, "Windows 11"):
                    execute(cli.parse_args(action.split()), local)
            locate.assert_not_called()
            fetch.assert_not_called()
            self.assertFalse(local.exists())
