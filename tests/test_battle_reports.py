"""GBC history must keep asset simulations separate from Steam results."""

import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from jfcp import battle_probe, battle_report, battle_runner, gbc_stimulus as stim
from jfcp.__main__ import execute, parser
from jfcp.files import save_json
from jfcp.game import REFERENCE_BUILD
from jfcp.i18n import ACTIVE, LANGUAGES, tr


class ReportTests(unittest.TestCase):
    def setUp(self):
        temp = self.enterContext(tempfile.TemporaryDirectory())
        self.local = Path(temp)
        self.work = battle_runner.folder(self.local)
        self.root = self.work.parent
        self.common = dict(
            build=REFERENCE_BUILD,
            started_utc="2026-12-14T11:30:12+00:00",
            ended_utc="2026-12-14T11:31:04+00:00",
        )
        self.check = {
            **self.common,
            "schema": "jfcp-gbc-check-1",
            "source": "asset_simulation",
            "game_started": False,
            "verified": True,
            "live_bouts": 0,
            "lock_samples": [True, True],
            "checks": [
                {
                    "variant": v,
                    "case": c,
                    "outcome": stim.expected(v, c),
                    "expected": stim.expected(v, c),
                    "asset_sha256": stim.FLOW_HASHES[v, c],
                    "returned": True,
                    "disk_handshake_verified": True,
                }
                for v in stim.VARIANTS
                for c in stim.CASES
            ],
        }
        self.live = {
            **self.common,
            "schema": "jfcp-gbc-trial-1",
            "source": "steam",
            "variant": "B",
            "case": "pressure",
            "process_started_s": 1,
            "permit_s": 4,
            "milestones_s": {"READY": 3, "START": 5, "RETURN": 50},
            "require_locked": True,
            "wait_for_lock": False,
            "lock_samples": 12,
            "all_samples_locked": True,
            "battle_samples_locked": True,
            "battle_lock_samples": 5,
            "expected": "held",
            "cleanup_verified": True,
            "verdict": "matched",
            "comment": "private note should stay local",
        }
        self.stream = (
            b"SENSOR\nDESK\nINIT\nREADY\nSTART\nAI 5 39 2\nAI 9 46 2\nAI 17 0 175\nRETURN\n"
        )
        self.live.update(battle_probe.observe(self.stream, "pressure"))

    def test_only_an_independent_matching_event_stream_counts_as_a_live_bout(self):
        save_json(self.work / "checks.json", self.check)
        trial = battle_runner.folder(self.local)
        save_json(trial / "result.json", self.live)
        self.assertIn(tr("trial_live", 0, 1), battle_report.render(self.root))
        journal = battle_probe.Journal.create(trial)
        journal.path.write_bytes(journal.grant + self.stream)
        for lang in LANGUAGES:
            token = ACTIVE.set(lang)
            try:
                report = battle_report.write(self.local).read_text("utf-8")
                self.assertIn(tr("trial_live", 1, 1), report)
                self.assertIn(tr("trial_simulation"), report)
                self.assertIn(tr("trial_disk"), report)
                self.assertIn(tr("trial_lock_proof", 2), report)
                for hidden in (
                    journal.grant.decode().strip(),
                    str(self.root),
                    "private note",
                    "SENSOR",
                ):
                    self.assertNotIn(hidden, report)
            finally:
                ACTIVE.reset(token)
        journal.path.write_bytes(journal.grant + self.stream.replace(b"175", b"174"))
        self.assertIn(tr("trial_live", 0, 1), battle_report.render(self.root))

    def test_corrupt_and_partial_reports_cannot_invent_hits_or_leak_input_strings(self):
        suspect = {**self.check, "matrix": {"tables": "<unsafe>"}}
        save_json(self.work / "checks.json", suspect)
        save_json(self.work / "result.json", {**self.live, "case": "<unsafe>"})
        other = battle_runner.folder(self.local)
        save_json(other / "checks.json", {"pending": True})
        report = battle_report.render(self.root)
        self.assertNotIn("<unsafe>", report)
        self.assertNotIn(tr("trial_simulation"), report)
        self.assertIn(tr("trial_live", 0, 0), report)
        self.assertIn(tr("trial_ignored", 3), report)

    def test_asset_records_reject_repeated_cases_and_wrong_predictions(self):
        for mutation in ("duplicate", "outcome", "asset"):
            checks = [dict(r) for r in self.check["checks"]]
            if mutation == "duplicate":
                checks[-1] = checks[0]
            if mutation == "outcome":
                checks[0].update(outcome="held", expected="held")
            if mutation == "asset":
                checks[0]["asset_sha256"] = "bad"
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                battle_report.simulation({**self.check, "checks": checks})

    def test_report_command_does_not_require_steam_or_touch_saves(self):
        with (
            patch("jfcp.__main__.require_windows11"),
            patch("jfcp.game.locate", side_effect=AssertionError),
            patch("jfcp.battle_runner.run", side_effect=AssertionError),
            redirect_stdout(io.StringIO()),
        ):
            self.assertTrue(execute(parser().parse_args(["battle", "report"]), self.local))
            with self.assertRaises(ValueError):
                execute(parser().parse_args(["battle", "report", "--locked"]), self.local)
