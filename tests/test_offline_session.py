"""Only synthetic archives and a disposable game directory. No UI, Steam or network."""

import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

from jfcp import deployment, offline, offline_session as session
from jfcp.files import digest, read_json, save_json
from jfcp.game import PAKS


class OfflineSessionTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        self.local, self.game = root / "tool", root / "game"
        self.local.mkdir()
        self.paks = self.game / PAKS
        self.paks.mkdir(parents=True)
        self.side = self.paks / session.SOURCE
        self.side.write_bytes(b"test companion")
        path = self.local / "generated.pak"
        path.write_bytes(b"synthetic session")
        self.built = offline.Build(path, digest(path), offline.Options())
        self.enterContext(patch.object(session, "SOURCE_HASH", digest(self.side)))
        self.enterContext(patch.object(deployment, "closed_game"))
        self.receipt = self.local / session.RECEIPT
        self.directory = session.folder(self.game)

    def deploy(self):
        session.publish(self.local, self.game, self.built)

    def restore(self):
        return session.restore(self.local, self.game)

    def test_atomic_publish_round_trip_and_legacy_isolation(self):
        self.deploy()
        self.assertEqual(digest(self.directory / session.PAK), self.built.checksum)
        self.assertEqual(digest(self.directory / session.COMPANION), digest(self.side))
        with self.assertRaises(ValueError):
            self.deploy()
        with self.assertRaises(ValueError):
            session.launch.check_isolated(self.local, self.game, None)
        self.assertTrue(self.restore())
        self.assertFalse(self.restore())
        self.assertFalse(self.directory.parent.exists())
        self.assertFalse(self.receipt.exists())
        self.assertEqual(self.side.read_bytes(), b"test companion")

    def test_unowned_directory_and_extra_files_are_preserved(self):
        self.directory.mkdir(parents=True)
        with self.assertRaises(ValueError):
            self.deploy()
        self.directory.rmdir()
        self.deploy()
        foreign = self.directory / "unrelated.ini"
        foreign.write_text("keep")
        with self.assertRaises(ValueError):
            self.restore()
        self.assertEqual(foreign.read_text(), "keep")
        self.assertTrue((self.directory / session.PAK).is_file())
        foreign.unlink()
        self.restore()
        self.assertTrue(self.directory.parent.exists())

    def test_edited_companion_or_archive_never_deletes_either(self):
        self.deploy()
        for name in (session.PAK, session.COMPANION):
            path = self.directory / name
            content = path.read_bytes()
            path.write_bytes(b"changed")
            with self.assertRaises(ValueError):
                self.restore()
            self.assertEqual(len(list(self.directory.iterdir())), 2)
            path.write_bytes(content)
        self.assertTrue(self.restore())

    def test_partial_cleanup_keeps_preexisting_intro_and_all_neighbor_files(self):
        self.built = offline.Build(
            self.built.path, self.built.checksum, offline.Options(short=True)
        )
        with (
            patch.object(session.intro, "status", return_value="short"),
            patch.object(session.intro, "update") as update,
        ):
            self.deploy()
            (self.directory / session.PAK).unlink()
            other = self.directory.parent / "personal.txt"
            other.write_text("keep")
            self.restore()
            self.assertEqual(other.read_text(), "keep")
            update.assert_not_called()

    def test_reject_mismatched_source_and_hash_before_publication(self):
        self.side.write_bytes(b"unknown")
        with self.assertRaises(ValueError):
            self.deploy()
        self.side.write_bytes(b"test companion")
        self.built.path.write_bytes(b"changed after generation")
        with self.assertRaises(ValueError):
            self.deploy()
        self.assertFalse(self.directory.exists())
        self.assertFalse(self.receipt.exists())

    def test_record_is_exclusive_and_tied_to_installation(self):
        self.deploy()
        record = read_json(self.receipt)
        with self.assertRaises(FileExistsError):
            session.reserve(self.local, record)
        save_json(self.receipt, {**record, "game": "different"})
        with self.assertRaises(ValueError):
            self.restore()
        self.assertTrue(self.directory.is_dir())
        save_json(self.receipt, record)
        self.restore()

    def test_launch_failure_restores_everything_and_backs_up_first(self):
        options = offline.Options(short=True)
        built = offline.Build(self.built.path, self.built.checksum, options)
        calls = []

        def capture(local, game):
            self.assertFalse(self.directory.exists())
            calls.append("backup")

        def start():
            self.assertTrue((self.directory / session.PAK).is_file())
            calls.append("launch")
            raise OSError("fixture")

        with (
            patch.object(offline, "build", return_value=built),
            patch.object(session.save_copy, "capture", side_effect=capture),
            patch.object(session.launch, "start_steam", side_effect=start),
            patch.object(session.intro, "status", return_value="original"),
            patch.object(session.intro, "update", side_effect=lambda g, a: calls.append(a)),
        ):
            runner = session.Session(self.local, self.game)
            with self.assertRaises(OSError):
                runner.start(options)
            self.assertEqual(calls, ["backup", "short", "launch", "restore"])
            self.assertFalse(self.directory.exists())
            self.assertFalse(self.receipt.exists())

    def test_wait_survives_bootstrap_handoff_and_times_out_without_game(self):
        states = iter([False, True, True, False, True, True, False, False])
        delays = []
        session.wait_until_exit(lambda: next(states), delays.append)
        self.assertEqual(delays, [1, 2, 5, 2, 5])
        with self.assertRaises(ValueError):
            session.wait_until_exit(lambda: False, delays.append, timeout=2)

    def test_active_and_completed_session_have_distinct_states(self):
        runner = session.Session(self.local, self.game)

        def simulated_wait(active):
            self.assertEqual(runner.status()["state"], "starting")
            self.assertTrue(active())
            self.assertEqual(runner.status()["state"], "active")
            self.assertTrue(self.receipt.exists())

        with (
            patch.object(offline, "build", return_value=self.built),
            patch.object(session.save_copy, "capture"),
            patch.object(session.launch, "start_steam"),
            patch.object(deployment, "running", return_value=True),
            patch.object(session, "wait_until_exit", side_effect=simulated_wait),
        ):
            runner.start(self.built.options, background=True)
            runner.worker.join(timeout=3)
            self.assertEqual(runner.status()["state"], "finished")
        self.assertFalse(self.receipt.exists())

    def test_invalid_or_online_options_are_rejected(self):
        for route, body in (
            ("online", {}),
            ("stock", {}),
            ("offline", {"guard": 1}),
            ("home", {"text": "xx"}),
            ("missions", {"file": "other.pak"}),
            ("home", {"short": "yes"}),
            ("offline", {"pose": True}),
        ):
            with self.assertRaises(ValueError):
                offline.Options.from_request(route, body)
        with self.assertRaises(ValueError):
            offline.Options(guard=True, pose=True)
        with self.assertRaises(ValueError):
            offline.plan_text("zh-CN", offline.Options(text="ja"))
        self.assertEqual(offline.plan_text("en", offline.Options(text="ja")), "ja")
        self.assertIsNone(offline.plan_text("zh-CN", offline.Options(text="zh-CN")))
        with self.assertRaises(ValueError):
            offline.payloads(Path("none"), "en", offline.Options(start="original"))

    def test_second_launcher_cannot_restore_while_first_waits_for_steam(self):
        first = session.Session(self.local, self.game)
        second = session.Session(self.local, self.game)
        hold = threading.Event()
        with (
            patch.object(offline, "build", return_value=self.built),
            patch.object(session.save_copy, "capture"),
            patch.object(session.launch, "start_steam"),
            patch.object(session, "wait_until_exit", side_effect=lambda active: hold.wait(4)),
        ):
            first.start(self.built.options, background=True)
            try:
                self.assertEqual(second.status()["state"], "active")
                with self.assertRaises(BlockingIOError):
                    self.restore()
                with self.assertRaises(BlockingIOError):
                    second.start(self.built.options)
                self.assertTrue(self.receipt.exists())
                self.assertTrue((self.directory / session.PAK).is_file())
            finally:
                hold.set()
                first.worker.join(timeout=3)
            self.assertEqual(first.status()["state"], "finished")
            self.assertEqual(second.status()["state"], "idle")
            self.assertFalse(self.receipt.exists())

    def test_prepare_failure_does_not_steal_an_older_receipt_or_hold_the_lock(self):
        self.deploy()
        runner = session.Session(self.local, self.game)
        with self.assertRaises(ValueError):
            runner.start(self.built.options)
        self.assertFalse(session.occupied(self.local))
        self.assertEqual(runner.status()["state"], "recover")
        self.assertTrue(self.restore())

    def test_interrupted_intro_never_becomes_a_short_session(self):
        self.built = offline.Build(
            self.built.path, self.built.checksum, offline.Options(short=True)
        )
        with patch.object(session.intro, "status", return_value="interrupted"):
            with self.assertRaises(ValueError):
                self.deploy()
        self.assertFalse(self.receipt.exists())
        self.assertFalse(self.directory.exists())

    def test_timeout_leaves_no_pair_and_reports_the_error_to_the_browser(self):
        runner = session.Session(self.local, self.game)
        with (
            patch.object(offline, "build", return_value=self.built),
            patch.object(session.save_copy, "capture"),
            patch.object(session.launch, "start_steam"),
            patch.object(session, "wait_until_exit", side_effect=ValueError("timeout")),
        ):
            runner.start(self.built.options, background=True)
            runner.worker.join(timeout=3)
        self.assertEqual(runner.status(), {"state": "failed", "error": "timeout"})
        self.assertFalse(self.receipt.exists())
        self.assertFalse(self.directory.exists())
