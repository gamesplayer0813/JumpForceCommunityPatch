"""No game, real Steam, desktop, input device or native WTS call is needed."""

import io
import importlib.util
import struct
import tempfile
import unittest
from contextlib import contextmanager, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from jfcp import battle_probe as probe, battle_runner as runner, battle_watch as watch
from jfcp import deployment, gbc_stimulus as stim, menu, menu_lua, offline, offline_session
from jfcp.__main__ import parser
from jfcp.files import digest, read_json
from jfcp.game import PAKS
from test_menu import binder

READY = b"DESK\nINIT\nREADY\n"
START = READY + b"START\n"
PRESSURE = b"AI 1 0 1\nAI 4 39 2\nAI 9 46 2\n"
HELD = PRESSURE + b"AI 20 0 175\n"
BROKEN = b"AI 1 46 1\nAI 2 46 2\nAI 3 46 123\nAI 4 0 174\n"


class EvidenceTests(unittest.TestCase):
    def test_positive_markers_are_required_and_the_counters_are_not_frames(self):
        for case, stream, expected in (
            ("neutral", BROKEN, "broken"),
            ("pressure", HELD, "held"),
            ("pressure", PRESSURE + b"AI 12 0 174\n", "broken"),
            ("recovered", PRESSURE + b"AI 12 0 123\n", "broken"),
            ("pressure", PRESSURE, None),
            ("neutral", b"AI 8 46 2\nAI 9 0 1\n", None),
            ("pressure", b"AI 1 39 1\nAI 2 46 2\nAI 3 0 175\n", None),
            ("pressure", b"AI 1 0 175\n", None),
            ("neutral", HELD, None),
            ("neutral", BROKEN + b"AI 5 0 175\n", None),
            ("pressure", HELD + b"SENSOR_ERROR\n", None),
            ("pressure", PRESSURE + b"AI 10 0 1\nAI 11 46 175\n", None),
        ):
            with self.subTest(case=case, stream=stream):
                report = probe.observe(START + stream + b"RETURN\n", case)
                self.assertEqual(report["outcome"], expected)
        self.assertFalse(probe.observe(START + BROKEN, "neutral")["returned"])
        self.assertEqual(probe.observe(b"", "neutral")["reason"], "no_desk_signal")
        self.assertEqual(probe.observe(READY + b"STORY\n", "neutral")["reason"], "story_gate")

    def test_reordered_or_corrupt_samples_are_not_accepted(self):
        for bad in (
            b"START\n",
            b"DESK\nINIT\nSTART\n",
            b"AI 1 39 2\n",
            READY + b"RETURN\n",
            START + b"AI 0 46 123\n",
            START + b"AI 9 46 1\nAI 9 0 175\n",
            START + b"AI 20001 39 2\n",
            START + b"AI 4 35 2\n",
            START + b"RETURN\n" + BROKEN,
            START + b"\xff",
            b"." * (probe.LIMIT + 1),
        ):
            with self.subTest(prefix=bad[:36]), self.assertRaises(ValueError):
                probe.observe(bad, "neutral")

    def test_windows_lock_header_fails_closed_on_unsupported_states(self):
        def header(flag, level=1):
            return struct.pack("<I4xIIi", level, 7, 0, flag)

        self.assertTrue(watch.lock_flag(header(0)))
        self.assertFalse(watch.lock_flag(header(1)))
        for unknown in (b"", header(-1), header(2), header(0, 2), header(0)[:19]):
            with self.assertRaises(ValueError):
                watch.lock_flag(unknown)

    def test_the_gate_is_single_use_and_foreign_files_are_never_deleted(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            journal = probe.Journal.create(folder)
            with self.assertRaises(ValueError):
                journal.allow()
            journal.path.write_bytes(journal.grant + READY)
            journal.allow()
            self.assertEqual(journal.permit.read_bytes(), journal.grant)
            with self.assertRaises(FileExistsError):
                journal.allow()
            journal.permit.write_bytes(b"keep")
            with self.assertRaises(ValueError):
                journal.revoke()
            self.assertEqual(journal.permit.read_bytes(), b"keep")
            journal.path.write_bytes(b"wrong sample")
            with self.assertRaises(ValueError):
                journal.read()
            with self.assertRaises(FileExistsError):
                probe.Journal.create(folder)

    def test_synthetic_events_cannot_be_reported_as_live_steam_results(self):
        data = dict(
            process_started_s=3,
            source="steam",
            permit_s=4,
            require_locked=True,
            wait_for_lock=False,
            all_samples_locked=True,
            battle_samples_locked=True,
            battle_lock_samples=10,
            returned=True,
            outcome="held",
            expected="held",
            milestones_s={"READY": 3, "START": 6, "RETURN": 25},
            cleanup_verified=True,
        )
        self.assertEqual(runner.verdict(data), "matched")
        self.assertEqual(runner.verdict({**data, "expected": "broken"}), "mismatch")
        for key, value in (
            ("source", "asset_simulation"),
            ("process_started_s", None),
            ("outcome", None),
            ("all_samples_locked", False),
            ("battle_samples_locked", False),
            ("battle_lock_samples", 1),
            ("returned", False),
            ("cleanup_verified", False),
            ("milestones_s", {}),
            ("milestones_s", {"READY": 3, "START": 2, "RETURN": 30}),
            ("milestones_s", {"READY": 4, "START": 6, "RETURN": 5}),
        ):
            self.assertEqual(runner.verdict({**data, key: value}), "inconclusive")
        del data["permit_s"]
        self.assertEqual(runner.verdict(data), "inconclusive")


@unittest.skipUnless(importlib.util.find_spec("lupa"), "Optional Lua test runtime")
class ProbeScriptTests(unittest.TestCase):
    def test_guard_callback_is_preserved_and_bout_waits_for_the_permit(self):
        with tempfile.TemporaryDirectory() as tmp:
            log = probe.Journal.create(Path(tmp))
            lua = menu_lua.runtime()
            dump = lua.eval(b"function(f) return string.dump(f, true) end")

            def compile_code(code):
                return dump(lua.compile(code, mode="t"))

            registration = compile_code(b"""
                NpcScripts[11001] = {Initialize=function(_,p)
                    p.RegisterActionButton("TalkMain",80)
                end}
            """)
            guard = compile_code(b"""
                CharacterAiScripts[3010] = {Defense=function(_,p)
                    p.StartAiFlow(2000,2,100)
                end}
            """)
            stub = compile_code(b"""
                api = {
                    GetEventFlagValue=function(p,n) return p.GetEventFlagValue(n) end,
                    GetEventFlag=function(p,n) return p.GetEventFlag(n) end,
                    IsCompletedInstall=function(p) return p.IsCompletedInstall() end,
                    IsConnectedLobbyServer=function(p) return p.IsConnectedLobbyServer() end,
                    IsActiveInLobby=function(p) return p.IsActiveInLobby() end,
                    Delay=function() coroutine.yield() end,
                    StartBattle=function(p,id) p.DenyAnyInputs(); p.StartBattle(id); p.AllowAnyInputs() end,
                    WaitActiveInLobby=function(p)
                        while not p.IsActiveInLobby() do coroutine.yield() end
                    end
                }
            """)
            empty = compile_code(b"return")
            desk = menu_lua.compile_menu(registration, log.source("lobby"))
            ai = menu_lua.compile_menu(guard, log.source("ai"))
            entries = {
                menu.entry(menu.SCRIPT): binder(
                    {
                        menu_lua.DESK: (1, desk),
                        "0000_System.lua": (2, empty),
                        "1000_ProxyApiWrapper.lua": (3, stub),
                        "1006_Network.lua": (5, empty),
                        "2000_LuaApi.lua": (4, empty),
                    }
                ),
                menu.entry(probe.AI_BINDER): binder({probe.SENSOR: (1, ai)}),
            }
            for samples, case, outcome in (
                ([(0, 1), (39, 2), (39, 2), (46, 2), (0, 175)], "pressure", "held"),
                ([(46, 1), (46, 2), (0, 123), (0, 174)], "neutral", "broken"),
                ([(39, 1), (46, 2), (0, 175)], "recovered", None),
            ):
                data = probe.simulate(entries, log, samples, allow_at=41)
                self.assertTrue(data.startswith(b"SENSOR\n" + START))
                self.assertTrue(data.endswith(b"RETURN\n"))
                self.assertEqual(probe.observe(data, case)["outcome"], outcome)
                self.assertEqual(data.count(b"START\n"), 1)
            self.assertEqual(probe.simulate(entries, log, [], 101), b"SENSOR\nDESK\nINIT\nSTORY\n")
            self.assertEqual(
                probe.simulate(entries, log, [], connected=True), b"SENSOR\nDESK\nINIT\nSTORY\n"
            )
            self.assertEqual(log.read(), b"")
            disk = probe.simulate(
                entries, log, [(0, 1), (39, 2), (46, 2), (0, 175)], disk_permit=log.allow
            )
            self.assertEqual(disk, log.read())
            self.assertEqual(probe.observe(disk, "pressure")["outcome"], "held")
            log.revoke()
            self.assertFalse(log.permit.exists())


class WatcherTests(unittest.TestCase):
    def setUp(self):
        folder = self.enterContext(tempfile.TemporaryDirectory())
        self.root = Path(folder)
        self.log = probe.Journal.create(self.root)
        self.report = {
            "require_locked": True,
            "wait_for_lock": False,
            "lock_samples": 0,
            "all_samples_locked": True,
            "open_files_s": {},
            "milestones_s": {},
            "exit_requested": False,
            "battle_lock_samples": 0,
            "battle_samples_locked": None,
        }
        self.now = 0
        self.proc = watch.Instance(1234, 90001)
        self.lock = self.enterContext(patch.object(watch, "locked", return_value=True))
        self.identity = self.enterContext(patch.object(watch, "instance", return_value=self.proc))
        self.close = self.enterContext(patch.object(watch, "request_exit", return_value=True))
        self.active = self.enterContext(
            patch.object(deployment, "running", side_effect=lambda: not self.close.called)
        )
        self.enterContext(patch.object(watch, "using_file", return_value=True))
        self.enterContext(redirect_stdout(io.StringIO()))

    def wait(self, advance=None):
        def step(seconds):
            self.now += seconds
            self.assertLess(self.now, 160)
            if advance:
                advance(self.now)

        runner.wait_for_game(self.root, self.log, self.report, 90000, 45, lambda: self.now, step)

    def test_unattended_launch_can_time_out_without_claiming_a_bout(self):
        self.wait()
        self.assertEqual(self.report["stop"], "entry_timeout")
        self.close.assert_called_once_with(self.root, self.proc)
        self.assertNotIn("permit_s", self.report)
        self.assertFalse(self.log.permit.exists())

    def test_manual_entry_waits_for_lock_and_revokes_after_start(self):
        self.report.update(require_locked=False, wait_for_lock=True)
        self.lock.side_effect = lambda: self.now >= 5

        def advance(t):
            if t == 1:
                self.log.path.write_bytes(self.log.grant + READY)
            if t <= 5:
                self.assertFalse(self.log.permit.exists())
            if t == 6:
                self.assertEqual(self.log.permit.read_bytes(), self.log.grant)
                self.log.path.write_bytes(self.log.grant + START + PRESSURE)
            if t == 8:
                self.assertFalse(self.log.permit.exists())
                self.log.path.write_bytes(self.log.grant + START + HELD + b"RETURN\n")

        self.wait(advance)
        self.assertEqual(self.report["permit_s"], 5)
        self.assertFalse(self.report["all_samples_locked"])
        self.assertTrue(self.report["battle_samples_locked"])
        self.assertEqual(self.report["stop"], "completed")
        self.close.assert_called_once_with(self.root, self.proc)

    def test_no_process_no_close_and_no_permission(self):
        self.active.side_effect = lambda: False
        self.wait()
        self.assertEqual(self.report["stop"], "steam_timeout")
        self.close.assert_not_called()
        self.assertFalse(self.log.permit.exists())

    def test_no_authorization_for_a_previous_or_replaced_process(self):
        for instances in ([watch.Instance(123, 80000)], [self.proc, watch.Instance(1234, 90002)]):
            self.identity.side_effect = instances
            self.log.path.write_bytes(self.log.grant + READY)
            with self.assertRaises(ValueError):
                self.wait()
            self.close.assert_not_called()
            self.assertFalse(self.log.permit.exists())

    def test_interruption_stops_the_permit_and_does_not_close_a_user_session(self):
        self.lock.side_effect = lambda: self.now < 4
        self.log.path.write_bytes(self.log.grant + READY)
        self.wait()
        self.close.assert_not_called()
        self.assertFalse(self.log.permit.exists())
        self.assertFalse(self.report["all_samples_locked"])
        self.assertFalse(self.report["battle_samples_locked"])

    def test_locked_run_refuses_an_unlocked_desktop_before_steam_or_deployment(self):
        self.lock.return_value = False
        with patch.object(runner, "steam_source") as read, self.assertRaises(ValueError):
            runner.run(self.root, self.root, "A", "neutral", require_locked=True)
        read.assert_not_called()

    def test_suite_stops_on_missing_live_evidence_and_never_retries_a_login(self):
        with patch.object(runner, "run", return_value=(None, {"verdict": "inconclusive"})) as run:
            self.assertFalse(
                runner.execute(
                    self.root, self.root, parser().parse_args(["battle", "suite", "--locked"])
                )
            )
            run.assert_called_once()
            self.assertEqual(run.call_args.args[2:], ("A", "neutral"))
        with patch.object(runner, "run", return_value=(None, {"verdict": "matched"})) as run:
            self.assertTrue(
                runner.execute(self.root, self.root, parser().parse_args(["battle", "suite"]))
            )
            self.assertEqual(
                [call.args[2:] for call in run.call_args_list],
                [(v, c) for c in stim.CASES for v in stim.VARIANTS],
            )

    def test_attempts_with_incompatible_arguments_fail_before_building(self):
        for args in (
            "check --case neutral",
            "check --wait-for-lock",
            "suite --variant A",
            "run --timeout 1",
        ):
            with (
                self.subTest(args=args),
                patch.object(runner, "steam_source") as read,
                self.assertRaises(ValueError),
            ):
                runner.execute(self.root, self.root, parser().parse_args(["battle", *args.split()]))
            read.assert_not_called()


class TrialLifecycleTests(unittest.TestCase):
    def setUp(self):
        tmp = self.enterContext(tempfile.TemporaryDirectory())
        self.local, self.game = Path(tmp) / "local", Path(tmp) / "game"
        self.local.mkdir()
        (self.game / PAKS).mkdir(parents=True)
        self.companion = self.game / PAKS / offline_session.SOURCE
        self.companion.write_bytes(b"fixture companion")
        self.archive = self.local / "fixture.pak"
        self.archive.write_bytes(b"temporary test only")
        self.enterContext(redirect_stdout(io.StringIO()))
        self.enterContext(patch.object(offline_session, "SOURCE_HASH", digest(self.companion)))
        self.enterContext(patch.object(deployment, "closed_game"))
        self.enterContext(patch.object(deployment, "running", return_value=False))
        self.enterContext(patch.object(watch, "locked", return_value=True))
        self.enterContext(patch.object(runner, "steam_source", return_value=self.archive))
        self.enterContext(patch.object(runner.time, "sleep"))
        self.backup = self.enterContext(patch.object(runner.save_copy, "capture"))
        self.launch = self.enterContext(patch.object(runner.launch, "start_steam"))
        self.observer = self.enterContext(patch.object(runner, "wait_for_game"))
        self.enterContext(patch.object(probe, "packed", self.packed))

    @contextmanager
    def packed(self, local, pak, log, variant, case, short):
        self.journal = log
        self.assertEqual(
            (local, pak, variant, case, short), (self.local, self.archive, "B", "pressure", False)
        )
        yield (
            offline.Build(
                self.archive, digest(self.archive), offline.Options("gbc-lab", guard=True)
            ),
            75,
        )

    def assert_clean(self):
        self.assertEqual(self.companion.read_bytes(), b"fixture companion")
        self.assertFalse(offline_session.folder(self.game).exists())
        self.assertFalse((self.local / offline_session.RECEIPT).exists())
        self.assertFalse(offline_session.occupied(self.local))
        self.assertFalse(self.journal.permit.exists())

    def test_verdict_is_emitted_after_release_and_rollback_only(self):
        def start():
            self.backup.assert_called_once_with(self.local, self.game)
            self.assertTrue(offline_session.occupied(self.local))
            self.assertTrue((offline_session.folder(self.game) / offline_session.PAK).is_file())

        def observe(game, log, report, earliest, timeout):
            self.assertEqual(game, self.game)
            log.path.write_bytes(log.grant + READY)
            log.allow()
            log.path.write_bytes(log.grant + START + HELD + b"RETURN\n")
            report.update(
                permit_s=5,
                process_started_s=1,
                milestones_s={"READY": 4, "START": 6, "RETURN": 45},
                battle_samples_locked=True,
                battle_lock_samples=30,
            )

        self.launch.side_effect = start
        self.observer.side_effect = observe
        path, result = runner.run(self.local, self.game, "B", "pressure", require_locked=True)
        self.assertEqual(read_json(path), result)
        self.assertEqual(result["verdict"], "matched")
        self.assertTrue(result["cleanup_verified"])
        self.assert_clean()

    def test_failed_launch_and_observation_restore_the_disposable_install(self):
        for point in (self.launch, self.observer):
            point.side_effect = OSError("test failure")
            with self.assertRaises(OSError):
                runner.run(self.local, self.game, "B", "pressure", require_locked=True)
            self.assert_clean()
            record = read_json(self.journal.path.parent / "result.json")
            self.assertTrue(record["cleanup_verified"])
            self.assertEqual(record["verdict"], "inconclusive")
            point.side_effect = None

    def test_failed_backup_never_reaches_the_game_or_steam(self):
        self.backup.side_effect = ValueError("save still being written")
        with self.assertRaises(ValueError):
            runner.run(self.local, self.game, "B", "pressure", require_locked=True)
        self.assert_clean()
        self.launch.assert_not_called()
        self.observer.assert_not_called()
