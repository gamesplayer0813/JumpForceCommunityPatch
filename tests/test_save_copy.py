import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from jfcp import save_copy
from jfcp.combat import sha
from jfcp.game import APP_ID, REFERENCE_BUILD


class CopyTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        self.local = root / ".local"
        self.local.mkdir()
        self.game = root / "library/steamapps/common/JUMP FORCE"
        self.game.mkdir(parents=True)
        self.manifest = self.game.parent.parent / f"appmanifest_{APP_ID}.acf"
        self.manifest.write_text(
            f'"appid" "{APP_ID}"\n"buildid" "{REFERENCE_BUILD}"\n'
            '"installdir" "JUMP FORCE"\n"LastOwner" "76561197960265729"\n',
            encoding="utf-8",
        )
        self.steam = root / "test"
        self.source = self.steam / "userdata/1" / APP_ID / "remote" / save_copy.SAVE
        self.source.parent.mkdir(parents=True)
        self.source.write_bytes(b"first synthetic save")
        self.enterContext(patch.object(save_copy, "steam_libraries", return_value=[self.steam]))
        self.pause = self.enterContext(patch.object(save_copy.time, "sleep"))

    def backup(self):
        return save_copy.capture(self.local, self.game)

    def test_versions_do_not_overwrite_and_identical_retries_are_deduplicated(self):
        original = self.source.read_bytes()
        first = self.backup()
        self.assertEqual(first["sha256"], sha(original))
        self.assertNotIn("76561197960265729", str(first))
        self.assertNotIn(str(self.steam), str(first))
        self.assertEqual(first, self.backup())
        destination = self.local / save_copy.FOLDER
        self.assertEqual(len(list(destination.iterdir())), 1)
        self.source.write_bytes(b"updated synthetic save")
        later = self.backup()
        self.assertNotEqual(later["sha256"], first["sha256"])
        self.assertEqual(len(list(destination.iterdir())), 2)
        self.assertEqual((destination / first["sha256"] / save_copy.SAVE).read_bytes(), original)
        self.assertEqual(self.source.read_bytes(), b"updated synthetic save")

    def test_aborts_during_save_and_never_reads_a_different_account(self):
        self.pause.side_effect = lambda _: self.source.write_bytes(b"different last save")
        with self.assertRaises(ValueError):
            self.backup()
        self.assertFalse((self.local / save_copy.FOLDER).exists())
        self.manifest.write_text(
            self.manifest.read_text().replace("76561197960265729", "76561197960265730")
        )
        with self.assertRaises(ValueError):
            self.backup()
        self.assertFalse((self.local / save_copy.FOLDER).exists())

    def test_empty_or_corrupt_copies_are_not_reused(self):
        record = self.backup()
        snapshot = self.local / save_copy.FOLDER / record["sha256"] / save_copy.SAVE
        snapshot.write_bytes(b"manually edited")
        with self.assertRaises(ValueError):
            self.backup()
        self.assertEqual(snapshot.read_bytes(), b"manually edited")
        self.source.write_bytes(b"")
        with self.assertRaises(ValueError):
            self.backup()

    def test_publish_failure_does_not_leave_a_partial_backup(self):
        original = self.source.read_bytes()
        with patch.object(Path, "rename", side_effect=PermissionError) as blocked:
            with self.assertRaises(ValueError):
                self.backup()
            self.assertEqual(blocked.call_count, 3)
        self.assertFalse(list((self.local / save_copy.FOLDER).iterdir()))
        self.assertEqual(self.source.read_bytes(), original)

    def test_temporary_sharing_lock_is_retried(self):
        stage = self.local / "stage"
        stage.mkdir()
        target = self.local / "published"
        rename = Path.rename
        attempts = []

        def retry(src, dst):
            attempts.append(src)
            if len(attempts) == 1:
                raise PermissionError
            return rename(src, dst)

        with patch.object(Path, "rename", autospec=True, side_effect=retry) as send:
            save_copy.publish(stage, target)
            self.assertEqual(send.call_count, 2)
        self.assertTrue(target.is_dir())

    def test_ambiguous_owner_and_wrong_build_are_rejected(self):
        content = self.manifest.read_text()
        for bad in (
            content.replace(REFERENCE_BUILD, "000"),
            content.replace("LastOwner", "not-owner"),
            content + '"LastOwner" "76561197960265729"',
        ):
            self.manifest.write_text(bad)
            with self.assertRaises(ValueError):
                self.backup()
