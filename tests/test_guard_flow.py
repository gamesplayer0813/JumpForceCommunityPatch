"""Original synthetic fixtures only. No game data is checked in."""

import struct
import unittest

from jfcp.gbc_actors import references
from jfcp.guard_flow import (
    CONDITION,
    EXPERIMENT,
    NODE,
    OUTLET,
    OUTLET_CONDITION,
    PORT,
    STOCK,
    Graph,
    guard_break_allowed,
    model_check,
    patch_binder,
    rewrite_flow,
)


def fixture():
    """A sparse test graph with different IDs and dummy predicates outside the two test edges."""
    nn, np, nc, na = 19, 96, 105, 9
    ports = 60 + nn * NODE.size
    conditions = ports + np * PORT.size
    prefix = conditions + (nc + na) * CONDITION.size
    data = bytearray(prefix)
    struct.pack_into("<8s10I", data, 0, b"FLW\0LL\x01\0", 48, 12, 24, 20, 12, 12, nn, np, nc, na)
    NODE.pack_into(data, 60 + NODE.size, 2, 71234, 123, 54, 1, 55, 1, 6, 0)
    NODE.pack_into(data, 60 + 11 * NODE.size, 0, 12345, 0, 46, 1, 47, 3, 5, 1)
    cursor = 0
    for i in range(np):
        dest = {5: 12345, 47: 71234, 48: 71234, 49: OUTLET}.get(i, 0)
        count = {8: 66, 47: 6, 48: 3, 49: 1, 95: 29}.get(i, 0)
        action = 5 if 47 <= i <= 49 else 0
        PORT.pack_into(data, ports + i * PORT.size, dest, 0, 0, 0, cursor, count, action, 0)
        cursor += count
    for i in range(nc):
        opcode, flag, params = (STOCK[0] + STOCK[1])[i - 66] if 66 <= i < 75 else (42, 0, ())
        if i == 75:
            opcode = OUTLET_CONDITION
        fmt = "<" + "i" * len(params)
        kind = (0, 1, 5)[len(params)]
        CONDITION.pack_into(
            data, conditions + i * 12, opcode, flag, struct.calcsize(fmt), kind, 0, len(data)
        )
        data.extend(struct.pack(fmt, *params))
    return bytes(data)


class GuardFlowTests(unittest.TestCase):
    def test_actor_search_ignores_reverse_sockets_and_reads_the_two_outgoing_routes(self):
        raw = bytearray(fixture())
        graph = Graph(raw)
        # Input socket 46 appears to reference the break node but leads backwards.
        struct.pack_into("<I", raw, graph.ports + 46 * PORT.size, graph.node(1)[1])
        self.assertEqual(
            references(graph),
            (
                1,
                [
                    {"port": 47, "prior_guard_exclusion": True},
                    {"port": 48, "prior_guard_exclusion": False},
                ],
            ),
        )
        updated = Graph(rewrite_flow(raw)[0])
        self.assertTrue(all(edge["prior_guard_exclusion"] for edge in references(updated)[1]))
        struct.pack_into("<H", raw, graph.ports + 47 * PORT.size + 12, 65535)
        with self.assertRaises(ValueError):
            references(graph)

    def test_only_preexisting_lock_suppresses_an_otherwise_valid_break(self):
        self.assertFalse(guard_break_allowed(False, False))
        self.assertFalse(guard_break_allowed(False, True))
        self.assertFalse(guard_break_allowed(True, True))
        self.assertTrue(guard_break_allowed(True, False))

    def test_disagreement_with_previous_action_is_visible_in_the_report(self):
        sample = model_check(STOCK, EXPERIMENT)["independent_lock_model"]
        self.assertTrue(sample["hypothetical_only"])
        self.assertEqual(sample["cases"], 96)
        for name, locked in (("missed_protection", True), ("false_protection", False)):
            examples = sample[name]
            self.assertEqual(len(examples), 3)
            self.assertEqual({r["opponent_action"] for r in examples}, {46, 96, None})
            for row in examples:
                self.assertTrue(row["normal_break"])
                self.assertEqual(row["locked_before_contact"], locked)
                self.assertEqual(row["previous_guard_flow"], not locked)
                self.assertEqual(row["candidate_allows_break"], locked)
                self.assertEqual(row["rule_allows_break"], not locked)

    def test_preserves_all_nodes_entry_exit_and_non_target_records(self):
        raw = fixture()
        patched, report = rewrite_flow(raw)
        self.assertEqual(len(raw), len(patched))
        self.assertEqual(report["model_cases"], 48)
        self.assertEqual(report["model_changed"], 3)
        self.assertEqual(report["matching_conditional_exit_ports"], [49])
        self.assertEqual(report["changed_bytes"], 26)
        old, new = Graph(raw), Graph(patched)
        self.assertEqual(old.guard_routes(), STOCK)
        self.assertEqual(new.guard_routes(), EXPERIMENT)
        self.assertEqual(raw[: old.ports], patched[: old.ports])
        for i in range(96):
            if i not in (47, 48):
                self.assertEqual(old.port(i), new.port(i))
            else:
                self.assertEqual(old.port(i)[:4], new.port(i)[:4])
                self.assertEqual(old.port(i)[6:], new.port(i)[6:])
        for i in range(105):
            if i not in (69, 70, 71):
                self.assertEqual(old.condition(i), new.condition(i))
        self.assertEqual(raw[old.condition(72)[-1] :], patched[old.condition(72)[-1] :])

    def test_rejects_invalid_headers_and_truncated_payloads(self):
        raw = fixture()
        for bad in (b"", b"NOPE" + raw[4:], raw[:280], raw[:-1]):
            with self.subTest(length=len(bad)), self.assertRaises(ValueError):
                rewrite_flow(bad)
        with self.assertRaisesRegex(ValueError, "Unknown source"):
            patch_binder(raw)

    def test_conditional_exit_does_not_imply_immediate_recovery(self):
        audit = model_check(STOCK, EXPERIMENT)["ordered_edge_model"]
        self.assertTrue(audit["hypothetical_only"])
        self.assertEqual(audit["cases"], 96)
        self.assertEqual(
            audit["transitions"],
            {
                "47_to_47": 2,
                "48_to_47": 2,
                "48_to_48": 2,
                "48_to_49": 3,
                "48_to_none": 3,
                "49_to_49": 42,
                "none_to_none": 42,
            },
        )
        self.assertEqual(
            audit["redirected_breaks_before_exit_split"],
            [{"opponent_action": 96, "previous_guard_flow": False, "before": 48, "after": 47}],
        )

    def test_rejects_repeat_application_and_schema_drift(self):
        raw = fixture()
        graph = Graph(raw)
        with self.assertRaises(ValueError):
            rewrite_flow(rewrite_flow(raw)[0])
        for location in (
            graph.ports + 5 * 20,
            graph.ports + 47 * 20,
            graph.ports + 48 * 20 + 12,
            graph.ports + 48 * 20 + 18,
            graph.ports + 49 * 20,
            graph.ports + 49 * 20 + 4,
            graph.ports + 49 * 20 + 16,
            graph.conditions + 75 * 12,
            graph.conditions + 75 * 12 + 4,
            graph.conditions + 67 * 12,
            graph.conditions + 69 * 12 + 8,
            graph.condition(67)[-1],
        ):
            data = bytearray(raw)
            data[location] ^= 1
            with self.subTest(location=location), self.assertRaises(ValueError):
                rewrite_flow(bytes(data))

    def test_model_rejects_both_a_leaking_fallback_and_a_blanket_nerf(self):
        with self.assertRaises(ValueError):
            model_check(STOCK, STOCK)
        with self.assertRaises(ValueError):
            model_check(STOCK, (STOCK[0],))
        self.assertEqual(model_check(STOCK, EXPERIMENT)["model_unchanged"], 45)
