"""Exercise the GBC-08 comparisons using only invented tables and graph data."""

import struct
import unittest

from jfcp import gbc_recovery
from jfcp.gbc_coverage import ATTACK
from jfcp.guard_flow import (
    ACTIONS,
    CONDITION,
    NODE,
    OUTLET,
    OUTLET_CONDITION,
    PORT,
    TIME,
    TRUE,
    Graph,
)
from test_gbc_charge import frame
from test_guard_flow import fixture
from test_menu import binder


def ground_fixture(geometry=123, guard=2, flag=3, end=0.2):
    frames = {
        f"chr0000_{motion:07d}_SMS_HT.frmd": (motion, frame((key, 0, end)))
        for motion, key in enumerate((180, 180, 190), 300300)
    }
    frames["chr0000_0300303_SMS_HT.frmd"] = (300303, frame((200, 0, 0.2), (201, 0.2, 0.4)))
    table = bytearray(64)
    table[:6] = b"PRMILL"
    struct.pack_into("<III", table, 12, 4, 64, 208)
    for key in (180, 190, 200, 201):
        row = [0] * 52
        row[1] = key
        row[12] = geometry if key == 190 else 123
        row[25] = guard if key < 200 else int(key == 201) * 5
        row[33] = flag
        table += ATTACK.pack(*row)
    return binder(frames), bytes(table)


def reaction_fixture():
    raw = bytearray(fixture())
    graph = Graph(raw)
    for i in range(graph.counts[0]):
        if i in (1, 11):
            continue
        ref = {3: 104, 8: 99, 14: 14, 17: 1}.get(i, 0)
        port, size, action, count = {7: (26, 6, 2, 1), 16: (67, 3, 0, 0)}.get(i, (0, 0, 0, 0))
        NODE.pack_into(
            raw, 60 + i * NODE.size, 2 if ref else 0, 100 + i, ref, 0, 0, port, size, action, count
        )
    for i, dest in (
        (2, 116),
        (69, 107),
        (26, 108),
        (27, 103),
        (28, 114),
        (29, 114),
        (30, 117),
        (31, OUTLET),
    ):
        start, count = {69: (81, 1), 28: (31, 3), 29: (34, 3), 31: (39, 1)}.get(i, (0, 0))
        PORT.pack_into(raw, graph.ports + i * PORT.size, dest, 0, 0, 0, start, count, 0, 0)
    for i, code in ((39, OUTLET_CONDITION), (81, TRUE)):
        CONDITION.pack_into(raw, graph.conditions + i * CONDITION.size, code, 0, 0, 0, 0, len(raw))
    for i in (33, 36):
        CONDITION.pack_into(raw, graph.conditions + i * CONDITION.size, TIME, 2, 8, 5, 0, len(raw))
        raw += struct.pack("<ii", 40, 0)
    for i in (2, 5):
        cmd = bytearray(120)
        cmd[:4] = b"MINA"
        struct.pack_into("<I", cmd, 16, 100500)
        if i == 5:
            cmd[40], cmd[72] = 1, 1
        blob = struct.pack("<5I", 1, 0, 0, 0, 0) + cmd
        ACTIONS.pack_into(raw, graph.payload - (9 - i) * ACTIONS.size, b"DNDF", len(raw), len(blob))
        raw += blob
    return bytes(raw)


class RecoveryTests(unittest.TestCase):
    def test_same_contact_geometry_and_timing_are_required(self):
        for options, ok in (
            ({}, True),
            ({"geometry": 5}, False),
            ({"flag": 19}, False),
            ({"guard": 5}, False),
            ({"end": 0.1}, False),
        ):
            frames, table = ground_fixture(**options)
            with self.subTest(options=options):
                self.assertIs(gbc_recovery.ground_control(frames, "chr0000", table, {200: 201}), ok)
        self.assertFalse(gbc_recovery.ground_control(frames, "chr0001", table, {200: 201}))
        self.assertFalse(gbc_recovery.ground_control(frames, "chr0000", table, {200: 205}))

    def test_control_requires_forward_routes_and_matching_motion_not_equal_constants(self):
        raw = reaction_fixture()
        graph = Graph(raw)
        info = gbc_recovery.compare(graph)
        self.assertEqual(info["ordinary_step_ports"], [28, 29])
        self.assertEqual(info["different_animation_word_offsets"], [40, 72])
        self.assertFalse(info["actual_response_time_known"])
        for offset in (
            graph.ports + 69 * PORT.size,
            graph.ports + 28 * PORT.size,
            graph.ports + 49 * PORT.size,
            graph.conditions + 81 * CONDITION.size,
            graph.condition(36)[-1],
            len(raw) - 120 + 16,
            len(raw) - 120 + 40,
        ):
            changed = bytearray(raw)
            changed[offset] ^= 1
            with self.subTest(offset=offset), self.assertRaises(ValueError):
                gbc_recovery.compare(Graph(bytes(changed)))
