import copy
import tempfile
import unittest
from pathlib import Path

from jfcp.avatar_catalog import Catalog, skill_group
from jfcp.avatars import EMPTY, Library, validate


def collection(name, items):
    return {"selected": name, "presets": [{"name": name, "items": items, "notes": ""}]}


def profile(n):
    return {
        "number": n,
        "name": f"角色 {n}",
        "moves": collection("コンボ", {"move1": 0, "move2": 11, "ultimate": 3}),
        "looks": collection("練習", {"top": 8, "bottom": 9}),
    }


def sample():
    return {"active": 1, "slots": [profile(1), profile(6)]}


class AvatarTests(unittest.TestCase):
    def setUp(self):
        self.catalog = object.__new__(Catalog)
        self.catalog.groups = {
            "move": {0: "", 11: ""},
            "ultimate": {3: ""},
            "modifier": {7: ""},
            "top": {8: ""},
            "bottom": {9: "", 10: ""},
            "accessory": {12: ""},
        }
        self.catalog.rules = {(2, 10, 1, 8)}
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.local = Path(temp.name)
        self.library = Library(self.local, self.catalog)

    def test_skill_groups_reject_non_avatar_and_do_not_lose_zero_id(self):
        for flags in (0, 1, 2, 15):
            self.assertIsNone(skill_group(flags))
        self.assertEqual(skill_group(16), "move")
        self.assertEqual(skill_group(29), "move")
        self.assertEqual(skill_group(18), "ultimate")
        self.assertEqual(skill_group(31), "ultimate")
        self.catalog.validate("moves", {"move1": 0, "modifier1": 7})

    def test_switch_slots_and_keep_independent_looks_and_moves(self):
        self.assertEqual(self.library.read()["state"], EMPTY)
        state = sample()
        state["slots"][1]["moves"] = collection("A", {"move2": 11})
        state["slots"][0]["looks"]["presets"].append(
            {"name": "B", "items": {"top": 8}, "notes": "Blue"}
        )
        self.library.save(0, state)
        state["slots"][0]["looks"]["selected"] = "B"
        state["active"] = 6
        result = self.library.save(1, state)
        self.assertEqual(result["revision"], 2)
        reopened = Library(self.local, self.catalog).read()
        self.assertEqual(reopened, result)
        self.assertEqual(reopened["state"], state)
        original = self.library.undo(2)
        self.assertEqual(original["state"]["active"], 1)
        self.assertEqual(original["state"]["slots"][0]["looks"]["selected"], "練習")
        self.assertEqual(original["state"]["slots"][1]["moves"]["selected"], "A")
        self.assertEqual(self.library.undo(3)["state"], state)
        self.assertEqual([p.name for p in self.local.iterdir()], ["avatars.sqlite3"])

    def test_stale_tab_never_silently_replaces_a_newer_choice(self):
        other = Library(self.local, self.catalog)
        record = other.read()
        with self.assertRaises(ValueError):
            other.undo(0)
        current = self.library.save(0, sample())
        with self.assertRaises(ValueError):
            other.save(record["revision"], EMPTY)
        with self.assertRaises(ValueError):
            other.undo(record["revision"])
        self.assertEqual(other.read(), current)

    def test_loadout_and_selected_presets_persist_and_undo_together(self):
        legacy = sample()
        self.library.save(0, legacy)
        state = copy.deepcopy(legacy)
        slot = state["slots"][0]
        for group, name, items in (("moves", "训练", {"move1": 11}), ("looks", "Blue", {"top": 8})):
            slot[group]["presets"].append({"name": name, "items": items, "notes": ""})
            slot[group]["selected"] = name
        slot["loadouts"] = [
            {"name": "配套", "moves": "训练", "looks": "Blue"},
            {"name": "旧", "moves": "コンボ", "looks": "練習"},
        ]
        self.library.save(1, state)
        reopened = Library(self.local, self.catalog)
        self.assertEqual(reopened.read()["state"], state)
        self.assertEqual(reopened.undo(2)["state"], legacy)
        self.assertEqual(reopened.undo(3)["state"], state)
        self.assertEqual(reopened.read()["state"]["slots"][1], legacy["slots"][1])

    def test_loadouts_validate_every_reference_within_their_own_slot(self):
        state = sample()
        state["slots"][0]["looks"] = collection("Other", {"top": 8})
        before = self.library.save(0, state)
        pair = {"name": "A", "moves": "コンボ", "looks": "練習"}
        for bad in (
            None,
            {},
            [None],
            [pair, pair],
            [pair, {**pair, "name": "B"}],
            [{**pair, "looks": "Other"}],
            [{**pair, "moves": ["コンボ"]}],
            [{**pair, "name": " "}],
            [{**pair, "items": {}}],
            [{"moves": "コンボ", "name": "Missing"}],
        ):
            state["slots"][1]["loadouts"] = bad
            with self.subTest(loadouts=bad), self.assertRaises(ValueError):
                self.library.save(1, state)
        self.assertEqual(self.library.read(), before)

    def test_bad_slot_ownership_mapping_cannot_cross_profiles(self):
        for key, value in (
            ("active", 5),
            ("active", True),
            ("slots", [profile(0)]),
            ("slots", [profile(7)]),
            ("slots", [profile(3), profile(3)]),
        ):
            state = sample()
            state[key] = value
            with self.assertRaises(ValueError):
                validate(state, self.catalog)
        for key, value in (
            ("name", "\n"),
            ("number", 1.0),
            ("savePath", "../save.dat"),
            ("name", "a" * 41),
            ("moves", {"selected": "absent", "presets": []}),
        ):
            state = sample()
            state["slots"][0][key] = value
            with self.assertRaises(ValueError):
                validate(state, self.catalog)

    def test_rules_and_unknown_ids_apply_to_inactive_presets_too(self):
        invalid = [
            ("moves", {"move1": True}),
            ("moves", {"move1": 3}),
            ("moves", {"move1": -1}),
            ("moves", {"modifier1": 7}),
            ("moves", {"move1": 0, "move2": 0}),
            ("moves", {"ultimate": 0}),
            ("moves", {"move1": 9999}),
            ("moves", {"top": 8}),
            ("looks", {"top": 8, "bottom": 10}),
            ("looks", {"bottom": 10, "top": 8}),
            ("looks", {"accessory1": 12, "accessory2": 12}),
            ("looks", {"code": "ignored"}),
        ]
        before = self.library.save(0, sample())
        for group, items in invalid:
            state = copy.deepcopy(before["state"])
            state["slots"][1][group]["presets"].append(
                {"name": "Invalid", "items": items, "notes": ""}
            )
            with self.subTest(group=group, items=items), self.assertRaises(ValueError):
                self.library.save(1, state)
        self.assertEqual(self.library.read(), before)
