"""Synthetic participant tables and a Lua desk with a mock training API."""

import importlib.util
import json
import struct
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from jfcp import asta, battle_lab as lab, menu, menu_lua, offline
from jfcp.__main__ import parser
from jfcp.avatar_catalog import rows
from jfcp.game import REFERENCE_BUILD
from jfcp.i18n import ACTIVE, LANGUAGES


def table(records):
    data = bytearray(64)
    data[:6] = b"PRMILL"
    n = len(records[0])
    struct.pack_into("<3I", data, 12, len(records), 64, 4 * n)
    for record in records:
        data += struct.pack(f"<{n}i", *record)
    return bytes(data) + b"unchanged tail"


def setup_tables():
    first = [0] * 32
    first[14] = 1000
    original = [
        2,
        2,
        0,
        0,
        1,
        60,
        1,
        1,
        -1,
        33554180,
        65535,
        430,
        -1,
        -1,
        46060,
        -1,
        -1,
        -1,
        700200,
        -1,
        -1,
        -1,
        -1,
        -1,
        -1,
        50,
        15,
        100,
        100,
        10,
        2000,
        -1,
    ]
    actors = [[0, 1000, 0, 0, 10, 100000, 2000, 5], [1, 1110, 0, 0, 10, 100140, 2000, 10]]
    roster = [[i, k, 0, 0, k, 0] for i, k in enumerate((0, 10, 40, 150, 420))]
    return [first, [1] * 32, original, [3] * 32], actors, roster


class BattleLabTests(unittest.TestCase):
    def test_awakening_is_one_shot_and_only_for_the_idle_asta_drill(self):
        master, actors, roster = (table(x) for x in setup_tables())
        asta, _ = lab.configure(master, actors, roster, lab.DRILLS["asta-lab"])
        guard, _ = lab.configure(master, actors, roster, lab.DRILLS["gbc-lab"])
        group = [0, 700300, 0, 0, 700300, 700300]
        setting = [0, 700300, 0, 0, 700800, -1, -1, 1, -1, 0]
        effect = [0, 700800, 0, 0, -1, 2, 0, -1, 13, 0, 20] + [0] * 31
        one_shot = [1, 800008, 0, 0, 800000, 2, 2, 2, 45, 0, 100] + [0] * 31
        groups, sets, units = table([group]), table([setting]), table([effect, one_shot])
        updated, new = lab.practice_gauge(asta, groups, sets, units)
        self.assertEqual(list(rows(updated, 128))[2][17:25], (700300,) + (-1,) * 7)
        self.assertEqual(new[:92], units[:92])
        self.assertEqual(new[108:], units[108:])
        self.assertEqual(list(rows(new, 168))[0][6:11], (0, 2, 45, 0, 100))
        busy = bytearray(asta)
        struct.pack_into("<i", busy, 64 + 22 * 4, 700300)
        for bad in (
            (bytes(busy), groups, sets, units),
            (guard, groups, sets, units),
            (asta, table([group, group]), sets, units),
            (asta, groups, table([setting, setting]), units),
            (asta, groups, sets, table([effect])),
            (asta, groups, sets, new),
        ):
            with self.assertRaises(ValueError):
                lab.practice_gauge(*bad)

    def test_reference_and_candidate_are_independent_of_other_experiments(self):
        cli = parser()
        for route, option, invalid in (
            ("gbc-lab", "guard", "tracking"),
            ("asta-lab", "tracking", "guard"),
        ):
            self.assertIn(route, offline.ROUTES)
            self.assertEqual(cli.parse_args(["offline", "build", "--start", route]).start, route)
            for group in ("A", "B"):
                chosen = offline.Options.from_request(route, {option: group == "B"})
                self.assertEqual(getattr(chosen, option), group == "B")
                self.assertFalse(getattr(chosen, invalid))
                for code in LANGUAGES:
                    labels = lab.labels(code, lab.DRILLS[route], group)
                    self.assertEqual(len(set(labels)), 3)
                    self.assertIn(" " + group + " ", labels[0])
                    self.assertTrue(all(s and "\0" not in s for s in labels))
            for key in ("pose", invalid):
                with self.assertRaises(ValueError):
                    offline.Options(start=route, **{key: True})
            with self.assertRaises(ValueError):
                offline.Options.from_request(route, {"guard": True, "tracking": True})

    def test_only_test_fight_and_unreferenced_cpu_are_touched(self):
        battles, actors, roster = (table(x) for x in setup_tables())
        for route, team, ai in (("gbc-lab", (0, 40, 150), 3010), ("asta-lab", (420, -1, -1), 3000)):
            master, settings = lab.configure(battles, actors, roster, lab.DRILLS[route])
            self.assertEqual(master[:320], battles[:320])
            self.assertEqual(master[448:], battles[448:])
            self.assertEqual(settings[:120], actors[:120])
            self.assertEqual(settings[124:], actors[124:])
            self.assertEqual(list(rows(settings, 32))[1][6], ai)
            test = list(rows(master, 128))[2]
            self.assertEqual(test[4:9], (1, 150, 1, 1, -1))
            slots = (4, 4, 4) if route == "gbc-lab" else (4, 255, 255)
            self.assertEqual(struct.pack("<ii", *test[9:11])[:6], bytes((*slots, 1, 255, 255)))
            self.assertEqual(test[11:17], (*team, 1110, -1, -1))
            self.assertEqual(test[17:25], (-1,) * 8)
            self.assertEqual(test[26:], (15, 0, 0, 1, ai, -1))

    def test_reject_story_references_missing_roster_and_changed_rewards(self):
        for scenario in ("shared", "missing", "wrong", "bonus", "duplicate", "early"):
            battles, actors, roster = setup_tables()
            if scenario == "shared":
                battles[0][16] = 1110
            if scenario == "missing":
                roster.pop(2)
            if scenario == "wrong":
                actors[1][4] = 11
            if scenario == "bonus":
                battles[2][27] = 99
            if scenario == "duplicate":
                actors.append(actors[1])
            if scenario == "early":
                battles.pop(2)
            with self.subTest(scenario=scenario), self.assertRaises(ValueError):
                lab.configure(table(battles), table(actors), table(roster), lab.DRILLS["gbc-lab"])


class PracticePairTests(unittest.TestCase):
    def setUp(self):
        prompts = {menu.entry(k): "A" for k in menu.PINNED_TEXT}
        entries = {
            menu.entry(menu.SCRIPT): "desk",
            menu.entry("resident_param"): "setup",
            **prompts,
        }
        self.a = {
            "archive_sha256": "1" * 64,
            "steam_build": REFERENCE_BUILD,
            "steam_language": "en",
            "lab": {"group": "A", "team": [420]},
            "options": {
                "start": "asta-lab",
                "guard": False,
                "tracking": False,
                "pose": False,
                "text": "ja",
                "short": False,
            },
            "entries": entries,
        }
        self.b = {
            **self.a,
            "archive_sha256": "2" * 64,
            "lab": {"group": "B", "team": [420]},
            "options": {**self.a["options"], "tracking": True},
            "entries": {
                **entries,
                **{name: "B" for name in prompts},
                asta.ENTRY: asta.CANDIDATE_BINDER,
            },
        }

    def test_templates_contain_only_setup_and_hashes_no_results_or_paths(self):
        for lang in LANGUAGES:
            token = ACTIVE.set(lang)
            try:
                result = offline.compare_reports(self.a, self.b)
                self.assertEqual(result["schema"], "jfcp-playtest-1")
                self.assertEqual(result["build"], REFERENCE_BUILD)
                self.assertEqual(result["rows"], {})
                self.assertEqual(result["startCase"], "AST-07")
                self.assertIn("ja", result["setup"])
                self.assertIn("AST-07", result["setup"])
                self.assertNotIn(".uexp", str(result))
                for side, group in (("reference", self.a), ("candidate", self.b)):
                    self.assertIn(group["archive_sha256"], result[side])
                    self.assertLessEqual(len(result[side]), 120)
            finally:
                ACTIVE.reset(token)

    def test_mismatched_or_mixed_pairs_are_not_comparable(self):
        b = self.b
        for diff in (
            {"steam_language": "ja"},
            {"lab": {**b["lab"], "team": [0]}},
            {"archive_sha256": self.a["archive_sha256"]},
            {"options": {**b["options"], "guard": True}},
            {"options": {**b["options"], "text": "steam"}},
            {"entries": {**b["entries"], "foreign": "not a lab file"}},
            {"entries": {**b["entries"], menu.entry("resident_param"): "different"}},
            {"entries": {**b["entries"], asta.ENTRY: "wrong experiment"}},
        ):
            with self.assertRaises(ValueError):
                offline.compare_reports(self.a, {**b, **diff})

    def test_fresh_pair_reuses_matching_template_and_preserves_edits(self):
        with (
            tempfile.TemporaryDirectory() as temp,
            patch.object(offline, "steam_source") as source,
            patch.object(offline, "steam_language", return_value="en"),
            patch.object(menu, "check_language"),
            patch.object(
                offline, "_package", side_effect=[(None, self.a), (None, self.b)] * 3
            ) as pack,
        ):
            local = Path(temp)
            (local / "reports").mkdir()
            game = local / "fake"
            for bad in (offline.Options(), offline.Options("gbc-lab", guard=True)):
                with self.assertRaises(ValueError):
                    offline.pair(local, game, bad)
            source.assert_not_called()
            options = offline.Options("asta-lab", "ja")
            result = offline.pair(local, game, options)
            self.assertEqual(result.parent, local / "reports")
            self.assertEqual(json.loads(result.read_text("utf-8"))["rows"], {})
            self.assertEqual(pack.call_args_list[0].args[-1], options)
            self.assertEqual(
                pack.call_args_list[1].args[-1], offline.Options("asta-lab", "ja", tracking=True)
            )
            self.assertEqual(offline.pair(local, game, options), result)
            result.write_text("personal results", encoding="utf-8")
            with self.assertRaises(ValueError):
                offline.pair(local, game, options)
            self.assertEqual(result.read_text("utf-8"), "personal results")


@unittest.skipUnless(importlib.util.find_spec("lupa"), "Optional Lua 5.3 runtime")
class LabScriptTests(unittest.TestCase):
    def test_compiled_desk_needs_fresh_consent_for_each_bout_and_yields_to_story(self):
        lua = menu_lua.runtime()
        desk = lua.eval(b"function(f) return string.dump(f,true) end")(
            lua.compile(
                b"""
            NpcScripts[11001] = {
                Initialize = function(_, p) p.registered = true end,
                TalkMain = function() return 123 end
            }
        """,
                mode="t",
            )
        )
        source = Path(lab.__file__).with_name("battle_lab.lua").read_bytes()
        code = menu_lua.compile_menu(desk, source)
        drive = lua.execute(Path(__file__).with_name("lab_harness.lua").read_bytes(), code)
        for situation, replies, expected in (
            ("ready", [0, 0, 1], b"offer,play,return,offer,play,return,offer"),
            ("ready", [-1], b"offer"),
            ("ready", [2], b"offer"),
            ("ready", [], b"offer"),
            ("install", [0, -1], b"offer,play,return,offer"),
            ("tutorial", [0], b""),
            ("busy", [0], b""),
            ("changed", [0], b"offer"),
            ("cutscene", [0], b"offer"),
            ("after", [0, 0], b"offer,play,return"),
        ):
            with self.subTest(situation=situation, replies=replies):
                self.assertEqual(drive(situation.encode(), lua.table_from(replies)), expected)
