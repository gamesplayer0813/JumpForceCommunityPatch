import struct
import unittest

from jfcp.gbc_coverage import PROFILES, summarize


def attack_table(*pairs):
    header = bytearray(64)
    header[:6] = b"PRMILL"
    struct.pack_into("<III", header, 12, len(pairs), 64, 208)
    for index, (kind, selector) in enumerate(pairs):
        row = bytearray(208)
        struct.pack_into("<i", row, 4, index + 100)
        struct.pack_into("<i", row, 100, kind)
        struct.pack_into("<i", row, 176, selector)
        header += row
    return bytes(header)


class GuardCoverageTests(unittest.TestCase):
    def test_pair_counts_remain_distinct_from_actionable_frames(self):
        matrix = summarize(
            {
                "first": attack_table((5, 0), (5, -1), (3, -1)),
                "second": attack_table((2, 0), (1, -1)),
            }
        )
        self.assertEqual(matrix["tables"], 2)
        self.assertEqual(matrix["rows"], 5)
        self.assertEqual(matrix["break_with_selector"], 1)
        self.assertEqual(matrix["break_without_selector"], 1)
        self.assertEqual(matrix["other_with_selector"], 1)
        self.assertEqual(matrix["other_without_selector"], 2)
        self.assertEqual(
            [(row["table"], row["row_id"]) for row in matrix["exceptions"]],
            [("first", 101), ("second", 100)],
        )

    def test_missing_fields_unknown_enums_and_short_rows_stop_inspection(self):
        valid = attack_table((5, 0))
        for invalid in (
            b"",
            valid[:-1],
            valid.replace(b"PRMILL", b"PRMxyz"),
            attack_table((6, 0)),
            attack_table((5, 99)),
            attack_table((0, -2)),
        ):
            with self.assertRaises(ValueError):
                summarize({"sample": invalid})

    def test_pinned_attack_sources_are_disjoint(self):
        self.assertEqual(len(PROFILES), 73)
        end = 0
        for name, (offset, stored, size, checksum) in sorted(
            PROFILES.items(), key=lambda e: e[1][0]
        ):
            self.assertRegex(name, r"^chr\d{4}$")
            self.assertRegex(checksum, r"^[0-9a-f]{64}$")
            self.assertGreaterEqual(offset, end)
            self.assertGreater(stored, 0)
            self.assertGreater(size, 0)
            end = offset + stored + 57 + 16 * ((size + 65535) // 65536)
