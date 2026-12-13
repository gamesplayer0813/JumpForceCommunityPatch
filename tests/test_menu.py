"""The public suite uses original placeholder scripts and synthetic STXT messages."""

import importlib.util
import struct
import unittest
from pathlib import Path

from jfcp import menu, menu_data, menu_lua
from jfcp.combat import members
from jfcp.text_tables import PROFILES


def sheet(rows, tag="EN"):
    head = b"STXT" + tag.encode() + b"LL" + struct.pack("<6I", 2, 32, 8, len(rows), 1200, 0)
    table, pool = bytearray(), bytearray()
    for key, value in rows.items():
        table += struct.pack("<II", key, 32 + 8 * len(rows) + len(pool))
        pool += value.encode("utf-16-le") + bytes(2)
    return head + table + pool


def binder(items):
    table, names, bodies = bytearray(), bytearray(), bytearray()
    first = 48 + 56 * len(items)
    for i, (key, (identifier, data)) in enumerate(items.items()):
        link = 48 + 56 * (i + 1) if i + 1 < len(items) else 0
        table += struct.pack(
            "<II6Q", identifier, 16, len(data), len(data), 0, first + len(names), link, len(bodies)
        )
        names += key.encode() + bytes(1)
        bodies += data
    head = bytearray(68)
    head[20:28] = b"BNDFLL\0\0"
    struct.pack_into("<4I", head, 28, 1, len(items), 48, 56)
    struct.pack_into("<Q", head, 52, first + len(names))
    body = head + table + names + bodies + b"\xc1\x83\x2a\x9e"
    struct.pack_into("<I", body, 12, len(body) - 24)
    return bytes(body)


class MenuDataTests(unittest.TestCase):
    def test_every_supported_language_has_the_same_rows(self):
        for code in PROFILES:
            labels = menu.labels(code)
            self.assertEqual(len(labels), len(menu.KEYS))
            self.assertTrue(all(labels))
            self.assertEqual(len(labels), len(set(labels)))
        self.assertNotIn(10, menu.TYPES["Online"])
        self.assertEqual(menu.TYPES["Online"], [11, 12, 4])

    def test_messages_at_unaligned_false_terminators_and_shared_suffixes(self):
        rows = {0: "x一y一🍉", 1: "一🍉", 2: "🍉", 3: "", 4: "一🍉", 5: "A"}
        data = sheet(rows)
        self.assertEqual(menu_data.messages(data, "EN"), rows)
        packed = menu_data.encode_sheet(data, rows)
        self.assertLess(len(packed), len(data))
        self.assertEqual(menu_data.messages(packed, "EN"), rows)
        for bad in (data[:-2], data[:-1], data[:33], data.replace(b"STXT", b"XXXX")):
            with self.assertRaises(ValueError):
                menu_data.messages(bad, "EN")

    def test_add_only_with_proven_room_and_no_id_conflict(self):
        source = {1: "x" * 300, 2: "x" * 299}
        old = {0: "Starting point", 70: "Last line"}
        for code, (tag, _) in PROFILES.items():
            with self.subTest(locale=code):
                data = binder(
                    {
                        "synthetic.stx": (10, sheet(source, tag)),
                        menu_data.SHEET: (30010, sheet(old, tag)),
                    }
                )
                new, report = menu_data.add_labels(data, tag, menu.labels(code)[:3])
                self.assertEqual(len(data), len(new))
                self.assertEqual(report["preserved"], 4)
                self.assertEqual(report["added"], 3)
                entries = members(new)
                restored = menu_data.messages(entries["synthetic.stx"].read(new), tag)
                self.assertEqual(source, restored)
                restored = menu_data.messages(entries[menu_data.SHEET].read(new), tag)
                self.assertEqual(restored, {**old, **dict(enumerate(menu.labels(code)[:3], 80))})
                with self.assertRaises(ValueError):
                    menu_data.add_labels(new, tag, ["again"])
        no_room = binder({menu_data.SHEET: (30010, sheet(old))})
        for labels in ([], [""], ["one\0two"], ["overflow"]):
            with self.assertRaises(ValueError):
                menu_data.add_labels(no_room, "EN", labels)

    def test_replacing_members_cannot_add_files_or_change_total_length(self):
        data = binder({"a": (0, b"first"), "b": (1, b"second")})
        for changes in ({"c": b"no"}, {"a": b"x"}, {"b": b""}):
            with self.assertRaises(ValueError):
                menu_data.replace_members(data, changes)

    def test_pinned_build_cannot_include_an_extra_file(self):
        with self.assertRaises(ValueError):
            menu.build(Path("."), {"JUMP_FORCE/Content/Game/unrelated.uexp": b"extra"})

    def test_reject_unrecognized_desk_or_referenced_test_slot(self):
        data = binder({menu_lua.DESK: (10011001, b"wrong"), menu_lua.UNUSED: (10009004, b"test")})
        for actors in ([11001], [11001, 9004], [11001, 11001], []):
            with self.assertRaises(ValueError):
                menu_lua.patch_scripts(data, actors)


def exercise(test, lua, code):
    run = lua.execute(Path(__file__).with_name("menu_harness.lua").read_bytes(), *code)

    def drive(keys, login=True, chapter=103, busy=False, release=None):
        return run(lua.table_from(keys), login, chapter, busy, release).decode().split(",")

    start = "80/81/82/83"
    test.assertEqual(drive([]), ["registered", start])
    test.assertEqual(drive([99]), ["registered", start])
    test.assertEqual(drive([0], chapter=102), ["registered"])
    test.assertEqual(drive([0], busy=True), ["registered"])
    for chapter, busy in ((102, False), (103, True), (102, True)):
        deferred = run(lua.table(), True, chapter, busy, None, None, 18)
        test.assertEqual(deferred.decode().split(","), ["registered", start])
    # Discard a selection when a scene interrupts the currently open question.
    interrupted = run(lua.table_from([0]), True, 200, False, None, None, 18, 0)
    test.assertEqual(interrupted.decode().split(","), ["registered", start, start])
    test.assertEqual(
        drive([2, 2, 2, 0, -1, -1, -1, -1, -1]),
        [
            "registered",
            start,
            "91/84/85/83",
            "92/86/87/83",
            "93/88/89/90",
            "94/95/96",
            "93/88/89/90",
            "92/86/87/83",
            "91/84/85/83",
            start,
        ],
    )
    test.assertEqual(
        drive([1, 1], login=False),
        ["registered", start, "login", "failed", "97/96/90", start],
    )
    test.assertEqual(
        drive([0, 1, 2, 0, 2, 0, 1, 2, 1, 2]),
        [
            "registered",
            start,
            "offline",
            start,
            "login",
            "ok",
            "online",
            start,
            "91/84/85/83",
            "mission",
            "91/84/85/83",
            "92/86/87/83",
            "shop",
            "92/86/87/83",
            "upgrade",
            "92/86/87/83",
            "93/88/89/90",
            "viewer",
            "93/88/89/90",
            start,
        ],
    )
    test.assertEqual(drive([2, 1], release=19), ["registered", start, "91/84/85/83", start])
    for marker in (12001, 12005):
        result = run(lua.table_from([2, 1]), True, 103, False, None, marker)
        test.assertEqual(
            result.decode().split(","), ["registered", start, "91/84/85/83", "mission", start]
        )
    test.assertEqual(
        drive([2, 2, 2, 0, 0], release=19),
        ["registered", start, "91/84/85/83", "92/86/87/83", "93/88/89/90", "94/95/96", start],
    )


@unittest.skipUnless(importlib.util.find_spec("lupa"), "Optional Lua 5.3 runtime")
class LuaTests(unittest.TestCase):
    def test_compiled_menu_with_synthetic_api(self):
        lua = menu_lua.runtime()
        dump = lua.eval(b"function(f) return string.dump(f,true) end")
        desk = dump(
            lua.compile(
                b"""
            NpcScripts[11001] = {
                Initialize = function(_, p) p.RegisterActionButton('TalkMain',80) end,
                TalkMain = function() end,
            }
        """,
                mode="t",
            )
        )
        binding = dump(
            lua.compile(Path(__file__).with_name("menu_mock.lua").read_bytes(), mode="t")
        )
        source = Path(menu_lua.__file__).with_name("menu.lua").read_bytes()
        code = menu_lua.compile_menu(desk, source)
        self.assertEqual(code, menu_lua.compile_menu(desk, source))
        exercise(self, lua, [binding, code])

    def test_wrong_lua_abi_and_small_slot_are_rejected(self):
        with self.assertRaises(ValueError):
            menu_lua.compile_menu(b"not Lua", b"return")
        with self.assertRaises(ValueError):
            menu_lua.vacant_chunk(10)
        result = menu_lua.vacant_chunk(1024)
        self.assertEqual(len(result), 1024)
        self.assertIsNone(menu_lua.runtime().execute(result, mode="b"))
