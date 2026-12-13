"""Synthetic stage commands exercise the reader without the game or retail strings."""

import io
import json
import struct
import tempfile
import unittest
from contextlib import redirect_stdout
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from jfcp import asta
from jfcp.__main__ import parser
from jfcp.guard_flow import CONDITION, NODE, PORT, TIME, Graph


def synthetic(animation, *, branch=True, turn=14):
    # One animation, one turning command, one output returning to the same node.
    payload = 60 + NODE.size + PORT.size + 2 * CONDITION.size + asta.ACTIONS.size
    body = bytearray()
    body.extend(struct.pack("<6I", 2, 0, 0, 0, 0, 20))
    body.extend(struct.pack("<4s4I", b"MINA", 0, 0, 0, animation))
    body.extend(struct.pack("<4s4I", b"NRUT", 0, 0, 0, turn))
    data = bytearray(payload)
    struct.pack_into("<8s10I", data, 0, b"FLW\0LL\x01\0", 48, 12, 24, 20, 12, 12, 1, 1, 2, 1)
    NODE.pack_into(data, 60, 0, 514, 0, 0, 0, 0, 1, 0, 1)
    PORT.pack_into(data, 60 + NODE.size, 514, 0, 0, 0, 0, 2, 0, 0)
    offset = 60 + NODE.size + PORT.size
    CONDITION.pack_into(data, offset, asta.BRANCH if branch else 9, 0, 0, 0, 0, payload)
    CONDITION.pack_into(data, offset + CONDITION.size, TIME, 2, 8, 5, 0, payload)
    asta.ACTIONS.pack_into(data, payload - 12, b"DNDF", payload + 8, len(body))
    return bytes(data) + struct.pack("<ii", 15, 1) + bytes(body)


class AstaTests(unittest.TestCase):
    def test_decode_one_node_and_reject_accidental_raw_matches(self):
        rows = asta.stages(Graph(synthetic(asta.RUSH)))
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row.branch_ports, (0,))
        self.assertEqual(row.destinations, (0,))
        self.assertEqual(row.timing_arguments, ((15, 1),))
        self.assertEqual(row.summary()["turn_count"], 1)
        self.assertNotIn("NRUT", json.dumps(row.summary()))
        self.assertEqual(asta.stages(Graph(synthetic(99, turn=asta.RUSH))), [])

    def test_only_both_stage_ids_and_matching_turns_count(self):
        first = asta.stages(Graph(synthetic(asta.RUSH, branch=False)))[0]
        loop = asta.stages(Graph(synthetic(asta.LOOP)))[0]
        data = {
            asta.ASTA: [first, loop],
            asta.CONTROL: [replace(first, branch_ports=(0,)), loop],
            100: [first],
            200: [first, replace(loop, turns=(b"changed",))],
        }
        result = asta.compare(data)
        self.assertEqual(result["fourth_slot_flows"], 4)
        self.assertEqual(result["both_stage_ids"], 3)
        self.assertEqual(result["same_turn_in_both_stages"], [asta.ASTA, asta.CONTROL])
        self.assertEqual((result["branch_in_approach"], result["branch_in_loop"]), (1, 3))
        with self.assertRaises(ValueError):
            asta.compare({**data, asta.ASTA: [first, first, loop]})

    def test_offset_and_structure_drift_fail_closed(self):
        raw = synthetic(asta.RUSH)
        graph = Graph(raw)
        for pos in [graph.payload - 12, graph.payload - 8, graph.payload + 24, graph.payload + 28]:
            damaged = bytearray(raw)
            struct.pack_into("<I", damaged, pos, 0xFFFFFFFF)
            with self.subTest(position=pos), self.assertRaises(ValueError):
                asta.stages(Graph(damaged))
        with self.assertRaises(ValueError):
            asta.inspect_shared(raw)
        with self.assertRaises(ValueError):
            asta.stages(Graph(raw[:-1]))

    def test_label_mapping_requires_numeric_controls(self):
        labels = {
            "LobbyCharacter_Asta.stx": SimpleNamespace(identifier=20420),
            "LobbyCharacter_Dai.stx": SimpleNamespace(identifier=20430),
        }
        with patch.object(asta, "members", return_value=labels):
            with self.assertRaises(ValueError):
                asta.lobby_evidence(b"")
            labels["LobbyCharacter_0300.stx"] = SimpleNamespace(identifier=20300)
            self.assertEqual(asta.lobby_evidence(b"")["numeric_labels_checked"], 1)
            labels["LobbyCharacter_0300.stx"].identifier += 1
            with self.assertRaises(ValueError):
                asta.lobby_evidence(b"")

    def test_read_only_command_stores_only_a_numeric_report(self):
        args = parser().parse_args(["asta", "inspect"])
        self.assertEqual(args.command, "asta")
        sample = {
            "fourth_slot_flows": 2,
            "both_stage_ids": 2,
            "same_turn_in_both_stages": [341, 345],
        }
        with (
            tempfile.TemporaryDirectory() as folder,
            patch.object(asta, "steam_source") as source,
            patch.object(asta, "read_export", return_value=b"fixture") as read,
            patch.object(asta, "inspect_shared", return_value=sample),
            patch.object(asta, "lobby_evidence", return_value={"asta_lobby_id": 20420}),
            redirect_stdout(io.StringIO()),
        ):
            local = Path(folder)
            game = local / "no-game"
            asta.execute(local, game)
            source.assert_called_once_with(game, full_hash=False)
            self.assertFalse(game.exists())
            self.assertEqual(read.call_count, 5)
            saved = (local / "reports" / "asta-inspect.json").read_text("utf8")
            self.assertNotIn("fixture", saved)
            report = json.loads(saved)
            self.assertFalse(report["in_game_move_verified"])
            self.assertEqual(len(report["lobby_evidence"]), 4)
