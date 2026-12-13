import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from jfcp import survey
from jfcp.files import read_json


class SurveyTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "exports"
        self.root.mkdir()
        self.report = self.root.parent / "reports/survey.json"

    def test_media_classification_uses_pairs_of_markers(self):
        source = self.root / "sample.uasset"
        for content, expected in (
            (b"FileMediaSource\0file.mp4", "MP4 reference"),
            (b"MediaAssets\0MediaPlayer", "media player marker"),
            (b"MediaAssets\0MediaPlayer\0MediaTexture", "media texture marker"),
            (b"FileMediaSource", "uasset"),
            (b"file.mp4", "uasset"),
        ):
            with self.subTest(content=content):
                source.write_bytes(content)
                self.assertEqual(survey.classify(source), {"kind": expected})

    def test_export_marker_and_extensions_can_cross_blocks(self):
        source = self.root / "fixture.uexp"
        payload = b"abcdeBNDFLL\0private-name.prmdef\0more.frmd\0"
        source.write_bytes(payload)
        source.with_suffix(".uasset").write_bytes(b"fixture")
        with patch.object(survey, "BLOCK", 8), redirect_stdout(io.StringIO()):
            counts = survey.survey(self.root, self.report)
        self.assertEqual(counts, {"BNDFLL marker": 1, "uasset": 1})
        record = read_json(self.report)["entries"][source.name]
        self.assertTrue(record["has_uasset"])
        self.assertEqual(record["extension_hints"], [".prmdef", ".frmd"])
        self.assertNotIn("private-name", self.report.read_text(encoding="utf-8"))
        self.assertNotIn(str(self.root), self.report.read_text(encoding="utf-8"))
        self.assertEqual(source.read_bytes(), payload)

    def test_archives_are_not_opened_and_orphans_are_flagged(self):
        with patch.object(Path, "open", side_effect=AssertionError("unexpected read")):
            for suffix in (".pak", ".sig", ".exe", ".sav", ".mp4"):
                self.assertIsNone(survey.classify(self.root / ("asset" + suffix)))
        orphan = self.root / "example.uexp"
        orphan.write_bytes(b"demo.prm\0")
        self.assertEqual(
            survey.classify(orphan),
            {"kind": "uexp", "has_uasset": False, "extension_hints": [".prm"]},
        )
