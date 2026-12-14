"""Synthetic release windows, independent of Steam and of gameplay observations."""

import struct
import unittest

from jfcp import frame_data, gbc_charge, gbc_coverage
from jfcp.guard_flow import CONDITION, OUTLET_CONDITION, PORT, Graph
from test_menu import binder


def frame(*events):
    raw = bytearray(32)
    raw[:8] = b"FRMDLB\x01\0"
    struct.pack_into("<3IfII", raw, 8, 28, 8, 12, 1.0, 1, 32)
    raw.extend(struct.pack("<4sI", b"HTCL", len(events)))
    for i in range(len(events)):
        raw.extend(struct.pack("<I", 8 + 4 * len(events) + 28 * i))
    for key, start, end in events:
        raw.extend(struct.pack("<4sff4i", b"LNCH", start, end, key, 0, 0, -1))
    return bytes(raw)


def armed(opener=200, flag=3):
    buf = bytearray(64)
    buf[:6] = b"PRMILL"
    struct.pack_into("<III", buf, 12, 3, 64, 208)
    for k, v in [(201, 5), (333, 2), (opener, 0)]:
        row = [0] * 52
        row[1], row[25], row[29], row[44] = k, v, 94 if v == 5 else 14, 0 if v == 5 else -1
        row[26:29] = [1234, 567, 789]
        row[30:34] = [9, 9, 123, flag]
        buf.extend(gbc_coverage.ATTACK.pack(*row))
    return bytes(buf)


def air_flow():
    ports = 60
    conditions = ports + 11 * PORT.size
    payload = conditions + 3 * CONDITION.size
    raw = bytearray(payload + 16)
    struct.pack_into("<8s10I", raw, 0, b"FLW\0LL\x01\0", 48, 12, 24, 20, 12, 12, 0, 11, 3, 0)
    PORT.pack_into(raw, ports + 9 * PORT.size, 7, 0, 0, 0, 0, 2, 0, 0)
    PORT.pack_into(raw, ports + 10 * PORT.size, 7, 0, 0, 0, 2, 1, 0, 0)
    CONDITION.pack_into(raw, conditions, OUTLET_CONDITION, 0, 0, 0, 0, payload)
    CONDITION.pack_into(raw, conditions + 12, gbc_charge.HIT, 4, 16, 85, 0, payload)
    CONDITION.pack_into(raw, conditions + 24, OUTLET_CONDITION, 0, 0, 0, 0, payload + 16)
    struct.pack_into("<4i", raw, payload, 0, 0, 1, 0)
    return bytes(raw)


class ChargeTests(unittest.TestCase):
    def test_report_distinguishes_motion_windows_from_unique_rows(self):
        ground = frame((200, 0, 0.1), (200, 0.1, 0.2), (201, 0.2, 0.4))
        air = frame((450, 0, 0.2), (451, 0.2, 0.4))
        actors = {
            "chr0000_0300303_SMS_HT.frmd": (1, ground),
            "chr0000_0305503_SMS_AIR_HT.frmd": (2, air),
            "chr0000_0300313_SMS_HT.frmd": (3, ground),
        }
        windows = []
        pairs, count = gbc_charge.inspect_timing(binder(actors), "chr0000", windows=windows)
        self.assertEqual((len(pairs), count), (2, 3))
        self.assertEqual([w["kind"] for w in windows], ["ground", "air", "ground"])
        self.assertEqual(
            windows[0]["pairs"], [{"opener": 200, "follow": 201, "ticks": [0, 12, 24]}]
        )
        self.assertEqual(windows[0]["duration_ticks"], 60)
        for bad in (
            frame(),
            frame((201, 0, 0.4)),
            frame((200, 0, 0.2), (201, 0.2, 1.1)),
            frame((200, 0, 0.201), (201, 0.201, 0.4)),
        ):
            actors["chr0000_0300313_SMS_HT.frmd"] = (3, bad)
            with self.assertRaises(ValueError):
                gbc_charge.inspect_timing(binder(actors), "chr0000")

    def test_adjacent_artificial_contacts_required_and_just_release_skipped(self):
        actors = {
            "chr0000_0300303_SMS_HT.frmd": (1, frame((200, 0, 0.2), (201, 0.2, 0.4))),
            "chr0000_0305503_SMS_AIR_HT.frmd": (2, frame((450, 0, 0.2), (451, 0.2, 0.4))),
            "chr0000_0300304_SMS_HT.frmd": (3, frame((210, 0, 0.2), (211, 0.2, 0.4))),
        }
        pairs, count = gbc_charge.inspect_timing(binder(actors), "chr0000")
        self.assertEqual(pairs, {200: 201, 450: 451})
        self.assertEqual(count, 2)
        for bad in (frame((200, 0, 0.2)), frame((200, 0, 0.2), (201, 0.3, 0.5))):
            with self.assertRaises(ValueError):
                gbc_charge.inspect_timing(
                    binder({**actors, next(iter(actors)): (1, bad)}), "chr0000"
                )
        actors["chr0000_unrelated.frmd"] = (4, frame((200, 0, 0.1)))
        with self.assertRaises(ValueError):
            gbc_charge.inspect_timing(binder(actors), "chr0000")

    def test_reject_bad_timeline_offsets_and_missing_payloads(self):
        data = frame((200, 0, 0.25))
        self.assertEqual(list(frame_data.contacts(data)), [(200, 0, 0.25)])
        for bad in (
            data[:-1],
            b"TEST",
            data[:28] + bytes(4) + data[32:],
            data[:40] + bytes(4) + data[44:],
            frame((200, float("nan"), 0.2)),
        ):
            with self.assertRaises(ValueError):
                list(frame_data.contacts(bad))

    def test_only_opener_guard_type_knockback_and_stop_change(self):
        src = armed()
        dst = gbc_charge.move_contact(src, {200: 201})
        before = list(gbc_coverage.attack_rows(src))
        after = list(gbc_coverage.attack_rows(dst))
        self.assertEqual(before[:2], after[:2])
        self.assertEqual([i for i in range(52) if before[2][i] != after[2][i]], [25, 29, 44])
        self.assertEqual([after[2][i] for i in (25, 29, 44)], [5, 94, 0])
        for data, pairs in (
            (dst, {200: 201}),
            (src, {200: 333}),
            (src, {195: 201}),
            (armed(flag=19), {200: 201}),
            (armed(201), {200: 201}),
        ):
            with self.assertRaises(ValueError):
                gbc_charge.move_contact(data, pairs)

    def test_air_release_keeps_natural_exit_and_rejects_different_destinations(self):
        data = air_flow()
        prior = Graph(data)
        after = Graph(gbc_charge.recovery(data, air=True))
        self.assertEqual(prior.port(9), after.port(9))
        self.assertEqual(prior.port(10), after.port(10))
        self.assertEqual(after.condition(0)[0], gbc_charge.TRUE)
        self.assertEqual(after.condition(1)[0], gbc_charge.GUARDED)
        self.assertEqual(after.condition(2), prior.condition(2))
        self.assertEqual(struct.unpack_from("<4i", after.raw, after.payload), (0, 1, 1, 0))
        bad = bytearray(data)
        struct.pack_into("<I", bad, prior.ports + 9 * PORT.size, 123)
        with self.assertRaises(ValueError):
            gbc_charge.recovery(bytes(bad), air=True)
