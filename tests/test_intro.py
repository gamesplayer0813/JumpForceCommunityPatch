import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from jfcp import intro
from jfcp.combat import sha
from jfcp.game import CONTENT


class IntroTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.game = Path(temp.name)
        movies = self.game / CONTENT / "Movies"
        movies.mkdir(parents=True)
        self.movie = movies / intro.VIDEO
        self.backup = movies / intro.BACKUP
        self.other = movies / "EndCredit.mp4"
        self.movie.write_bytes(b"original")
        self.other.write_bytes(b"untouched")
        self.enterContext(patch.object(intro, "RETAIL", sha(b"original")))
        self.enterContext(patch.object(intro, "SHORT", sha(b"black")))
        self.closed = self.enterContext(patch.object(intro.deployment, "closed_game"))
        self.render = self.enterContext(
            patch.object(intro, "render", side_effect=lambda path: path.write_bytes(b"black"))
        )

    def test_reversible_and_idempotent(self):
        for _ in range(2):
            self.assertEqual(intro.update(self.game, "short"), "short")
            self.assertEqual(self.movie.read_bytes(), b"black")
            self.assertEqual(self.backup.read_bytes(), b"original")
        self.render.assert_called_once()
        for _ in range(2):
            self.assertEqual(intro.update(self.game, "restore"), "original")
            self.assertEqual(self.movie.read_bytes(), b"original")
            self.assertFalse(self.backup.exists())
        self.assertEqual(self.other.read_bytes(), b"untouched")

    def test_failed_second_move_restores_original(self):
        place = intro.place

        def fail_once(source, target):
            if source.name == "short.mp4":
                raise OSError("simulated failure")
            place(source, target)

        with patch.object(intro, "place", side_effect=fail_once), self.assertRaises(OSError):
            intro.update(self.game, "short")
        self.assertEqual(intro.status(self.game), "original")
        self.assertFalse(self.backup.exists())

    def test_interrupted_rename_is_recoverable(self):
        self.movie.rename(self.backup)
        self.assertEqual(intro.status(self.game), "interrupted")
        self.assertEqual(intro.update(self.game, "restore"), "original")

    def test_running_game_or_corrupt_render_leaves_original_untouched(self):
        self.closed.side_effect = ValueError("running")
        with self.assertRaises(ValueError):
            intro.update(self.game, "short")
        self.closed.side_effect = None
        self.render.side_effect = lambda path: path.write_bytes(b"unexpected")
        with self.assertRaises(ValueError):
            intro.update(self.game, "short")
        self.assertEqual(intro.status(self.game), "original")

    def test_unknown_replacement_is_never_clobbered(self):
        intro.update(self.game, "short")
        self.movie.write_bytes(b"owner change")
        for mode in ("short", "restore"):
            with self.assertRaises(ValueError):
                intro.update(self.game, mode)
        self.assertEqual(self.movie.read_bytes(), b"owner change")
        self.assertEqual(self.backup.read_bytes(), b"original")
