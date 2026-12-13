import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from jfcp import gbc
from jfcp.files import digest, read_json, save_json
from jfcp.game import PACKAGES, PAKS, SHIPPING


class DeployTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.local = Path(temp.name) / ".local"
        self.local.mkdir()
        self.game = Path(temp.name) / "JUMP FORCE"
        (self.game / PAKS).mkdir(parents=True)
        self.source = self.local / "test.pak"
        self.source.write_bytes(b"synthetic fixture")
        self.target = gbc.destination(self.game)
        self.receipt = self.local / gbc.RECEIPT
        self.control = self.local / "load-test.pak"
        self.control.write_bytes(b"independent synthetic control")
        packages = {
            key: gbc.Package(gbc.PACKAGES_BY_KIND[key].filename, "unused", digest(path))
            for key, path in (("gbc", self.source), ("load-check", self.control))
        }
        self.enterContext(patch.dict(gbc.PACKAGES_BY_KIND, packages))
        self.enterContext(redirect_stdout(io.StringIO()))

    def test_only_the_test_mod_is_removed(self):
        gbc.install(self.local, self.game, self.source)
        self.assertEqual(digest(self.target), digest(self.source))
        self.assertTrue(self.receipt.exists())
        unrelated = self.target.with_name("owner-notes.txt")
        unrelated.write_text("keep")
        gbc.remove(self.local, self.game)
        self.assertFalse(self.target.exists())
        self.assertFalse(self.receipt.exists())
        self.assertEqual(unrelated.read_text(), "keep")

    def test_signed_steam_install_rejects_unsigned_paks_without_writes(self):
        for item in (
            self.game / SHIPPING,
            (self.game / PAKS / sorted(PACKAGES)[0]).with_suffix(".sig"),
        ):
            item.parent.mkdir(parents=True, exist_ok=True)
            item.write_bytes(b"retail marker")
            with self.assertRaisesRegex(ValueError, "signed"):
                gbc.install(self.local, self.game, self.source)
            self.assertFalse(self.target.parent.exists())
            self.assertFalse(self.receipt.exists())
            item.unlink()

    def test_signed_build_can_still_roll_back_an_older_install(self):
        gbc.install(self.local, self.game, self.source)
        marker = self.game / SHIPPING
        marker.parent.mkdir(parents=True)
        marker.write_bytes(b"retail marker")
        gbc.remove(self.local, self.game)
        self.assertFalse(self.receipt.exists())
        self.assertFalse(self.target.exists())

    def test_preserves_preexisting_directory(self):
        for preexisting in (False, True):
            if preexisting:
                self.target.parent.mkdir()
            gbc.install(self.local, self.game, self.source)
            gbc.remove(self.local, self.game)
            self.assertEqual(self.target.parent.exists(), preexisting)

    def test_extras_and_same_name_files_are_never_overwritten(self):
        self.target.parent.mkdir()
        for path in (self.target, self.target.parent / "other.pak"):
            path.write_bytes(b"owner")
            with self.assertRaises(ValueError):
                gbc.install(self.local, self.game, self.source)
            self.assertFalse(self.receipt.exists())
            self.assertEqual(path.read_bytes(), b"owner")
            path.unlink()

    def test_rollback_refuses_unrecorded_or_edited_package(self):
        with self.assertRaises(ValueError):
            gbc.remove(self.local, self.game)
        gbc.install(self.local, self.game, self.source)
        self.target.write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "altered"):
            gbc.remove(self.local, self.game)
        self.assertTrue(self.receipt.exists())
        self.assertEqual(self.target.read_bytes(), b"changed")

    def test_incomplete_copy_and_receipt_failure_leave_no_package(self):
        for target in ("jfcp.deployment.shutil.copyfileobj", "jfcp.deployment.save_json"):
            with (
                patch(target, side_effect=OSError("simulated I/O failure")),
                self.assertRaises(OSError),
            ):
                gbc.install(self.local, self.game, self.source)
            self.assertFalse(self.target.parent.exists())
            self.assertFalse(self.receipt.exists())

    def test_build_rejects_other_input_even_if_a_tool_is_present(self):
        with self.assertRaisesRegex(ValueError, "Unexpected candidate"):
            gbc.build(self.local, b"not a candidate")

    def test_diagnostic_cannot_coexist_or_impersonate_the_candidate(self):
        with self.assertRaises(ValueError):
            gbc.install(self.local, self.game, self.control)
        gbc.install(self.local, self.game, self.control, "load-check")
        diagnostic = gbc.destination(self.game, "load-check")
        self.assertFalse(self.target.exists())
        self.assertEqual(diagnostic.read_bytes(), self.control.read_bytes())
        with self.assertRaises(ValueError):
            gbc.install(self.local, self.game, self.source)
        gbc.remove(self.local, self.game)
        self.assertFalse(diagnostic.exists())
        self.assertFalse(self.target.parent.exists())

    def test_receipt_cannot_choose_an_arbitrary_filename(self):
        gbc.install(self.local, self.game, self.source)
        record = read_json(self.receipt)
        record["kind"] = "../altered"
        save_json(self.receipt, record)
        with self.assertRaisesRegex(ValueError, "Unknown experiment"):
            gbc.remove(self.local, self.game)
        self.assertTrue(self.target.exists())
