"""Matching synthetic language sheets only. No original messages or audio assets."""

import unittest

from jfcp import game_overlay, menu_data
from jfcp.combat import members
from test_menu import binder, sheet


def group(tag, rows, identifier=30010):
    return binder({menu_data.SHEET: (identifier, sheet(rows, tag))})


class OverlayTests(unittest.TestCase):
    def test_matched_ids_blank_fallback_and_private_labels(self):
        host = group("EN", {1: "Long placeholder " * 10, 2: "Original", 3: "", 4: "Last"})
        source = group("JA", {1: "日本語の例", 2: "", 3: "", 4: "例"})
        out, stats = game_overlay.translate_group(host, source, "JA", ["入口", "戻る"])
        self.assertEqual(len(out), len(host))
        self.assertEqual(
            stats, {"entries": 4, "english_fallbacks": 1, "labels": 2, "gap_labels": 0}
        )
        payload = members(out)[menu_data.SHEET].read(out)
        self.assertEqual(
            menu_data.messages(payload, "EN"),
            {1: "日本語の例", 2: "Original", 3: "", 4: "例", 80: "入口", 81: "戻る"},
        )

    def test_reject_wrong_identity_spill_and_reserved_ids(self):
        for a, b, identifier, labels in [
            ({1: "test"}, {1: "例"}, 9999, None),
            ({1: "text"}, {2: "例"}, 30010, None),
            ({1: "a"}, {1: "太长"}, 30010, None),
            ({80: "reserved"}, {80: "例"}, 30010, ["菜单"]),
        ]:
            with self.subTest(original=a), self.assertRaises(ValueError):
                game_overlay.translate_group(
                    group("EN", a), group("CN", b, identifier), "CN", labels
                )
