"""Opt-in verification using a local Steam install. Never deploys to the actual game."""

import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from jfcp import gbc
from jfcp.combat import EXPORTS, members, read_export, sha, steam_source
from jfcp.files import LOCAL, digest
from jfcp.game import PAKS, locate
from jfcp.guard_flow import EXPERIMENT, GUARD, STOCK, Graph
from jfcp.load_check import STAND
from jfcp.toolchain import REPAK


class SteamCheck(unittest.TestCase):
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
